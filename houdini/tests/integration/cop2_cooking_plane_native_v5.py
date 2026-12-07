"""One copied Python COP definition; four guarded one-pixel alpha buffer calls."""
import array
import ast
import builtins
import fcntl
import hashlib
import json
from pathlib import Path
import resource
import signal
import struct
import sys
import traceback
import types
import zipfile

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
CASES = ('bytes', 'array', 'memoryview', 'text')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def configure_installed_definition(hou, category, type_name, asset_path, rendered, plan, setup):
    """Edit parameters only after resolving the exact installed owned definition."""
    observed = setup['installed_definition'] = {'complete': False}
    selected = category.nodeTypes()[type_name]
    assert isinstance(selected, hou.OpNodeType) and selected.name() == type_name
    assert selected.category() == category
    definition = selected.definition()
    assert isinstance(definition, hou.HDADefinition)
    assert definition.nodeTypeName() == type_name and definition.nodeTypeCategory() == category
    assert Path(definition.libraryFilePath()).resolve() == asset_path.resolve()
    observed['identity_verified'] = True
    assert definition.setParmTemplateGroup(hou.ParmTemplateGroup(), create_backup=False) is None
    entries = definition.parmTemplateGroup().entries()
    assert type(entries) is tuple and entries == ()
    observed['parameter_entries'] = 0
    assert definition.minNumInputs() == definition.maxNumInputs() == 0
    sections = definition.sections()
    assert type(sections) is dict and set(sections) == set(plan['static_extraction_section_hashes']) - {'Tools.shelf'}
    assert sections['PythonCook'].contents() == rendered
    record_function_name_metadata(sections['FunctionName'].contents(), observed.setdefault('function_name_metadata', {}))
    for name in ('CreateScript', 'Help', 'TypePropertiesOptions', 'ExtraFileOptions'):
        assert hashlib.sha256(sections[name].contents().encode()).hexdigest() == plan['raw_api_section_references']['sections'][name]
    observed['sections_after_parameter_edit'] = {name: hashlib.sha256(section.contents().encode()).hexdigest() for name, section in sections.items()}
    observed['complete'] = True


def cleanup_owned(nodes, asset_path, installation_attempted, file_owned, hou, attempts):
    """Each owned cleanup runs despite earlier ordinary or fatal failures."""
    errors = []
    for path, node in reversed(nodes):
        row = {'kind': 'node', 'path': path, 'attempted': True, 'complete': False}
        attempts.append(row)
        try:
            returned = node.destroy()
            row['returned_none'] = returned is None
            row['absent'] = hou.node(path) is None
            assert returned is None and row['absent']
            row['complete'] = True
        except BaseException as error:
            row['error_type'] = type(error).__name__
            errors.append(dict(row))
    if installation_attempted:
        row = {'kind': 'library', 'path': str(asset_path), 'attempted': True, 'complete': False}
        attempts.append(row)
        try:
            returned = hou.hda.uninstallFile(str(asset_path), change_oplibraries_file=False)
            row['returned_none'] = returned is None
            row['absent'] = str(asset_path) not in hou.hda.loadedFiles()
            assert returned is None and row['absent']
            row['complete'] = True
        except BaseException as error:
            row['error_type'] = type(error).__name__
            errors.append(dict(row))
    if file_owned:
        row = {'kind': 'file', 'path': str(asset_path), 'attempted': True, 'complete': False}
        attempts.append(row)
        try:
            existed = asset_path.exists()
            if existed:
                asset_path.unlink()
            row.update(existed=existed, absent=not asset_path.exists())
            assert row['absent']
            row['complete'] = True
        except BaseException as error:
            row['error_type'] = type(error).__name__
            errors.append(dict(row))
    return errors


def read_events(root):
    path = root / 'callbacks.jsonl'
    if not path.exists():
        return []
    raw = path.read_bytes()
    assert len(raw) <= 65536
    values = [json.loads(line) for line in raw.splitlines()]
    assert len(values) <= 256 and all(type(row) is dict for row in values)
    return values


def check_events(events, case, phase, target_count):
    rows = [row for row in events if row.get('event') == 'callback'
            and row.get('case') == case and row.get('phase') == phase]
    assert rows and len(rows) <= 16
    assert all(row['complete'] and row['plane'] in ('C', 'A')
               and row['resolution'] == [1, 1] and row['returned_none'] for row in rows)
    selected = [row for row in rows if row['target_attempted']]
    assert len(selected) == target_count
    assert sum(row['plane'] == 'A' for row in rows) == 1
    assert sum(row['plane'] == 'C' for row in rows) <= 1
    if target_count:
        row = selected[0]
        assert row['plane'] == 'A' and row['input_bytes'] == 4 and row['input_preserved']
        assert row['input_sha256'] == hashlib.sha256(struct.pack('=f', 2.5)).hexdigest()
        assert row['input_type'] == {'bytes': 'bytes', 'array': 'array',
                                    'memoryview': 'memoryview', 'text': 'str'}[case]
        if case == 'memoryview':
            assert row['view_release_attempted'] and row['view_released']
    return rows


def pixels(node, expected_alpha, hou, observed):
    """Outside-callback actual readback, header observations precede byte assertions."""
    resolution = (node.xRes(), node.yRes())
    observed['resolution_types'] = [type(x).__name__ for x in resolution]
    assert all(type(x) is int for x in resolution)
    observed['resolution'] = list(resolution)
    assert resolution == (1, 1)
    for plane, count, expected in (('A', 1, struct.pack('=f', expected_alpha)),
                                   ('C', 3, struct.pack('=fff', 0.0, 0.0, 0.0))):
        row = {}; observed[plane] = row
        components = node.components(plane)
        row.update(components_type=type(components).__name__)
        assert type(components) is tuple and len(components) <= 4
        row['component_types'] = [type(x).__name__ for x in components]
        assert all(type(x) is str and len(x) <= 32 for x in components)
        row['components'] = list(components)
        assert len(components) == count
        depth = node.depth(plane)
        row.update(depth_type=type(depth).__name__)
        assert type(depth) is hou.EnumValue
        depth_name = depth.name()
        row['depth_name_type'] = type(depth_name).__name__
        assert type(depth_name) is str and len(depth_name) <= 32
        row['depth'] = depth_name
        assert depth == hou.imageDepth.Float32 and depth_name == 'Float32'
        raw = node.allPixelsAsString(plane, depth=hou.imageDepth.Float32)
        row.update(pixels_type=type(raw).__name__)
        assert type(raw) is bytes and len(raw) <= 16
        row.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), hex=raw.hex())
        assert raw == expected
    observed['complete'] = True
    return {'resolution': list(resolution), 'alpha_component_count': len(observed['A']['components']),
            'depth': observed['A']['depth'], 'zero_pixels': expected_alpha == 0.0}


def count_target_attempts(events, first_failure):
    """A terminal capacity failure may survive only in the first-failure record."""
    attempts = set()
    for row in events + ([first_failure] if first_failure is not None else []):
        if row.get('event') == 'callback' and row.get('target_attempted') is True:
            key = tuple(row[name] for name in ('case', 'phase', 'node', 'sequence'))
            assert all(type(x) is str for x in key[:3]) and type(key[3]) is int
            attempts.add(key)
    return len(attempts)


def admit_add_section_delegate(actual, module, hou, source, snapshot, observed):
    """Check the one documented source delegate; return its saved original only for binding checks."""
    assert type(actual) is types.FunctionType and type(module) is types.ModuleType
    observed['module_path'] = str(Path(module.__file__).resolve())
    assert Path(module.__file__).resolve() == source.resolve()
    reference = compile(source.read_text(), str(source), 'exec', flags=0,
                        dont_inherit=True, optimize=sys.flags.optimize)
    outer = next(code for code in reference.co_consts if type(code) is types.CodeType
                 and code.co_name == '_addSectionDelegate')
    expected = next(code for code in outer.co_consts if type(code) is types.CodeType
                    and code.co_name == 'addSection')
    checks = observed['checks'] = {
        'source_code': snapshot(actual.__code__) == snapshot(expected),
        'globals_are_module': actual.__globals__ is vars(module),
        'module_hou_is_sdk': vars(module).get('hou') is hou,
        'defaults': type(actual.__defaults__) is tuple and len(actual.__defaults__) == 2
            and type(actual.__defaults__[0]) is str and actual.__defaults__[0] == ''
            and actual.__defaults__[1] is hou.compressionType.NoCompression,
        'no_keyword_defaults': actual.__kwdefaults__ is None,
        'freevars': actual.__code__.co_freevars == ('orig_method',),
        'one_plain_cell': type(actual.__closure__) is tuple and len(actual.__closure__) == 1
            and type(actual.__closure__[0]) is types.CellType}
    assert all(checks.values()), checks
    original = actual.__closure__[0].cell_contents
    observed['original_is_function'] = type(original) is types.FunctionType
    assert observed['original_is_function']
    return original


def resolve_container_parent(hou, category, observed):
    """Resolve the fixed SDK example route /img -> img -> Cop2 before asset mutation."""
    parent = hou.node('/img')
    observed['parent_exists'] = parent is not None
    observed['parent_type'] = type(parent).__name__
    assert isinstance(parent, hou.Node)
    parent_category = parent.childTypeCategory()
    observed['parent_category_type'] = type(parent_category).__name__
    assert isinstance(parent_category, hou.NodeTypeCategory)
    name = parent_category.name()
    observed['parent_category_name_type'] = type(name).__name__
    assert type(name) is str and len(name) <= 64
    observed['parent_category_name'] = name
    mapping = parent_category.nodeTypes()
    observed['mapping_type'] = type(mapping).__name__
    assert type(mapping) is dict and len(mapping) <= 4096
    observed['mapping_count'] = len(mapping)
    selected = mapping.get('img')
    observed['selected_exists'] = selected is not None
    observed['selected_type'] = type(selected).__name__
    assert isinstance(selected, hou.NodeType)
    actual_name = selected.name()
    observed['selected_name_type'] = type(actual_name).__name__
    assert type(actual_name) is str and len(actual_name) <= 64
    observed['selected_name'] = actual_name
    assert actual_name == 'img'
    selected_parent = selected.category()
    observed['selected_parent_category_type'] = type(selected_parent).__name__
    assert isinstance(selected_parent, hou.NodeTypeCategory)
    same_parent = selected_parent == parent_category
    observed['selected_parent_comparison_type'] = type(same_parent).__name__
    assert type(same_parent) is bool
    observed['selected_parent_category_matches'] = same_parent
    assert same_parent is True
    child_category = selected.childTypeCategory()
    observed['selected_child_category_type'] = type(child_category).__name__
    assert isinstance(child_category, hou.NodeTypeCategory)
    child_name = child_category.name()
    observed['selected_child_category_name_type'] = type(child_name).__name__
    assert type(child_name) is str and len(child_name) <= 64
    observed['selected_child_category_name'] = child_name
    same_child = child_category == category
    observed['selected_child_comparison_type'] = type(same_child).__name__
    assert type(same_child) is bool
    observed['selected_child_category_matches'] = same_child
    assert same_child is True and child_name == 'Cop2'
    observed['complete'] = True
    return parent


def check_raw_section_references(actual, references, observed):
    """Raw API observations have their own reference kind; extraction renders are separate."""
    kind = references['kind']
    observed['reference_kind_type'] = type(kind).__name__
    assert type(kind) is str and len(kind) <= 64
    observed['reference_kind'] = kind
    assert kind == 'raw_HDASection_contents'
    expected = references['sections']
    assert type(actual) is dict and type(expected) is dict
    assert set(actual) == set(expected)
    assert all(type(name) is str and type(value) is str and len(value) == 64
               for name, value in actual.items())
    observed['section_count'] = len(actual)
    observed['matching_sections'] = sum(actual[name] == expected[name] for name in actual)
    assert actual == expected
    observed['complete'] = True


def record_function_name_metadata(value, observed):
    """A renamed definition need not retain its old serialized FunctionName metadata."""
    observed['type'] = type(value).__name__
    assert type(value) is str and len(value) <= 4096
    raw = value.encode()
    observed.update(characters=len(value), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    observed['complete'] = True


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__), 'plan_sha256': digest(plan_path),
              'actual_providers': {}, 'source_bindings': {}, 'observations': [],
              'target_calls_expected': 4, 'target_calls_attempted': 0,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0,
              'cleanup': {'attempts': [], 'complete': False}}
    nodes = []
    asset_path = root / 'fixture.hda'
    installation_attempted = file_owned = False
    hou = pdg = None
    before_scene = before_contexts = before_libraries = None
    primary = None
    def expired(signum, frame):
        raise TimeoutError('Python COP finite contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as archive:
                assert hashlib.sha256(archive.read(pin['member'])).hexdigest() == pin['sha256']
        import hou
        import _hou
        import pdg
        import _pdg
        import _struct
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg),
                             ('array', array), ('_struct', _struct), ('fcntl', fcntl)]:
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == plan['providers'][name], name
        assert hou.applicationVersion() == (22, 0, 508)
        result['runtime_version'] = hou.applicationVersionString()
        delegate_pin = plan['add_section_delegate']
        delegate_module = sys.modules['houpythonportion.HDADefinition']
        delegate_path = Path(delegate_pin['path'])
        assert digest(delegate_path) == delegate_pin['sha256']
        result['actual_providers']['houpythonportion.HDADefinition'] = {
            'path': str(Path(delegate_module.__file__).resolve()), 'sha256': digest(delegate_module.__file__)}
        assert result['actual_providers']['houpythonportion.HDADefinition'] == delegate_pin
        before_scene = {path: tuple(hou.node(path).children()) for path in ('/obj', '/img')}
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        before_libraries = tuple(sorted(hou.hda.loadedFiles()))
        assert str(asset_path) not in before_libraries and not asset_path.exists()
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec', flags=0,
                            dont_inherit=True, optimize=sys.flags.optimize)
        code_helper = Path(plan['code_helper']['path'])
        assert digest(code_helper) == plan['code_helper']['sha256']
        helper_tree = ast.parse(code_helper.read_text())
        code_namespace = {'types': types, 'struct': struct, 'json': json}
        code_namespace['CODE_FIELDS'] = ast.literal_eval(next(
            n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        selected = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef)
                    and n.name in ('code_value', 'code_snapshot')]
        assert len(selected) == 2
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(code_helper), 'exec'), code_namespace)
        snapshot = code_namespace['code_snapshot']
        for row in plan['binding_methods']:
            owner, name = row['class'], row['method']
            if owner is None:
                actual = vars(hou)[name]
                expected = next(x for x in reference.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = name
            else:
                receiver = vars(hou)[owner]
                if row.get('namespace_instance'):
                    assert type(receiver).__name__ == owner and type(receiver).__module__ == 'hou'
                    receiver = type(receiver)
                actual = vars(receiver)[name]
                cls = next(x for x in reference.co_consts
                           if type(x) is types.CodeType and x.co_name == owner)
                expected = next(x for x in cls.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = owner + '_' + name
            if row.get('add_section_delegate'):
                assert owner == 'HDADefinition' and name == 'addSection'
                actual = admit_add_section_delegate(actual, delegate_module, hou, delegate_path,
                    snapshot, result.setdefault('add_section_delegate', {}))
            target_name = row.get('native_target', target_name)
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ == (tuple(row['expected_defaults']) if 'expected_defaults' in row else None)
                          and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType
                          and native.__module__ == '_hou' and native.__name__ == target_name}
            for extra in row.get('additional_native_targets', []):
                target = getattr(_hou, extra)
                checks['builtin_' + extra] = (type(target) is types.BuiltinFunctionType
                    and target.__module__ == '_hou' and target.__name__ == extra)
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values()), (owner, name, checks)
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        assert struct.calcsize('=f') == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        setup = result['setup'] = {'stage': 'prerequisites'}
        category = hou.cop2NodeTypeCategory()
        setup['receiver_prerequisite'] = {}
        parent = resolve_container_parent(hou, category, setup['receiver_prerequisite'])
        assert category.name() == 'Cop2'
        type_name = 'cg_stubs_pixels_' + hashlib.sha256(str(root).encode()).hexdigest()[:16]
        container_name = 'cg_stubs_pixels_' + hashlib.sha256(str(root).encode()).hexdigest()[16:32]
        container_path = '/img/' + container_name
        node_paths = {case: container_path + '/' + case for case in CASES}
        assert type_name not in category.nodeTypes() and hou.node(container_path) is None
        setup.update(type_name=type_name, container_path=container_path, node_paths=node_paths)
        sample = Path(plan['sdk_sample']['path'])
        definitions = hou.hda.definitionsInFile(str(sample))
        assert type(definitions) is tuple and len(definitions) == 1
        original = definitions[0]
        assert original.nodeTypeCategory() == category and original.nodeTypeName() == 'multistamp'
        assert Path(original.libraryFilePath()).resolve() == sample.resolve()
        sections = original.sections()
        assert type(sections) is dict and set(sections) == set(plan['static_extraction_section_hashes'])
        actual_sections = {}
        for name, section in sections.items():
            contents = section.contents()
            assert type(contents) is str and len(contents) <= 65536
            actual_sections[name] = hashlib.sha256(contents.encode()).hexdigest()
        setup['original_sections'] = actual_sections
        raw_reference = plan['raw_api_section_references']
        assert raw_reference['sdk_sample_sha256'] == plan['sdk_sample']['sha256']
        setup['raw_section_reference'] = {}
        check_raw_section_references(actual_sections, raw_reference, setup['raw_section_reference'])
        renderer_path = Path(plan['renderer']['path'])
        namespace = {}
        exec(compile(renderer_path.read_text(), str(renderer_path), 'exec'), namespace)
        rendered = namespace['render_callback'](Path(plan['callback']['path']).read_text(),
            Path(plan['measurement_helper']['path']).read_text(), str(root), type_name, node_paths)
        (root / 'PythonCook.py').write_text(rendered)
        setup['rendered_callback_sha256'] = hashlib.sha256(rendered.encode()).hexdigest()
        setup['stage'] = 'copy_owned_definition'
        # The exclusive child root owns this exact disposable path even if copy partially fails.
        file_owned = True
        assert original.copyToHDAFile(str(asset_path), new_name=type_name,
                                     new_menu_name='Finite pixel buffer fixture') is None
        copied = hou.hda.definitionsInFile(str(asset_path))
        assert type(copied) is tuple and len(copied) == 1
        definition = copied[0]
        assert definition.nodeTypeName() == type_name and definition.nodeTypeCategory() == category
        assert Path(definition.libraryFilePath()).resolve() == asset_path.resolve()
        assert definition.setMinNumInputs(0) is None and definition.setMaxNumInputs(0) is None
        assert definition.minNumInputs() == definition.maxNumInputs() == 0
        assert definition.sections()['Tools.shelf'].destroy() is None
        definition.addSection('PythonCook', rendered)
        owned_sections = definition.sections()
        assert 'Tools.shelf' not in owned_sections
        assert owned_sections['PythonCook'].contents() == rendered
        setup['copied_function_name_metadata'] = {}
        record_function_name_metadata(owned_sections['FunctionName'].contents(), setup['copied_function_name_metadata'])
        for name in ('CreateScript', 'Help', 'TypePropertiesOptions', 'ExtraFileOptions'):
            assert hashlib.sha256(owned_sections[name].contents().encode()).hexdigest() == plan['raw_api_section_references']['sections'][name]
        setup['owned_asset_sha256'] = digest(asset_path)
        setup['owned_sections'] = {name: hashlib.sha256(section.contents().encode()).hexdigest()
                                   for name, section in owned_sections.items()}
        setup['stage'] = 'install_owned_definition'
        installation_attempted = True
        assert hou.hda.installFile(str(asset_path), change_oplibraries_file=False, force_use_assets=False) is None
        assert str(asset_path) in hou.hda.loadedFiles()
        assert type_name in category.nodeTypes()
        setup['stage'] = 'configure_installed_definition'
        configure_installed_definition(hou, category, type_name, asset_path, rendered, plan, setup)
        setup['owned_asset_sha256_after_parameter_edit'] = digest(asset_path)
        setup['stage'] = 'owned_container'
        container = parent.createNode('img', node_name=container_name,
            run_init_scripts=False, load_contents=False, exact_type_name=True)
        nodes.append((container_path, container))
        assert container.path() == container_path and container.childTypeCategory() == category
        assert container.children() == ()
        for case in CASES:
            row = {'case': case, 'stage': 'owned_node', 'complete': False}
            result['observations'].append(row)
            node = container.createNode(type_name, node_name=case, run_init_scripts=False,
                load_contents=False, exact_type_name=True)
            nodes.append((node_paths[case], node))
            assert isinstance(node, hou.Cop2Node) and node.path() == node_paths[case]
            assert node.type().name() == type_name
            assert Path(node.type().definition().libraryFilePath()).resolve() == asset_path.resolve()
            assert node.type().definition().sections()['PythonCook'].contents() == rendered
            for key, value in {'case': case, 'phase': 'preflight', 'callbacks': '0', 'target_calls': '0'}.items():
                assert node.setUserData('cg_stubs_' + key, value) is None
            row['stage'] = 'preflight'
            before = row['preflight'] = {}
            metadata = pixels(node, 0.0, hou, before)
            assert node.userData('cg_stubs_target_calls') == '0'
            assert not (root / 'callback-first-failure.json').exists()
            row['preflight_callbacks'] = check_events(read_events(root), case, 'preflight', 0)
            assert node.setUserData('cg_stubs_preflight', json.dumps(metadata, sort_keys=True)) is None
            assert node.setUserData('cg_stubs_phase', 'target') is None
            assert node.setUserData('cg_stubs_callbacks', '0') is None
            row['stage'] = 'force_cook'
            returned = node.cook(force=True)
            row['cook_returned_none'] = returned is None
            assert returned is None
            row['stage'] = 'readback'
            after = row['readback'] = {}
            pixels(node, 2.5, hou, after)
            assert node.userData('cg_stubs_target_calls') == '1'
            assert not (root / 'callback-first-failure.json').exists()
            row['target_callbacks'] = check_events(read_events(root), case, 'target', 1)
            assert node.setUserData('cg_stubs_phase', 'done') is None
            row.update(stage='completed', complete=True)
        assert len(result['observations']) == 4 and all(row['complete'] for row in result['observations'])
        assert len({id(value) for _, value in nodes}) == 5
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result['error_type'] = type(error).__name__
        result['traceback'] = traceback.format_exc()
    finally:
        signal.alarm(0)
        if hou is not None:
            errors = cleanup_owned(nodes, asset_path, installation_attempted, file_owned,
                                   hou, result['cleanup']['attempts'])
            result['cleanup']['errors'] = errors
            try:
                result['cleanup']['owned_nodes_absent'] = all(hou.node(path) is None for path, _ in nodes)
                result['cleanup']['owned_library_absent'] = str(asset_path) not in hou.hda.loadedFiles()
                result['cleanup']['owned_file_absent'] = not asset_path.exists()
                result['cleanup']['sdk_sample_preserved'] = digest(plan['sdk_sample']['path']) == plan['sdk_sample']['sha256']
                if before_scene is not None:
                    result['cleanup']['scene_preserved'] = all(tuple(hou.node(path).children()) == previous
                                                              for path, previous in before_scene.items())
                if before_contexts is not None:
                    result['cleanup']['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
                if before_libraries is not None:
                    result['cleanup']['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
                if result.get('setup', {}).get('type_name'):
                    result['cleanup']['owned_type_absent'] = result['setup']['type_name'] not in hou.cop2NodeTypeCategory().nodeTypes()
                result['cleanup']['complete'] = not errors and all(value is True for key, value in result['cleanup'].items()
                    if key not in ('attempts', 'errors', 'complete'))
            except BaseException as error:
                result['cleanup'].update(complete=False, verification_error_type=type(error).__name__)
        try:
            events = read_events(root)
            result['callback_events'] = events
            failure = root / 'callback-first-failure.json'
            if failure.exists():
                assert failure.stat().st_size <= 8192
                result['callback_first_failure'] = json.loads(failure.read_text())
            result['target_calls_attempted'] = count_target_attempts(events, result.get('callback_first_failure'))
            result['complete'] = primary is None and result.get('contract_completed') is True and result['cleanup']['complete'] and not failure.exists() and result['target_calls_attempted'] == 4
        except BaseException as error:
            result.update(complete=False, log_error_type=type(error).__name__)
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_attempted': result['target_calls_attempted'],
                          'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
