"""Read PDG source declarations without importing or executing SDK modules."""
import ast
from collections import Counter
import hashlib
from pathlib import Path
import sys

HOUDINI = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HOUDINI))
sys.path.insert(0, str(HOUDINI / 'annotate'))
from annotation_overlays import source_files
from compare_public_versions import declaration_index, public, resolve


class CensusLimit(Exception):
    """Stop bounded parsing while retaining already collected records."""


def module_name(relative):
    parts = list(Path(relative).with_suffix('').parts)
    if parts[-1] == '__init__':
        parts.pop()
    return '.'.join(parts)


def source_bindings(text, module, *, package=False, max_nodes=200000, initializer=None):
    """Potential lexical bindings, not an import or runtime availability claim."""
    tree = ast.parse(text)
    if sum(1 for _ in ast.walk(tree)) > max_nodes:
        raise CensusLimit('AST node cap reached')
    body, global_names = tree.body, set()
    if initializer is not None:
        matches = [node for node in tree.body
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == initializer]
        if len(matches) != 1:
            raise CensusLimit('initializer selection is missing or duplicated')
        body = matches[0].body
        def declared_globals(nodes):
            for node in nodes:
                if isinstance(node, ast.Global):
                    global_names.update(node.names)
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                    declared_globals(ast.iter_child_nodes(node))
        declared_globals(body)
    records = {}

    def dotted_name(value):
        if isinstance(value, ast.Name):
            return value.id
        if isinstance(value, ast.Attribute):
            parent = dotted_name(value.value)
            return parent + '.' + value.attr if parent else None
        return None

    def add(name, kind, node, scope, conditions, **extra):
        identity = module + '.' + scope + name
        key = (identity, kind)
        row = records.setdefault(key, {'identity': identity, 'kind': kind,
                                       'public': public(identity), 'locations': []})
        if initializer is not None:
            row['initializer'] = initializer
            row['initializer_binding_scope'] = (
                'attribute_reference' if kind in ('attribute_mutation', 'attribute_deletion', 'unsupported_mutation')
                else 'opaque_effect' if kind == 'opaque_call'
                else 'declared_global' if name in global_names else 'local')
        row['locations'].append({'line': node.lineno, 'conditional_containers': conditions,
                                 **extra})

    def effect(kind, node, conditions, target=None, value=None):
        # Preserve bounded expression structure, not SDK function bodies/docstrings.
        metadata = {'target': dotted_name(target) if target else None,
                    'target_kind': type(target).__name__ if target else None,
                    'value_kind': type(value).__name__ if value else None}
        if isinstance(value, ast.Call):
            metadata.update(callee=dotted_name(value.func),
                            argument_kinds=[type(arg).__name__ for arg in value.args],
                            keyword_names=[kw.arg for kw in value.keywords])
        add('__initializer_effect_' + str(node.lineno) + '_' + str(len(records)),
            kind, node, '', list(conditions), **metadata)


    def walk(body, scope='', conditions=()):
        for node in body:
            if isinstance(node, ast.ClassDef):
                add(node.name, 'class', node, scope, list(conditions))
                if initializer is None:
                    walk(node.body, scope + node.name + '.', conditions)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decorators = [ast.unparse(item) for item in node.decorator_list]
                is_property = any(item == 'property' or item.endswith(('.setter', '.getter', '.deleter'))
                                  for item in decorators)
                registrations = []
                for decorator in node.decorator_list:
                    callee = decorator.func if isinstance(decorator, ast.Call) else decorator
                    if isinstance(callee, ast.Name) and callee.id in (
                            '_addMethod', '_addStaticMethod', '_addFunction'):
                        shape = (isinstance(decorator, ast.Call) and len(decorator.args) == 1
                                 and not decorator.keywords)
                        target = dotted_name(decorator.args[0]) if shape else None
                        registrations.append({'helper': callee.id, 'target': target,
                                              'supported_shape': bool(target and (target == 'hou' or target.startswith('hou.'))),
                                              'expression': ast.unparse(decorator)})
                add(node.name, 'property' if is_property else 'function', node, scope,
                    list(conditions), overload=any(item.endswith('overload') for item in decorators),
                    asynchronous=isinstance(node, ast.AsyncFunctionDef),
                    decorators=decorators, registration_decorators=registrations,
                    lexical_scope=scope)
                # Function bodies contain local closures, not module/class API members.
            elif isinstance(node, ast.Import):
                for item in node.names:
                    name = item.asname or item.name.split('.')[0]
                    add(name, 'import', node, scope, list(conditions),
                        origin=item.name if item.asname else item.name.split('.')[0],
                        imported_module=item.name, explicit_alias=item.asname is not None)
            elif isinstance(node, ast.ImportFrom):
                parent = module.split('.') if package else module.split('.')[:-1]
                if node.level:
                    parent = parent[:len(parent) - node.level + 1]
                    origin = '.'.join(parent + ([node.module] if node.module else []))
                else:
                    origin = node.module or ''
                for item in node.names:
                    add(item.asname or item.name, 'star_import' if item.name == '*' else 'import',
                        node, scope, list(conditions), origin=origin + '.' + item.name,
                        explicit_alias=item.asname is not None)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name):
                        origin = dotted_name(node.value)
                        simple = origin is not None
                        add(target.id, 'assignment_alias' if simple else 'dynamic_or_value_assignment',
                            node, scope, list(conditions),
                            origin=origin, **({'value_kind': type(node.value).__name__,
                                'value_callee': dotted_name(node.value.func) if isinstance(node.value, ast.Call) else None}
                                if initializer is not None else {}))
                    elif initializer is not None:
                        effect('attribute_mutation' if isinstance(target, ast.Attribute) else 'unsupported_mutation',
                               node, conditions, target, node.value)
            elif initializer is not None and isinstance(node, ast.Global):
                for name in node.names:
                    add(name, 'global_declaration', node, scope, list(conditions))
            elif initializer is not None and isinstance(node, ast.Delete):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        add(target.id, 'deletion', node, scope, list(conditions))
                    else:
                        effect('attribute_deletion', node, conditions, target)
            elif initializer is not None and isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                effect('opaque_call', node, conditions, value=node.value)
            elif isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While)):
                tag = conditions + (type(node).__name__ + ':' + str(node.lineno),)
                walk(node.body, scope, tag + ('body',))
                walk(node.orelse, scope, tag + ('else',))
            elif isinstance(node, (ast.Try, ast.TryStar)):
                tag = conditions + (type(node).__name__ + ':' + str(node.lineno),)
                branches = [('body', node.body), ('else', node.orelse), ('finally', node.finalbody)]
                branches += [('handler:' + str(item.lineno), item.body) for item in node.handlers]
                for label, branch in branches:
                    walk(branch, scope, tag + (label,))
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                walk(node.body, scope, conditions + (type(node).__name__ + ':' + str(node.lineno),))
            elif isinstance(node, ast.Match):
                for case in node.cases:
                    walk(case.body, scope, conditions + ('Match:' + str(node.lineno),))
    walk(body)
    # These names determine projection safety. Store/delete forms such as loop
    # targets, destructuring, with/except aliases and named expressions must not
    # escape the ordinary lexical binding records. Do not inspect local bodies.
    reserved = {'hou', '_addMethod', '_addStaticMethod', '_addFunction'}
    def check_mutations(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            for field, value in ast.iter_fields(node):
                if field != 'body':
                    for child in value if isinstance(value, list) else [value]:
                        if isinstance(child, ast.AST):
                            check_mutations(child)
            return
        names = set()
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        if isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        if isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            names.add(node.name)
        if isinstance(node, ast.MatchMapping) and node.rest:
            names.add(node.rest)
        for name in names & reserved:
            add(name, 'projection_binding_mutation', node, '', [])
        for child in ast.iter_child_nodes(node):
            check_mutations(child)
    if initializer is None:
        check_mutations(tree)
    return sorted(records.values(), key=lambda row: (row['identity'], row['kind']))


def companion_registrations(bindings, declarations, aliases, stars):
    """Project literal registration candidates, never execute decorators.

    Both helper and target-root bindings must be unique unconditional imports.
    Any star or rebound name is conservatively unsupported; selected source files
    need not be imported or reachable in the runtime.
    """
    by_identity = {}
    for row in bindings:
        by_identity.setdefault(row['identity'], []).append(row)

    def direct_import(identity, origin):
        rows = by_identity.get(identity, [])
        return (len(rows) == 1 and rows[0]['kind'] == 'import'
                and len(rows[0]['locations']) == 1
                and rows[0]['locations'][0].get('origin') == origin
                and not rows[0]['locations'][0]['conditional_containers'])

    candidates = []
    for row in bindings:
        if row['kind'] not in ('function', 'property'):
            continue
        # Companion modules are source providers, not public hou namespaces.
        module, name = row['identity'].rsplit('.', 1)
        for location in row['locations']:
            for registration in location.get('registration_decorators', []):
                helper = registration['helper']
                star_ambiguity = module + '.*' in by_identity
                helper_ok = direct_import(module + '.' + helper,
                                          'houpythonportion.__utils__.' + helper)
                root_ok = direct_import(module + '.hou', 'hou')
                # Verified method decorators return the original function. Other
                # stacks may replace it or change its name before registration.
                registrations = location['registration_decorators']
                stack_ok = (len(location['decorators']) == 1 or
                            len(registrations) == len(location['decorators']) and
                            all(item['helper'] == '_addMethod' and item['supported_shape']
                                for item in registrations))
                supported = (registration['supported_shape'] and helper_ok
                             and root_ok and not star_ambiguity and stack_ok
                             and not location['lexical_scope'])
                target = registration['target']
                identity = target + '.' + name if target else None
                resolved = resolve(identity, declarations, aliases, stars) if supported else None
                candidates.append({'source_identity': row['identity'], 'kind': row['kind'],
                                   'source_location': location, 'registration': registration,
                                   'helper_binding_supported': helper_ok,
                                   'target_root_binding_supported': root_ok,
                                   'star_import_ambiguity': star_ambiguity,
                                   'decorator_stack_supported': stack_ok,
                                   'module_scope_supported': not location['lexical_scope'],
                                   'supported_source_mapping': supported,
                                   'projected_identity': identity,
                                   'public_projected_identity': bool(identity and public(identity)),
                                   'target_identity': resolved,
                                   'annotation_status': declarations[resolved]['annotation_status']
                                       if resolved else 'unresolved_index' if supported else 'unsupported_source_binding',
                                   'runtime_reachability_established': False})
    return candidates


CLASS_ROOTS = ('pdg', '_pdg', 'pdgutils', '_pdgutils')


def class_route_inventory(stubs, bindings, aliases, stars, functions, *, max_files=512,
                          max_file_bytes=2 * 1024 * 1024,
                          max_total_bytes=40 * 1024 * 1024):
    """Class presence and route equality, separate from function annotation status."""
    classes, fingerprints = {}, {}
    paths = [(root, path) for root in CLASS_ROOTS
             for path in sorted((stubs / (root + '-stubs')).rglob('*.pyi'))]
    if len(paths) > max_files:
        raise CensusLimit('class stub file cap reached')
    total = 0
    for root, path in paths:
        content = path.read_bytes()
        total += len(content)
        if len(content) > max_file_bytes or total > max_total_bytes:
            raise CensusLimit('class stub byte cap reached')
        relative = path.relative_to(stubs / (root + '-stubs'))
        suffix = module_name(relative)
        module = root + ('.' + suffix if suffix else '')
        fingerprints[str(path.relative_to(stubs))] = hashlib.sha256(content).hexdigest()
        for row in source_bindings(content.decode('utf-8'), module,
                                   package=path.name == '__init__.pyi'):
            if row['kind'] == 'class':
                classes[row['identity']] = {
                    'file': 'stubs/' + str(path.relative_to(stubs)),
                    'locations': row['locations']}
    routes, unclassified, declared = [], [], []
    for row in bindings:
        if not row['public']:
            continue
        if row['kind'] == 'class':
            target = resolve(row['identity'], classes, aliases, stars)
            declared.append({'identity': row['identity'], 'target_identity': target,
                             'target_found': target in classes,
                             'logical_path': row['logical_path'], 'locations': row['locations']})
        if row['kind'] != 'import':
            continue
        for location in row['locations']:
            origin = resolve(location['origin'], classes, aliases, stars)
            provenance = {'identity': row['identity'], 'origin': location['origin'],
                          'logical_path': row['logical_path'], 'location': location}
            if origin not in classes:
                function = resolve(location['origin'], functions, aliases, stars)
                unclassified.append({**provenance,
                    'reason': 'indexed_function_origin' if function in functions
                              else 'origin_not_in_selected_class_or_function_index',
                    'origin_root_selected': location['origin'].split('.')[0] in CLASS_ROOTS})
                continue
            target = resolve(row['identity'], classes, aliases, stars)
            routes.append({**provenance, 'canonical_origin': origin,
                'origin_declaration': classes[origin], 'target_identity': target,
                'status': 'matches_origin' if target == origin else
                          'different_class' if target in classes else 'unresolved_route'})
    return {'selected_class_roots': list(CLASS_ROOTS), 'stub_fingerprints': fingerprints,
            'indexed_classes': len(classes), 'imported_class_routes': routes,
            'route_status_counts': dict(Counter(row['status'] for row in routes)),
            'unclassified_import_origins': unclassified, 'source_class_candidates': declared,
            'source_class_candidates_count': len(declared),
            'source_class_index_matches': sum(row['target_found'] for row in declared),
            'limits': ['Class presence only; no class/function annotation status, owner denominator or usage credit.',
                       'Unclassified origins include functions, values, modules, unresolved classes and out-of-scope roots.',
                       'Existing alias resolver does not infer conditional stub aliases, inheritance or dynamic export behavior.',
                       'Index matches do not establish strict-checker export or runtime availability.']}


def census(libs, stubs, loaded_modules, *, max_files=512, max_file_bytes=2 * 1024 * 1024,
           max_total_bytes=40 * 1024 * 1024, include_class_routes=False,
           logical_paths=None, max_nodes=200000):
    """Use the generator's logical paths and precedence, including extra roots."""
    declarations, aliases, stars, fingerprints = declaration_index(stubs)
    result = {'complete': False, 'source_modules': [], 'bindings': [], 'parse_failures': [],
              'implicit_package_candidates': [], 'stub_fingerprints': fingerprints,
              'newly_typed': 0, 'native_usage_delta': 0, 'installed_usage_delta': 0,
              'full_public_denominator_known': False}
    modules = set()
    total_bytes = 0
    package_candidates = set()
    try:
        available = source_files(libs)
        if logical_paths is None:
            selected = [(relative, path) for relative, path in available
                        if relative.startswith('pdg/') and path.suffix == '.py']
        else:
            if not logical_paths or len(set(logical_paths)) != len(logical_paths):
                raise CensusLimit('explicit source selection is empty or duplicated')
            result['selected_logical_paths'] = list(logical_paths)
            selected = [(relative, path) for relative, path in available
                        if relative in logical_paths and path.suffix == '.py']
            if {relative for relative, _ in selected} != set(logical_paths):
                raise CensusLimit('explicit source selection has missing paths')
        if len(selected) > max_files:
            raise CensusLimit('source file cap reached')
        for relative, path in selected:
            module = module_name(relative)
            if module in modules:
                raise CensusLimit('duplicate logical module')
            modules.add(module)
            content = path.read_bytes()
            total_bytes += len(content)
            if total_bytes > max_total_bytes:
                raise CensusLimit('total source byte cap reached')
            if len(content) > max_file_bytes:
                raise CensusLimit('source byte cap reached')
            record = {'module': module, 'logical_path': relative,
                      'source_sha256': hashlib.sha256(content).hexdigest(),
                      'bytes': len(content), 'public_module_path': public(module),
                      'present_in_loaded_inventory': module in loaded_modules}
            result['source_modules'].append(record)
            for index in range(1, len(module.split('.'))):
                package_candidates.add('.'.join(module.split('.')[:index]))
            try:
                rows = source_bindings(content.decode('utf-8'), module,
                                       package=Path(relative).name == '__init__.py', max_nodes=max_nodes)
            except (SyntaxError, UnicodeError, RecursionError) as error:
                result['parse_failures'].append({'module': module, 'error_type': type(error).__name__})
                continue
            for row in rows:
                row['logical_path'] = relative
                if row['kind'] == 'function' and row['public']:
                    target = resolve(row['identity'], declarations, aliases, stars)
                    owner = declarations.get(target)
                    row.update(target_identity=target, declaration_owner=owner,
                               status=owner['annotation_status'] if owner else 'unresolved_index')
                result['bindings'].append(row)
        result['implicit_package_candidates'] = sorted(package_candidates - modules)
        result['complete'] = not result['parse_failures']
    except CensusLimit as error:
        result['limit'] = str(error)
    # Import origins can expose omitted function routes in modules not yet loaded.
    # An index match still does not prove a strict checker exports that spelling.
    result['imported_function_routes'] = []
    for row in result['bindings']:
        if row['kind'] != 'import' or not row['public']:
            continue
        for location in row['locations']:
            origin = resolve(location['origin'], declarations, aliases, stars)
            if origin not in declarations:
                continue
            target = resolve(row['identity'], declarations, aliases, stars)
            result['imported_function_routes'].append({
                'identity': row['identity'], 'origin': location['origin'],
                'origin_owner': origin, 'target_identity': target,
                'target_found': target in declarations,
                'origin_annotation_status': declarations[origin]['annotation_status'],
                'logical_path': row['logical_path'], 'location': location})
    result['source_file_count'] = len(result['source_modules'])
    result['source_modules_not_in_loaded_inventory'] = sorted(
        row['module'] for row in result['source_modules'] if not row['present_in_loaded_inventory'])
    public_functions = [row for row in result['bindings'] if row['public'] and row['kind'] == 'function']
    result['public_function_candidates'] = len(public_functions)
    result['candidate_status_counts'] = dict(Counter(row['status'] for row in public_functions))
    result['public_property_candidates'] = sum(row['public'] and row['kind'] == 'property'
                                                for row in result['bindings'])
    if include_class_routes:
        try:
            result['class_route_inventory'] = class_route_inventory(
                stubs, result['bindings'], aliases, stars, declarations,
                max_files=max_files, max_file_bytes=max_file_bytes, max_total_bytes=max_total_bytes)
        except (CensusLimit, SyntaxError, UnicodeError, RecursionError) as error:
            result['complete'] = False
            result['class_route_failure'] = {'error_type': type(error).__name__, 'message': str(error)}
    return result


def hou_forwarding_routes(sources, *, max_file_bytes=8 * 1024 * 1024,
                          max_total_bytes=16 * 1024 * 1024, max_nodes=200000):
    """Account for three explicit source selections, without importing the SDK.

    A verified forwarding shape is source correspondence, not a runtime owner.
    Companion star imports and arbitrary factories are deliberately unresolved.
    """
    selected = {'hou', 'houcppportion', 'houpythonportion'}
    if set(sources) != selected:
        raise CensusLimit('exact three-source selection required')
    sizes = {name: len(text.encode()) for name, text in sources.items()}
    if any(size > max_file_bytes for size in sizes.values()) or sum(sizes.values()) > max_total_bytes:
        raise CensusLimit('forwarding source byte cap reached')
    trees, bindings = {}, {}
    for name, text in sources.items():
        tree = ast.parse(text)
        if sum(1 for _ in ast.walk(tree)) > max_nodes:
            raise CensusLimit('forwarding AST node cap reached')
        trees[name] = tree
        bindings[name] = source_bindings(text, name, package=name == 'houpythonportion', max_nodes=max_nodes)

    def module_nodes(node):
        yield node
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            for child in ast.iter_child_nodes(node):
                yield from module_nodes(child)

    def name(node, wanted):
        return isinstance(node, ast.Name) and node.id == wanted

    def clean_body(node):
        return [n for n in node.body if not (isinstance(n, ast.Expr) and
                isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))]

    def plain_args(args, positional, vararg=None, kwarg=None):
        return (not args.posonlyargs and [a.arg for a in args.args] == positional and
                not args.kwonlyargs and not args.defaults and not args.kw_defaults and
                (args.vararg.arg if args.vararg else None) == vararg and
                (args.kwarg.arg if args.kwarg else None) == kwarg)

    def helper_shape(node):
        if (not isinstance(node, ast.FunctionDef) or node.decorator_list or
                not plain_args(node.args, ['name'])):
            return False
        body = clean_body(node)
        if len(body) != 2 or not isinstance(body[0], ast.FunctionDef):
            return False
        child = body[0]
        if child.decorator_list or not plain_args(child.args, [], 'args', 'kwargs'):
            return False
        inner = clean_body(child)
        if len(inner) != 3 or not isinstance(inner[0], ast.Import):
            return False
        if [(a.name, a.asname) for a in inner[0].names] != [('houpythonportion', None)]:
            return False
        assignment, ret = inner[1:]
        if (not isinstance(assignment, ast.Assign) or len(assignment.targets) != 1 or
                not isinstance(assignment.targets[0], ast.Name)):
            return False
        value = assignment.value
        if (not isinstance(value, ast.Call) or not name(value.func, 'getattr') or value.keywords or
                len(value.args) != 2 or not name(value.args[0], 'houpythonportion') or
                not name(value.args[1], 'name')):
            return False
        if not isinstance(ret, ast.Return) or not isinstance(ret.value, ast.Call):
            return False
        call = ret.value
        return (name(call.func, assignment.targets[0].id) and len(call.args) == 1 and
                isinstance(call.args[0], ast.Starred) and name(call.args[0].value, 'args') and
                len(call.keywords) == 1 and call.keywords[0].arg is None and
                name(call.keywords[0].value, 'kwargs') and isinstance(body[1], ast.Return) and
                name(body[1].value, child.name))

    primary = trees['hou']
    nodes = list(module_nodes(primary))
    helper_name = '__createTopLevelFunc'
    helpers = [n for n in nodes if isinstance(n, ast.FunctionDef) and n.name == helper_name]
    helper_valid = (len(helpers) == 1 and helpers[0] in primary.body and helper_shape(helpers[0]))
    helper_mutations = [n.lineno for n in nodes if
                        isinstance(n, ast.Name) and n.id == helper_name and
                        isinstance(n.ctx, (ast.Store, ast.Del)) or
                        isinstance(n, (ast.ClassDef, ast.AsyncFunctionDef)) and n.name == helper_name]
    helper_imports = [row for row in bindings['hou'] if row['identity'] == 'hou.' + helper_name
                      and row['kind'] != 'function']
    factory_calls = [n for n in nodes if isinstance(n, ast.Call) and name(n.func, helper_name)]
    routes = []
    for call in factory_calls:
        assignments = [n for n in nodes if isinstance(n, ast.Assign) and n.value is call]
        row = {'line': call.lineno, 'identity': None, 'companion_identity': None,
               'source_correspondence': False, 'runtime_owner_established': False}
        status = 'unsupported_factory_call'
        if (len(assignments) == 1 and len(assignments[0].targets) == 1 and
                isinstance(assignments[0].targets[0], ast.Name)):
            assignment = assignments[0]
            target = assignment.targets[0].id
            row['identity'] = 'hou.' + target
            literal = (len(call.args) == 1 and not call.keywords and
                       isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str))
            related = [r for r in bindings['hou'] if r['identity'] == row['identity']]
            stores = [n for n in nodes if isinstance(n, ast.Name) and n.id == target and
                      isinstance(n.ctx, (ast.Store, ast.Del))]
            status = 'nonliteral_or_mismatched_name'
            if literal and call.args[0].value == target:
                row['companion_identity'] = 'houpythonportion.' + target
                status = 'unsupported_or_rebound_helper'
                shadows = [n for n in nodes if isinstance(n, ast.ImportFrom) and
                           any(a.name == '*' for a in n.names) and helpers and
                           helpers[0].lineno < n.lineno < call.lineno]
                if helper_valid and not helper_mutations and not helper_imports and not shadows:
                    status = 'conditional_or_rebound_route'
                    if (assignment in primary.body and helpers[0].lineno < assignment.lineno and
                            len(related) == 1 and len(related[0]['locations']) == 1 and len(stores) == 1):
                        definitions = [r for r in bindings['houpythonportion']
                                       if r['identity'] == row['companion_identity']]
                        status = 'unresolved_companion_binding'
                        if (len(definitions) == 1 and definitions[0]['kind'] == 'function' and
                                len(definitions[0]['locations']) == 1 and
                                not definitions[0]['locations'][0]['conditional_containers'] and
                                not any(x['line'] > definitions[0]['locations'][0]['line']
                                        for r in bindings['houpythonportion']
                                        if r['identity'] == 'houpythonportion.*' and r['kind'] == 'star_import'
                                        for x in r['locations'])):
                            row['companion_locations'] = definitions[0]['locations']
                            row['source_correspondence'] = True
                            status = 'direct_companion_definition'
        row['status'] = status
        routes.append(row)
    shim = []
    stars = [r for r in bindings['hou'] if r['kind'] == 'star_import' and
             any(x['origin'] == 'houcppportion.*' for x in r['locations'])]
    for row in bindings['houcppportion']:
        if not row['public']:
            continue
        result = {'identity': 'hou.' + row['identity'].split('.', 1)[1],
                  'shim_identity': row['identity'], 'locations': row['locations'],
                  'source_correspondence': False, 'runtime_owner_established': False,
                  'status': 'unsupported_or_ambiguous_shim_binding'}
        related = [r for r in bindings['houcppportion'] if r['identity'] == row['identity']]
        conflicting = [r for r in bindings['hou'] if r['identity'] == result['identity']]
        if (len(related) == 1 and row['kind'] == 'import' and len(row['locations']) == 1 and
                not row['locations'][0]['conditional_containers'] and len(stars) == 1 and
                len(stars[0]['locations']) == 1 and not stars[0]['locations'][0]['conditional_containers']
                and not conflicting and
                not any(r['identity'] == 'houcppportion.__all__' for r in bindings['houcppportion'])):
            result.update(origin=row['locations'][0]['origin'], source_correspondence=True,
                          status='explicit_shim_import')
        shim.append(result)
    return {'source_metadata': {name: {'source_sha256': hashlib.sha256(sources[name].encode()).hexdigest(),
                                     'source_bytes': sizes[name]} for name in sorted(selected)},
            'helper_shape_verified': helper_valid, 'helper_mutation_lines': helper_mutations,
            'factory_routes': routes, 'factory_status_counts': dict(Counter(r['status'] for r in routes)),
            'shim_routes': shim, 'shim_status_counts': dict(Counter(r['status'] for r in shim)),
            'full_public_denominator_known': False}


def function_source_index(sources, *, max_files=200, max_file_bytes=8 * 1024 * 1024,
                          max_total_bytes=64 * 1024 * 1024, max_nodes=200000,
                          max_definitions=20000):
    """Index fixed source selections for code correspondence, never ownership."""
    if len(sources) > max_files:
        raise CensusLimit('function source file cap reached')
    definitions, metadata, total = [], [], 0
    for logical_path, filename, text in sources:
        if not Path(filename).is_absolute():
            raise CensusLimit('function source filename must be absolute')
        size = len(text.encode())
        total += size
        if size > max_file_bytes or total > max_total_bytes:
            raise CensusLimit('function source byte cap reached')
        tree = ast.parse(text)
        if sum(1 for _ in ast.walk(tree)) > max_nodes:
            raise CensusLimit('function source AST cap reached')
        metadata.append({'logical_path': logical_path, 'filename': filename,
                         'source_sha256': hashlib.sha256(text.encode()).hexdigest(), 'bytes': size})

        def walk(node, scope=''):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualified = scope + node.name
                definitions.append({'logical_path': logical_path, 'filename': filename,
                                    'qualified_name': qualified, 'definition_line': node.lineno,
                                    'code_first_line': min([node.lineno] +
                                        [x.lineno for x in node.decorator_list]),
                                    'local_definition': '<locals>' in qualified.split('.')})
                if len(definitions) > max_definitions:
                    raise CensusLimit('function definition cap reached')
                for child in node.body:
                    walk(child, qualified + '.<locals>.')
            elif isinstance(node, ast.ClassDef):
                for child in node.body:
                    walk(child, scope + node.name + '.')
            else:
                for child in ast.iter_child_nodes(node):
                    walk(child, scope)
        walk(tree)
    return {'sources': metadata, 'definitions': definitions}


def match_function_code(records, index, *, max_functions=2000):
    """Keep source definitions, name metadata and function instances separate."""
    by_key = {}
    for definition in index['definitions']:
        key = (definition['filename'], definition['qualified_name'], definition['code_first_line'])
        by_key.setdefault(key, []).append(definition)
    filenames = {x['filename'] for x in index['sources']}
    result, seen = [], set()
    for row in records:
        if row['kind'] != 'function':
            continue
        if len(result) >= max_functions:
            raise CensusLimit('function observation cap reached')
        if row['identity'] in seen:
            raise CensusLimit('duplicate function exposure')
        seen.add(row['identity'])
        code = row.get('function_code', {})
        candidates = []
        status = 'missing_code_metadata'
        if code.get('status') == 'builtin_unsupported':
            status = 'builtin_unsupported'
        elif code.get('status') == 'python_code':
            key = (code['co_filename'], code['co_qualname'], code['co_firstlineno'])
            candidates = by_key.get(key, [])
            status = 'unmatched_filename' if key[0] not in filenames else 'unmatched_source_location'
            if len(candidates) > 1:
                status = 'ambiguous_source_definition'
            elif candidates:
                status = ('local_code_correspondence' if candidates[0]['local_definition']
                          else 'direct_source_code_correspondence')
        result.append({**row, 'source_code_status': status, 'source_candidates': candidates,
                       'name_metadata_agrees_with_code': (code.get('status') == 'python_code' and
                           row.get('function_qualname') == code.get('co_qualname')),
                       'established_sdk_owner': None, 'runtime_behavior_proven': False,
                       'source_definition_is_function_instance': False})
    return {'functions': result,
            'status_counts': dict(Counter(x['source_code_status'] for x in result)),
            'full_public_denominator_known': False}
