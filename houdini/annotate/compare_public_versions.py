"""Compare the saved public register with declarations in the delivered package.

This is a read-only adapter. Missing declarations stay unresolved: a stub tree is
not an authoritative runtime inventory and cannot establish that an API vanished.
"""

import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HOUDINI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOUDINI))
from check_annotations import loose_items


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public(identity):
    return all(not part.startswith('_') or part.startswith('__') and part.endswith('__')
               for part in identity.split('.')) and not identity.endswith('.__swig_destroy__')


def declaration_index(stubs):
    """Index declarations, reusing the package's existing untyped-item check.

    Resolve only explicit import/assignment aliases. Do not guess inheritance,
    dynamic exports or correspondence from similar spelling.
    """
    declarations, aliases, stars, fingerprints = {}, {}, {}, {}
    roots = ('hou-stubs', 'pdg-stubs', '_pdg-stubs', '_pdgutils-stubs',
             'hwebserver-stubs', 'haio-stubs', '_houfs-stubs', 'houshfs-stubs',
             '_hwebserver-stubs', '_haio-stubs', '_houshfs-stubs',
             'pdgutils-stubs', 'pdgjob-stubs')
    for package in roots:
        for path in sorted((stubs / package).rglob('*.pyi')):
            rel = path.relative_to(stubs)
            module = '.'.join((package.removesuffix('-stubs'), *rel.parts[1:])).removesuffix('.pyi')
            module = module.removesuffix('.__init__')
            overlay = Path(package.removesuffix('-stubs'), *rel.parts[1:])
            module_overlay = HOUDINI / 'annotations' / (package.removesuffix('-stubs') + '.pyi')
            if len(rel.parts) == 2 and path.name == '__init__.pyi' and module_overlay.exists():
                overlay = Path(module_overlay.name)
            text = path.read_text()
            fingerprints[str(rel)] = digest(path)
            loose_items_found = loose_items(text)
            loose = {item.split('  (', 1)[0].removeprefix('def ')
                     for item in loose_items_found if item.startswith('def ')}
            loose_fields = {item.split(':', 1)[0] for item in loose_items_found
                            if not item.startswith('def ')}

            def walk(body, scope=''):
                for node in body:
                    name = getattr(node, 'name', None)
                    if isinstance(node, ast.ClassDef):
                        walk(node.body, scope + name + '.')
                    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if any(ast.unparse(d).endswith(('property', '.setter', '.deleter'))
                               for d in node.decorator_list):
                            continue
                        local = scope + name
                        identity = module + '.' + local
                        owner = {'file': 'stubs/' + str(rel), 'line': node.lineno,
                                 'correction_owner': ('annotations/' + str(overlay))
                                     if (HOUDINI / 'annotations' / overlay).exists()
                                     else ('stubgen_houdini.py' if package == 'hou-stubs' else 'stubgen_houdini_libs.py'),
                                 'annotation_status': 'needs_annotation' if local in loose
                                 else 'annotated_by_existing_check'}
                        # All overloads must satisfy the existing loose-item check.
                        declarations.setdefault(identity, owner)
            tree = ast.parse(text)
            walk(tree.body)
            local_declarations = {node.name for node in tree.body
                                  if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
            for node in tree.body:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.asname:
                            aliases[module + '.' + alias.asname] = alias.name
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        parts = module.split('.') if path.name == '__init__.pyi' else module.split('.')[:-1]
                        parent = parts[:len(parts) - node.level + 1]
                        origin = '.'.join([*parent, *([node.module] if node.module else [])])
                    else:
                        origin = node.module or ''
                    for alias in node.names:
                        if alias.name == '*':
                            stars.setdefault(module, []).append(origin)
                        else:
                            aliases[module + '.' + (alias.asname or alias.name)] = origin + '.' + alias.name
                elif isinstance(node, ast.Assign) and isinstance(node.value, (ast.Name, ast.Attribute)):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            value = ast.unparse(node.value)
                            local = module + '.' + value
                            if local in aliases:
                                value = aliases[local]
                            elif isinstance(node.value, ast.Name) and value in local_declarations:
                                value = local
                            aliases[module + '.' + target.id] = value
            def scope_bindings(body):
                """Names bound without interpreting control flow or local bodies."""
                found = Counter()
                def visit(node):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        found[node.name] += 1
                    elif isinstance(node, (ast.Import, ast.ImportFrom)):
                        for item in node.names:
                            found[item.asname or item.name.split('.')[0]] += 1
                    elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                        found[node.id] += 1
                    elif isinstance(node, ast.ExceptHandler) and node.name:
                        found[node.name] += 1
                    elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
                        found[node.name] += 1
                    elif isinstance(node, ast.MatchMapping) and node.rest:
                        found[node.rest] += 1
                    for field, value in ast.iter_fields(node):
                        if field == 'body' and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                                                 ast.ClassDef, ast.Lambda)):
                            continue
                        for child in value if isinstance(value, list) else [value]:
                            if isinstance(child, ast.AST):
                                visit(child)
                for node in body:
                    visit(node)
                return found

            module_bindings = scope_bindings(tree.body)
            annotation_imports = {}
            star_lines = []
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and any(item.name == '*' for item in node.names):
                    star_lines.append(node.lineno)
                if isinstance(node, ast.ImportFrom) and node.module == 'typing' and not node.level:
                    for item in node.names:
                        if item.name == 'TypeAlias':
                            annotation_imports.setdefault(item.asname or item.name, []).append(node.lineno)
                elif isinstance(node, ast.Import):
                    for item in node.names:
                        if item.name == 'typing':
                            name = item.asname or item.name
                            annotation_imports.setdefault(name + '.TypeAlias', []).append(node.lineno)
            # Repeated identical imports have one origin. A final direct import
            # can dominate earlier wildcard imports; later/conditional stars or
            # any other binding of the annotation root remain unsupported.
            type_alias_annotations = {
                annotation: max(lines) for annotation, lines in annotation_imports.items()
                if module_bindings[annotation.split('.')[0]] == len(lines)
                and module_bindings['*'] == len(star_lines)
                and (not star_lines or max(star_lines) < max(lines))}

            # Callable fields use the same explicit binding authority as class
            # aliases. A spelling alone cannot establish a typing origin.
            callable_imports = {}
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and not node.level:
                    for item in node.names:
                        if ((node.module == 'typing' and item.name in ('ClassVar', 'Callable'))
                                or (node.module == 'collections.abc' and item.name == 'Callable')):
                            key = item.asname or item.name
                            callable_imports.setdefault(key, []).append((item.name, node.lineno))
                elif isinstance(node, ast.Import):
                    for item in node.names:
                        if item.name in ('typing', 'collections.abc'):
                            prefix = item.asname or item.name
                            kinds = ('ClassVar', 'Callable') if item.name == 'typing' else ('Callable',)
                            for kind in kinds:
                                callable_imports.setdefault(prefix + '.' + kind, []).append((kind, node.lineno))
            # Attribute writes can replace imported module members without
            # rebinding the module name itself. Reject those qualified roots.
            attribute_writes = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
                    attribute_writes.add(ast.unparse(node).split('.')[0])
            callable_origins = {
                spelling: (entries[0][0], max(line for _, line in entries))
                for spelling, entries in callable_imports.items()
                if len({kind for kind, _ in entries}) == 1
                and module_bindings[spelling.split('.')[0]] == len(entries)
                and spelling.split('.')[0] not in attribute_writes
                and module_bindings['*'] == len(star_lines)
                and (not star_lines or max(star_lines) < max(line for _, line in entries))}

            def supported_type(node, container=False):
                # Deliberately bounded syntax, not a new type evaluator. Unsupported
                # annotations stay out of this correspondence index.
                if isinstance(node, ast.Name):
                    return True
                if isinstance(node, ast.Attribute):
                    return supported_type(node.value)
                if isinstance(node, ast.Constant):
                    return node.value is None
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
                    return supported_type(node.left) and supported_type(node.right)
                if isinstance(node, ast.Subscript):
                    return supported_type(node.value) and supported_type(node.slice, container=True)
                if container and isinstance(node, (ast.Tuple, ast.List)):
                    return all(supported_type(item, container=True) for item in node.elts)
                return False

            def callable_fields(body, scope='', shadowed=()):
                bindings = scope_bindings(body)
                def imported(node, kind, line):
                    spelling = ast.unparse(node)
                    origin = callable_origins.get(spelling)
                    root = spelling.split('.')[0]
                    return (origin is not None and origin[0] == kind and line > origin[1]
                            and root not in bindings and not any(root in names for names in shadowed))
                for node in body:
                    if isinstance(node, ast.ClassDef) and bindings[node.name] == 1:
                        callable_fields(node.body, scope + node.name + '.',
                                        (*shadowed, set(bindings) if scope else set()))
                    elif (scope and isinstance(node, ast.AnnAssign)
                          and isinstance(node.target, ast.Name) and bindings[node.target.id] == 1
                          and not bindings['*']):
                        outer = node.annotation
                        if not (isinstance(outer, ast.Subscript)
                                and imported(outer.value, 'ClassVar', node.lineno)):
                            continue
                        inner = outer.slice
                        if not (isinstance(inner, ast.Subscript)
                                and imported(inner.value, 'Callable', node.lineno)
                                and isinstance(inner.slice, ast.Tuple) and len(inner.slice.elts) == 2):
                            continue
                        params, result = inner.slice.elts
                        if not (isinstance(params, ast.List)
                                or isinstance(params, ast.Constant) and params.value is Ellipsis):
                            continue
                        if not supported_type(result) or (isinstance(params, ast.List)
                                and not all(supported_type(item) for item in params.elts)):
                            continue
                        local = scope + node.target.id
                        declarations[module + '.' + local] = {
                            'file': 'stubs/' + str(rel), 'line': node.lineno,
                            'correction_owner': ('annotations/' + str(overlay))
                                if (HOUDINI / 'annotations' / overlay).exists()
                                else ('stubgen_houdini.py' if package == 'hou-stubs' else 'stubgen_houdini_libs.py'),
                            'annotation_status': 'needs_annotation'
                                if local in loose_fields or isinstance(params, ast.Constant)
                                else 'annotated_by_existing_check'}
            callable_fields(tree.body)

            class_symbols, alias_symbols = {}, set()
            def collect_class_symbols(body, scope=''):
                counts = scope_bindings(body)
                for node in body:
                    if isinstance(node, ast.ClassDef) and counts[node.name] == 1:
                        identity = module + '.' + scope + node.name
                        class_symbols[identity] = node.lineno
                        collect_class_symbols(node.body, scope + node.name + '.')
                    elif (scope and isinstance(node, ast.AnnAssign)
                          and isinstance(node.target, ast.Name) and counts[node.target.id] == 1
                          and ast.unparse(node.annotation) in type_alias_annotations):
                        alias_symbols.add(module + '.' + scope + node.target.id)
            collect_class_symbols(tree.body)

            def class_type_aliases(body, scope='', shadowed=()):
                bindings = scope_bindings(body)
                for node in body:
                    if isinstance(node, ast.ClassDef) and bindings[node.name] == 1:
                        class_type_aliases(node.body, scope + node.name + '.',
                                           (*shadowed, set(bindings) if scope else set()))
                    elif scope and isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                        annotation = ast.unparse(node.annotation)
                        root = annotation.split('.')[0]
                        if (annotation not in type_alias_annotations
                                or node.lineno < type_alias_annotations.get(annotation, 0) or root in bindings
                                or any(root in names for names in shadowed)
                                or bindings[node.target.id] != 1 or bindings['*']):
                            continue
                        if not isinstance(node.value, (ast.Name, ast.Attribute)):
                            continue
                        value = ast.unparse(node.value)
                        first = value.split('.')[0]
                        if first in bindings and bindings[first] == 1:
                            value = module + '.' + scope + value
                        elif first not in bindings and module_bindings[first] == 1:
                            defining_line = class_symbols.get(module + '.' + first)
                            if defining_line is None or star_lines and defining_line < max(star_lines):
                                continue
                            value = module + '.' + value
                        else:
                            continue
                        if value not in class_symbols and value not in alias_symbols:
                            continue
                        aliases[module + '.' + scope + node.target.id] = value
            class_type_aliases(tree.body)
    return declarations, aliases, stars, fingerprints


def resolve(identity, declarations, aliases, stars, seen=()):
    if identity in declarations:
        return identity
    if identity in seen:
        return None
    seen = (*seen, identity)
    pieces = identity.split('.')
    for split in range(len(pieces), 0, -1):
        prefix, rest = '.'.join(pieces[:split]), '.'.join(pieces[split:])
        edge = ('alias', prefix, aliases.get(prefix))
        if prefix in aliases:
            if edge in seen:
                return None
            return resolve(aliases[prefix] + ('.' + rest if rest else ''),
                             declarations, aliases, stars, (*seen, edge))
        candidates = {answer for source in stars.get(prefix, [])
                      if ('star', prefix, source) not in seen
                      and (answer := resolve(source + ('.' + rest if rest else ''),
                                            declarations, aliases, stars,
                                            (*seen, ('star', prefix, source))))}
        if len(candidates) == 1:
            return candidates.pop()
        if len(candidates) > 1:
            return None
    return None


def compare(records, declarations, aliases, stars, absent=(), expected_count=9744):
    ids = [row['id'] for row in records]
    if len(ids) != expected_count or len(set(ids)) != expected_count:
        raise ValueError('Historical register count or uniqueness differs from expected count')
    rows, used = [], set()
    for old in records:
        identity = old['id']
        exposures = old.get('public_exposures', [identity])
        mapped = {name: resolve(name, declarations, aliases, stars) for name in exposures}
        target = resolve(identity, declarations, aliases, stars)
        if not target:
            candidates = set(mapped.values()) - {None}
            target = next(iter(candidates)) if len(candidates) == 1 else None
        status = ('exact' if identity == target else 'alias') if target else (
                  'absent' if identity in absent else 'unresolved')
        used.update(value for value in mapped.values() if value)
        if target:
            used.add(target)
        owner = declarations.get(target)
        rows.append({'historical_identity': identity, 'target_identity': target,
                     'mapping_status': status, 'public_exposures': mapped,
                     'annotation_status': owner['annotation_status'] if owner else 'unknown',
                     'declaration_owner': owner,
                     'historical_annotation_status': bool(old.get('signature_typed')),
                     'historical_validation_status': old.get('validation_status'),
                     'native_evidence_ref': {'version': '22.0.429', 'input': 'historical_progress',
                                             'identity': identity,
                                             'receipts': sorted({e['native_receipt_sha256']
                                                 for e in old.get('validation_evidence', [])
                                                 if 'native_receipt_sha256' in e})},
                     'static_evidence_ref': {'version': '22.0.429', 'input': 'historical_progress',
                                             'identity': identity,
                                             'receipts': sorted({e['strict_result_sha256']
                                                 for e in old.get('validation_evidence', [])
                                                 if 'strict_result_sha256' in e})},
                     'target_native_evidence_ref': None, 'target_static_evidence_ref': None,
                     'remaining_boundary': {'owner': owner.get('correction_owner', owner['file']) if owner else 'annotate/compare_public_versions.py',
                         'needed': ['validate matching installed-package callers on build 508',
                                    'observe bounded build-508 runtime behavior'] if owner else
                                   ['resolve target identity using build-508 runtime evidence'],
                         'other_usage_branches': 'unvalidated'}})
    new = [{'identity': name, 'declaration_owner': owner,
            'status': 'not matched to the historical register; runtime presence not checked'}
           for name, owner in sorted(declarations.items())
           if name not in used and name.startswith(('hou.', 'pdg.')) and public(name)]
    return rows, new


def pinned_json(path, expected):
    actual = digest(path)
    if actual != expected:
        raise ValueError('Input digest mismatch: ' + path.name)
    return json.loads(path.read_text())


def reconcile_loaded_owners(records, declarations, aliases, stars, owned_provider):
    """Account for a frozen loaded cohort without treating bindings as owners.

    Legacy inputs lack function names and reconstruct defining providers from
    class spellings. New metadata is explicit, but mutable function names establish
    metadata/index correspondence only, outside established method-owner totals.
    This neither expands class aliases nor establishes a public denominator.
    """
    callables, properties, seen = [], [], set()
    for source in records:
        kind, identity = source['kind'], source['identity']
        if kind not in ('callable', 'function', 'property') or not public(identity):
            continue
        if identity in seen:
            raise ValueError('Duplicate public exposure: ' + identity)
        seen.add(identity)
        member = identity.rsplit('.', 1)[-1]
        owner = source.get('owner')
        if 'owner_provider' in source:
            provider, provider_basis = source['owner_provider'], 'recorded_owner_provider'
        elif owner and '.' in owner:
            provider, provider_basis = owner.rsplit('.', 1)[0], 'reconstructed_owner_spelling'
        else:
            provider, provider_basis = source.get('provider'), 'recorded_function_provider'
        sdk = owned_provider(provider, identity.split('.')[0]) if provider else False
        declared = source.get('declared_here')
        if kind == 'function':
            provenance = ('sdk_defined' if sdk else 'foreign_defined_or_imported'
                          if provider else 'unresolved')
        elif owner and provider and type(declared) is bool:
            provenance = (('sdk_defined' if declared else 'sdk_inherited') if sdk
                          else 'foreign_defined_or_imported' if declared
                          else 'foreign_inherited')
        else:
            provenance = 'unresolved'
        owner_identity = owner + '.' + member if owner else None
        function_metadata_usable = False
        if kind == 'function':
            name, qualified = source.get('function_name'), source.get('function_qualname')
            function_metadata_usable = (type(name) is str and type(qualified) is str
                and name == qualified.rsplit('.', 1)[-1]
                and all(part.isidentifier() for part in qualified.split('.')))
            if provider and function_metadata_usable:
                owner_identity = provider + '.' + qualified
        route_target = resolve(identity, declarations, aliases, stars)
        owner_target = (resolve(owner_identity, declarations, aliases, stars)
                        if owner_identity else None)
        conflict = bool(route_target and owner_target and route_target != owner_target)
        # Mutable function metadata is not independent ownership proof. It stays
        # separate even where both the exposed route and metadata candidate agree.
        established = owner_target if sdk and kind != 'function' and not conflict else None
        status = ('conflicting_targets' if conflict else 'resolved_sdk_owner'
                  if established else 'metadata_index_correspondence'
                  if sdk and kind == 'function' and owner_target
                  else 'foreign_contract' if provenance.startswith('foreign_')
                  else 'route_only' if route_target else 'unresolved')
        row = {**source, 'member_name': member, 'defining_provider': provider,
               'defining_provider_basis': provider_basis,
               'provenance': provenance, 'defining_owner_identity': owner_identity,
               'route_target': route_target, 'defining_owner_target': owner_target,
               'reconciliation_status': status, 'established_sdk_owner': established,
               'annotation_status': declarations[established]['annotation_status']
                   if established else 'unknown'}
        if kind == 'function':
            row['function_metadata_usable'] = function_metadata_usable
            row['metadata_candidate_annotation_status'] = (
                declarations[owner_target]['annotation_status'] if owner_target else 'unknown')
        (properties if kind == 'property' else callables).append(row)
    owners = sorted({row['established_sdk_owner'] for row in callables
                     if row['established_sdk_owner']})
    return {'callables': callables, 'properties': properties,
            'summary': {'callable_exposures': len(callables),
                        'property_exposures': len(properties),
                        'callable_provenance': dict(Counter(r['provenance'] for r in callables)),
                        'callable_reconciliation': dict(Counter(r['reconciliation_status']
                                                               for r in callables)),
                        'callable_annotation': dict(Counter(r['annotation_status']
                                                           for r in callables)),
                        'resolved_owner_with_unresolved_exposed_route': sum(
                            bool(r['established_sdk_owner']) and not r['route_target']
                            for r in callables),
                        'functions_without_recorded_original_name': sum(
                            r['kind'] == 'function' and not r['function_metadata_usable']
                            for r in callables),
                        'resolved_sdk_declaration_owners': len(owners)},
            'resolved_sdk_declaration_owners': owners,
            'full_public_denominator_known': False}


def reconcile_class_aliases(records, declarations, aliases, stars, owned_provider,
                            *, max_members=100000):
    """Derive direct stored-member spellings from same-child class aliases only.

    This does not perform attribute lookup, recursively expand aliases or establish
    runtime call behavior. Original observations stay outside the derived rows.
    """
    if max_members < 0:
        raise ValueError('Negative derived-member cap')
    classes, class_aliases, members, observed = {}, {}, {}, {}
    for row in records:
        identity, kind = row['identity'], row['kind']
        prior = observed.setdefault(identity, set())
        if prior and (kind in prior or prior | {kind} not in (
                {'singleton_namespace', 'class'}, {'singleton_namespace', 'class_alias'})):
            raise ValueError('Duplicate observed exposure: ' + identity)
        prior.add(kind)
        if kind in ('class', 'class_alias'):
            table = classes if kind == 'class' else class_aliases
            if identity in table:
                raise ValueError('Duplicate class exposure: ' + identity)
            table[identity] = row
        elif kind in ('callable', 'property'):
            parent = identity.rsplit('.', 1)[0]
            group = members.setdefault(parent, {})
            if identity in group:
                raise ValueError('Duplicate member exposure: ' + identity)
            group[identity] = row
    if classes.keys() & class_aliases.keys():
        raise ValueError('Class exposure also recorded as alias')
    dispositions, derived, complete = [], [], True
    for identity, alias in sorted(class_aliases.items()):
        if not public(identity):
            continue
        representative = alias.get('canonical_binding')
        cls = classes.get(representative)
        status = ('unprocessed_after_cap' if not complete else
                  'missing_representative_class' if cls is None else
                  'private_representative' if not public(representative) else
                  'foreign_representative' if not owned_provider(cls.get('provider', ''), identity.split('.')[0])
                  else 'derived')
        count = 0
        if status == 'derived':
            for source_identity, source in sorted(members.get(representative, {}).items()):
                suffix = source_identity[len(representative) + 1:]
                target = identity + '.' + suffix
                if not public(target):
                    continue
                if len(derived) >= max_members:
                    status, complete = 'member_cap_reached', False
                    break
                derived.append({**source, 'identity': target,
                                'derivation': 'same_child_class_alias_direct_stored_member',
                                'alias_class_identity': identity,
                                'representative_class_identity': representative,
                                'observed_member_identity': source_identity,
                                'observed_identity_collision': target in observed})
                count += 1
        dispositions.append({**alias, 'status': status, 'derived_member_count': count})
    result = reconcile_loaded_owners(derived, declarations, aliases, stars, owned_provider)
    for row in result['callables'] + result['properties']:
        representative_target = resolve(row['observed_member_identity'], declarations, aliases, stars)
        row['representative_route_target'] = representative_target
        row['alias_route_target'] = row['route_target']
        row['alias_representative_target_disagreement'] = bool(
            representative_target and row['route_target'] and representative_target != row['route_target'])
        targets = {target for target in (representative_target, row['route_target'],
                                         row['defining_owner_target']) if target}
        if row['observed_identity_collision'] or len(targets) > 1:
            row['reconciliation_status'] = 'conflicting_targets'
            row['established_sdk_owner'] = None
            row['annotation_status'] = 'unknown'
    callables = result['callables']
    owners = sorted({row['established_sdk_owner'] for row in callables
                     if row['established_sdk_owner']})
    result['resolved_sdk_declaration_owners'] = owners
    result['summary'].update(
        callable_reconciliation=dict(Counter(r['reconciliation_status'] for r in callables)),
        callable_annotation=dict(Counter(r['annotation_status'] for r in callables)),
        resolved_sdk_declaration_owners=len(owners),
        resolved_owner_with_unresolved_exposed_route=sum(
            bool(r['established_sdk_owner']) and not r['route_target'] for r in callables))
    result.update(complete=complete, class_alias_dispositions=dispositions,
                  class_alias_status_counts=dict(Counter(r['status'] for r in dispositions)),
                  derived_member_cap=max_members, original_observations_modified=False,
                  newly_typed=0, native_usage_delta=0, installed_usage_delta=0)
    return result


def verified_method_aliases(evidence, declarations):
    """Accept only eighteen inspected descriptor aliases, never infer inheritance."""
    if (not isinstance(evidence, dict) or evidence.get('complete') is not True
            or evidence.get('runtime_version') != '22.0.508'
            or not isinstance(evidence.get('methods'), list)):
        return {}
    pairs = [('hou.ChopNode.' + name, 'hou.OpNode.' + name, 'hou.OpNode')
             for name in ('inputsAsData', 'outputsAsData',
                          'setInputsFromData', 'setOutputsFromData')]
    pairs += [('hou.ApexNode.' + name, 'hou.Node.' + name, 'hou.Node')
              for name in ('inputsWithIndices', 'outputsWithIndices')]
    pairs += [('hou.webServer.ASGIWebSocket.' + name, '_hwebserver.PyWebSocket.' + name,
               '_hwebserver.PyWebSocket') for name in ('accept', 'close', 'send')]
    pairs += [('hou.webServer.haio.AsyncioHandle.cancelled', '_haio.PyAsyncioHandle.cancelled',
               '_haio.PyAsyncioHandle')]
    pairs += [('hou.webServer.haio.AsyncioTimer.' + name, '_haio.PyAsyncioTimer.' + name,
               '_haio.PyAsyncioTimer') for name in ('cancel', 'when')]
    pairs += [('hou._logging_FileSink.' + name, 'hou._logging_Sink.' + name,
               'hou._logging_Sink') for name in ('connect', 'connectedSources', 'disconnect', 'setFilterCallback')]
    pairs += [('hou.webServer.haio.AsyncioTimer.__init__', '_haio.PyAsyncioTimer.__init__',
               '_haio.PyAsyncioTimer'),
              ('pdg.FeedbackBegin.__setitem__', '_pdg.Node.__setitem__', '_pdg.Node')]
    aliases = {}
    for row in evidence['methods']:
        if not isinstance(row, dict):
            continue
        for identity, target, defining_class in pairs:
            if (row.get('historical_identity') == identity and row.get('target_identity') == target
                    and row.get('exists') is True and row.get('same_descriptor') is True
                    and row.get('verified') is True and row.get('defining_class') == defining_class
                    and target in declarations):
                aliases[identity] = target
    return aliases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--progress', type=Path, required=True)
    parser.add_argument('--progress-sha256', required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--inventory-sha256', required=True)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--stubs', type=Path, default=HOUDINI / 'stubs')
    parser.add_argument('--method-evidence', type=Path, help='Optional reviewed CHOP/Apex descriptor record')
    parser.add_argument('--method-evidence-sha256', help='Required digest when method evidence is supplied')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if bool(args.method_evidence) != bool(args.method_evidence_sha256):
        parser.error('--method-evidence and --method-evidence-sha256 must be supplied together')
    progress = pinned_json(args.progress, args.progress_sha256)
    inventory = pinned_json(args.inventory, args.inventory_sha256)
    tracking = progress['public_function_tracking']
    if tracking['inputs']['inventory_sha256'] != args.inventory_sha256:
        raise ValueError('Progress register is bound to a different inventory')
    if inventory['houdini_version'] != '22.0.429':
        raise ValueError('Historical runtime version differs from the reviewed pin')
    records = tracking['records']
    historical = {'annotated': sum(r['signature_typed'] for r in records),
                  'finite_native': sum(r['validation_status'] == 'finite_evidence_recorded' for r in records),
                  'denominator': len(records), 'version': inventory['houdini_version'],
                  'installed_static_completion': None, 'full_usage_completion': None}
    if (historical['annotated'], historical['finite_native'], historical['denominator']) != (9588, 5447, 9744):
        raise ValueError('Historical totals changed; retain and investigate the discrepancy')
    declarations, aliases, stars, fingerprints = declaration_index(args.stubs)
    if args.method_evidence:
        evidence = pinned_json(args.method_evidence, args.method_evidence_sha256)
        aliases.update(verified_method_aliases(evidence, declarations))
    rows, new = compare(records, declarations, aliases, stars)
    report = {'schema': 1, 'source_revision': args.source_revision,
              'inputs': {'historical_progress': args.progress_sha256,
                         'historical_runtime_inventory': args.inventory_sha256,
                         'target_stub_files': fingerprints},
              'tools': {'python': sys.version, 'adapter_sha256': digest(Path(__file__)),
                        'annotation_check_sha256': digest(HOUDINI / 'check_annotations.py')},
              'target': {'version': '22.0.508', 'runtime_enumerated': False,
                         'annotation_rule': 'check_annotations.loose_items; no alias type expansion',
                         'rows_with_linked_native_evidence': 0, 'rows_with_linked_installed_static_evidence': 0,
                         'validation_denominator': 'unknown; target runtime not enumerated',
                         'newly_typed': 0, 'full_usage_completion': None},
              'historical': historical, 'mapping_counts': dict(Counter(r['mapping_status'] for r in rows)),
              'annotation_counts': dict(Counter(r['annotation_status'] for r in rows)),
              'new_target_declarations': new, 'rows': rows}
    if args.method_evidence:
        report['inputs']['method_evidence'] = args.method_evidence_sha256
    # One historical row per line keeps later evidence-only changes reviewable.
    header = {key: value for key, value in report.items() if key != 'rows'}
    args.output.write_text(json.dumps(header, indent=2)[:-2] + ',\n  \"rows\": [\n' +
                           ',\n'.join('    ' + json.dumps(row, separators=(',', ':')) for row in rows) +
                           '\n  ]\n}\n')
    print(json.dumps({k: report[k] for k in ('historical', 'mapping_counts', 'annotation_counts', 'target')}, indent=2))


if __name__ == '__main__':
    main()
