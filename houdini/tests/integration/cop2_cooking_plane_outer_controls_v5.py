"""Execute selected outer gates and independent cleanup without importing the SDK."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import types

P = Path(__file__).parent
child = P / 'cop2_cooking_plane_native_v5.py'
namespace = {'struct': struct, 'hashlib': hashlib, 'json': json, 'types': types, 'Path': Path, 'sys': __import__('sys')}
selected = [node for node in ast.parse(child.read_text()).body if isinstance(node, ast.FunctionDef)
            and node.name in ('cleanup_owned', 'read_events', 'check_events', 'pixels', 'count_target_attempts', 'admit_add_section_delegate', 'resolve_container_parent', 'check_raw_section_references', 'record_function_name_metadata', 'configure_installed_definition')]
assert len(selected) == 10
exec(compile(ast.Module(body=selected, type_ignores=[]), str(child), 'exec'), namespace)
checks = []
def check(name, body):
    body()
    checks.append({'name': name, 'passed': True})
def rejected(body):
    try:
        body()
    except (AssertionError, TypeError, ValueError):
        return
    raise AssertionError('Invalid observation admitted')

class Fatal(BaseException):
    pass
class File:
    def __init__(self, present=True, error=None):
        self.present, self.error = present, error
        self.calls = []
    def __str__(self): return '/owned/fixture.hda'
    def exists(self): return self.present
    def unlink(self):
        self.calls.append('unlink')
        if self.error: raise self.error
        self.present = False
class Node:
    def __init__(self, path, objects, error=None):
        self.path, self.objects, self.error = path, objects, error
        self.calls = []
        objects[path] = self
    def destroy(self):
        self.calls.append('destroy')
        if self.error: raise self.error
        del self.objects[self.path]
class HDA:
    def __init__(self, error=None):
        self.loaded, self.error, self.calls = ('/owned/fixture.hda',), error, []
    def uninstallFile(self, path, *, change_oplibraries_file):
        assert path == '/owned/fixture.hda' and change_oplibraries_file is False
        self.calls.append(path)
        if self.error: raise self.error
        self.loaded = ()
    def loadedFiles(self): return self.loaded

def cleanup_case(node_error=None, library_error=None, file_error=None, installed=True, owned=True):
    objects = {}
    nodes = [('/owned/parent', Node('/owned/parent', objects)),
             ('/owned/parent/child', Node('/owned/parent/child', objects, node_error))]
    file = File(error=file_error)
    hda = HDA(library_error)
    hou = types.SimpleNamespace(hda=hda, node=objects.get)
    attempts = []
    errors = namespace['cleanup_owned'](nodes, file, installed, owned, hou, attempts)
    assert len(attempts) == 2 + installed + owned
    assert [row['path'] for row in attempts[:2]] == ['/owned/parent/child', '/owned/parent']
    assert all(node.calls == ['destroy'] for _, node in nodes)
    assert len(hda.calls) == int(installed) and len(file.calls) == int(owned)
    expected_errors = int(node_error is not None) + int(library_error is not None and installed) + int(file_error is not None and owned)
    assert len(errors) == expected_errors
    assert sum(row['complete'] for row in attempts) == len(attempts) - expected_errors

check('normal_reverse_cleanup', cleanup_case)
for label, error in [('ordinary', RuntimeError()), ('fatal', Fatal())]:
    for part in ('node', 'library', 'file'):
        check(part + '_' + label + '_does_not_skip_other_cleanup',
              lambda part=part, error=error: cleanup_case(**{part + '_error': error}))
check('all_fatal_cleanup_attempts_retained', lambda: cleanup_case(Fatal(), Fatal(), Fatal()))
check('partial_install_still_uninstalls_and_removes', lambda: cleanup_case(Fatal(), installed=True))
check('unattempted_install_not_uninstalled', lambda: cleanup_case(installed=False))
check('unowned_file_never_removed', lambda: cleanup_case(installed=False, owned=False))

class Depth:
    def name(self): return 'Float32'
float32 = Depth()
hou = types.SimpleNamespace(EnumValue=Depth, imageDepth=types.SimpleNamespace(Float32=float32))
class Pixels:
    def __init__(self, alpha=0.0):
        self.alpha = alpha
        self.res = (1, 1)
        self.component_counts = {'A': ('A',), 'C': ('R', 'G', 'B')}
        self.plane_depth = float32
        self.raw_override = None
        self.calls = []
    def xRes(self): return self.res[0]
    def yRes(self): return self.res[1]
    def components(self, plane): return self.component_counts[plane]
    def depth(self, plane): return self.plane_depth
    def allPixelsAsString(self, plane, *, depth):
        assert depth is float32
        self.calls.append(plane)
        if self.raw_override is not None: return self.raw_override
        return struct.pack('=f', self.alpha) if plane == 'A' else struct.pack('=fff', 0., 0., 0.)

def pixels_case(value):
    node, observed = Pixels(value), {}
    metadata = namespace['pixels'](node, value, hou, observed)
    assert observed['complete'] and node.calls == ['A', 'C']
    assert metadata == {'resolution': [1, 1], 'alpha_component_count': 1,
                        'depth': 'Float32', 'zero_pixels': value == 0.0}
check('actual_zero_preflight_metadata', lambda: pixels_case(0.0))
check('actual_target_alpha_and_three_component_color', lambda: pixels_case(2.5))
for label, attribute, value in [('bool_resolution', 'res', (True, 1)),
                              ('large_resolution', 'res', (2, 1)),
                              ('wrong_alpha_components', 'component_counts', {'A': ('R', 'G', 'B')}),
                              ('non_enum_depth', 'plane_depth', 'Float32'),
                              ('wrong_alpha_bytes', 'raw_override', b'bad'),
                              ('wrong_alpha_type', 'raw_override', [0.0])]:
    def control(attribute=attribute, value=value):
        node = Pixels()
        setattr(node, attribute, value)
        rejected(lambda: namespace['pixels'](node, 0.0, hou, {}))
    check(label + '_refused', control)

def event(case='bytes', phase='target', plane='A', attempted=True):
    row = {'event': 'callback', 'case': case, 'phase': phase, 'plane': plane,
           'complete': True, 'resolution': [1, 1], 'returned_none': True,
           'target_attempted': attempted}
    if attempted:
        row.update(input_bytes=4, input_preserved=True,
                   input_sha256=hashlib.sha256(struct.pack('=f', 2.5)).hexdigest(),
                   input_type={'bytes': 'bytes', 'array': 'array', 'memoryview': 'memoryview', 'text': 'str'}[case])
        if case == 'memoryview': row.update(view_release_attempted=True, view_released=True)
    return row
for case in ('bytes', 'array', 'memoryview', 'text'):
    check(case + '_one_target_admitted', lambda case=case: namespace['check_events']([event(case)], case, 'target', 1))
check('helper_only_preflight_zero_selected_calls', lambda: namespace['check_events'](
    [event(phase='preflight', attempted=False), event(phase='preflight', plane='C', attempted=False)], 'bytes', 'preflight', 0))
check('duplicate_target_refused', lambda: rejected(lambda: namespace['check_events']([event(), event()], 'bytes', 'target', 1)))
for field, value in [('complete', False), ('input_preserved', False), ('returned_none', False),
                     ('input_bytes', 12), ('input_type', 'list'), ('input_sha256', 'wrong')]:
    def control(field=field, value=value):
        row = event(); row[field] = value
        rejected(lambda: namespace['check_events']([row], 'bytes', 'target', 1))
    check('target_' + field + '_failure_refused', control)
check('memoryview_release_failure_refused', lambda: rejected(lambda: namespace['check_events'](
    [dict(event('memoryview'), view_released=False)], 'memoryview', 'target', 1)))

# A refused native-shaped value must leave a result that strict JSON can save.
def safe_refusal(attribute, value):
    node = Pixels()
    setattr(node, attribute, value)
    observed = {}
    rejected(lambda: namespace['pixels'](node, 0.0, hou, observed))
    json.dumps(observed, allow_nan=False)
for label, attribute, value in [
    ('opaque_resolution', 'res', (object(), 1)),
    ('nan_resolution', 'res', (float('nan'), 1)),
    ('infinite_resolution', 'res', (1, float('inf'))),
    ('opaque_alpha_component', 'component_counts', {'A': (object(),)}),
    ('opaque_color_component', 'component_counts', {'A': ('A',), 'C': (object(), 'G', 'B')}),
    ('nan_alpha_component', 'component_counts', {'A': (float('nan'),)}),
    ('oversize_component', 'component_counts', {'A': ('x' * 33,)})]:
    check(label + '_refusal_is_strict_json', lambda attribute=attribute, value=value: safe_refusal(attribute, value))
for label, error in [('ordinary', RuntimeError()), ('fatal', Fatal())]:
    def partial_getter(error=error):
        node = Pixels()
        def fail(): raise error
        node.yRes = fail
        observed = {}
        try: namespace['pixels'](node, 0.0, hou, observed)
        except BaseException as caught: assert caught is error
        else: raise AssertionError('Getter failure swallowed')
        json.dumps(observed, allow_nan=False)
    check('partial_' + label + '_getter_result_is_strict_json', partial_getter)

# Reuse only the existing fake-callback setup; do not rerun its unchanged54 controls.
callback_controls = P / 'cop2_cooking_plane_callback_controls.py'
callback_tree = ast.parse(callback_controls.read_text())
prefix = []
for statement in callback_tree.body:
    if isinstance(statement, ast.For): break
    prefix.append(statement)
cb = {'__file__': str(callback_controls)}
exec(compile(ast.Module(body=prefix, type_ignores=[]), str(callback_controls), 'exec'), cb)

def capacity_attempt_count(mode):
    cb['files'].clear(); cb['events'].clear()
    cb['ns']['MAX_LOG_BYTES'] = 65536
    node = cb['Node']('memoryview', 'target', mode)
    node.data['cg_stubs_preflight'] = json.dumps(cb['metadata'])
    events, error = cb['invoke'](node)
    prefix = [row for row in events if row['event'] in ('callback_entry', 'target_entry')]
    capacity = sum(len(json.dumps(row, sort_keys=True, allow_nan=False).encode()) + 1 for row in prefix)
    assert len(prefix) == 2
    cb['files'].clear(); cb['events'].clear()
    cb['ns']['MAX_LOG_BYTES'] = capacity
    node = cb['Node']('memoryview', 'target', mode)
    node.data['cg_stubs_preflight'] = json.dumps(cb['metadata'])
    events, error = cb['invoke'](node)
    failure = json.loads(cb['files']['callback-first-failure.json'])
    assert len(node.targets) == 1 and error is not None and failure['target_attempted']
    assert not any(row.get('event') == 'callback' and row.get('target_attempted') for row in events)
    assert namespace['count_target_attempts'](events, failure) == 1
    assert namespace['count_target_attempts'](events + [failure], failure) == 1
    assert namespace['count_target_attempts'](events, None) == 0
    json.dumps({'events': events, 'first_failure': failure}, allow_nan=False)
for mode in ('normal', 'ordinary_target', 'fatal_target'):
    check(mode + '_actual_capacity_attempt_retained_and_deduplicated', lambda mode=mode: capacity_attempt_count(mode))


# Compile the exact installed delegate without importing/executing SDK modules.
patch_source = Path(__import__('os').environ['HFS']) / 'houdini/python3.13libs/houpythonportion/HDADefinition.py'
patch_tree = ast.parse(patch_source.read_text())
factory = next(n for n in patch_tree.body if isinstance(n, ast.FunctionDef) and n.name == '_addSectionDelegate')
patch_module = types.ModuleType('fake.hda_source')
patch_module.__file__ = str(patch_source)
sdk_hou = types.SimpleNamespace(compressionType=types.SimpleNamespace(NoCompression=object()))
patch_module.hou = sdk_hou
exec(compile(ast.Module(body=[factory], type_ignores=[]), str(patch_source), 'exec'), vars(patch_module))
def original(*args): return None
# Compare exact source snapshots with the existing helper, rather than a new code comparator.
code_helper = Path.cwd() / 'houdini/tests/integration/hou_retained_cleanup_native.py'
helper_tree = ast.parse(code_helper.read_text())
code_ns = {'types': types, 'struct': struct, 'json': json}
code_ns['CODE_FIELDS'] = ast.literal_eval(next(n.value for n in helper_tree.body if isinstance(n, ast.Assign)
    and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
code_functions = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
exec(compile(ast.Module(body=code_functions, type_ignores=[]), str(code_helper), 'exec'), code_ns)
def delegate_case(mode='normal'):
    function = patch_module._addSectionDelegate(original)
    module = patch_module
    if mode == 'defaults': function.__defaults__ = ('', object())
    elif mode == 'contents_default': function.__defaults__ = (b'', sdk_hou.compressionType.NoCompression)
    elif mode == 'closure':
        function = patch_module._addSectionDelegate(object())
    elif mode == 'globals':
        function = types.FunctionType(function.__code__, dict(vars(patch_module)),
            function.__name__, function.__defaults__, function.__closure__)
    elif mode == 'code':
        replacement = compile('def other(): return None', str(patch_source), 'exec').co_consts[0]
        # An unrelated function is rejected before its different closure can be trusted.
        function = types.FunctionType(replacement, vars(patch_module))
    observed = {}
    def admit():
        return namespace['admit_add_section_delegate'](function, module, sdk_hou,
            patch_source, code_ns['code_snapshot'], observed)
    if mode == 'normal': assert admit() is original
    else: rejected(admit)
    json.dumps(observed, allow_nan=False)
for mode in ('normal', 'defaults', 'contents_default', 'closure', 'globals', 'code'):
    check('exact_source_delegate_' + mode, lambda mode=mode: delegate_case(mode))


# The saved original is judged by the existing exact raw-wrapper guard expression.
main_function = next(n for n in ast.parse(child.read_text()).body if isinstance(n, ast.FunctionDef) and n.name == 'main')
guard = next(n.value for n in ast.walk(main_function) if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == 'checks' for t in n.targets)
             and isinstance(n.value, ast.Dict))
# The native builtin identity was observed in v1; these SDK-free controls select the exact Python guard fields.
python_guard = ast.Dict(keys=[key for key in guard.keys if key.value != 'builtin_target'],
                        values=[value for key, value in zip(guard.keys, guard.values) if key.value != 'builtin_target'])
python_guard = compile(ast.fix_missing_locations(ast.Expression(body=python_guard)), str(child), 'eval')
sdk_source = Path(__import__('os').environ['HFS']) / 'houdini/python3.13libs/hou.py'
sdk_reference = compile(sdk_source.read_text(), str(sdk_source), 'exec', flags=0,
                        dont_inherit=True, optimize=__import__('sys').flags.optimize)
sdk_class = next(code for code in sdk_reference.co_consts if type(code) is types.CodeType and code.co_name == 'HDADefinition')
expected = next(code for code in sdk_class.co_consts if type(code) is types.CodeType and code.co_name == 'addSection')
forwarded = []
def toy_native(*args):
    forwarded.append(args)
    return 'sentinel'
extension = types.SimpleNamespace(HDADefinition_addSection=toy_native)
sdk_hou._hou = extension
sdk_original = types.FunctionType(expected, vars(sdk_hou))
def original_guard(function):
    return eval(python_guard, {'actual': function, 'hou': sdk_hou, '_hou': extension,
        'row': {}, 'snapshot': code_ns['code_snapshot'], 'expected': expected, 'types': types})
def exact_original_guard(): assert all(original_guard(sdk_original).values())
check('captured_exact_generated_original_guard', exact_original_guard)
for mode in ('code', 'globals', 'defaults'):
    def wrong_original(mode=mode):
        function = sdk_original
        if mode == 'code': function = original
        elif mode == 'globals': function = types.FunctionType(expected, dict(vars(sdk_hou)))
        elif mode == 'defaults': function = types.FunctionType(expected, vars(sdk_hou), argdefs=('',))
        delegated = patch_module._addSectionDelegate(function)
        captured = namespace['admit_add_section_delegate'](delegated, patch_module, sdk_hou,
            patch_source, code_ns['code_snapshot'], {})
        assert not all(original_guard(captured).values())
    check('captured_original_' + mode + '_refused_by_existing_guard', wrong_original)
for label, call in [('positional', lambda f: f('receiver', 'PythonCook', 'code')),
                    ('keyword', lambda f: f('receiver', name='PythonCook', contents='code'))]:
    def forwarding(call=call):
        forwarded.clear()
        function = patch_module._addSectionDelegate(sdk_original)
        assert call(function) == 'sentinel'
        assert forwarded == [('receiver', 'PythonCook', 'code', sdk_hou.compressionType.NoCompression)]
    check('exact_delegate_' + label + '_forwarding', forwarding)
# Wrong provider and closure shapes remain refusals without executing any SDK code.
def wrong_provider():
    function = patch_module._addSectionDelegate(sdk_original)
    module = types.ModuleType('wrong'); module.__file__ = '/wrong/source.py'; module.hou = sdk_hou
    rejected(lambda: namespace['admit_add_section_delegate'](function, module, sdk_hou, patch_source, code_ns['code_snapshot'], {}))
check('delegate_wrong_module_provider_refused', wrong_provider)
# AttributeError from an unrelated object is also a refusal, so supply its enum field to exercise identity specifically.
def wrong_hou_identity():
    function = patch_module._addSectionDelegate(sdk_original)
    other_hou = types.SimpleNamespace(compressionType=sdk_hou.compressionType)
    rejected(lambda: namespace['admit_add_section_delegate'](function, patch_module, other_hou, patch_source, code_ns['code_snapshot'], {}))
check('delegate_wrong_hou_identity_refused', wrong_hou_identity)
for body in ('def factory(other):\n def addSection(*args): return other(*args)\n return addSection\n',
             'def factory(a,b):\n def addSection(*args): return a(*args), b\n return addSection\n'):
    def wrong_closure(body=body):
        scope = {}; exec(compile(body, '<wrong closure>', 'exec'), scope)
        function = scope['factory'](*([original] * scope['factory'].__code__.co_argcount))
        rejected(lambda: namespace['admit_add_section_delegate'](function, patch_module, sdk_hou, patch_source, code_ns['code_snapshot'], {}))
    check('delegate_wrong_closure_' + str(len(checks)) + '_refused', wrong_closure)


# Source-documented receiver route; no asset side effect can occur inside this resolver.
class ReceiverCategory:
    def __init__(self, name): self.value = name; self.mapping = {}
    def name(self): return self.value
    def nodeTypes(self): return self.mapping
    def __eq__(self, other): return getattr(self, 'equality_result', self is other)
class ReceiverType:
    def __init__(self, parent, child): self.parent, self.child, self.value = parent, child, 'img'
    def name(self): return self.value
    def category(self): return self.parent
    def childTypeCategory(self): return self.child
class ReceiverParent:
    def __init__(self, category): self.category = category
    def childTypeCategory(self): return self.category

def receiver_case(mode='normal'):
    child = ReceiverCategory('Cop2')
    parent_category = ReceiverCategory('ExistingActualCategory')
    selected = ReceiverType(parent_category, child)
    parent_category.mapping = {'img': selected}
    parent = ReceiverParent(parent_category)
    actual_parent = parent
    expected = child
    if mode == 'missing_parent': actual_parent = None
    elif mode == 'wrong_parent': actual_parent = object()
    elif mode == 'wrong_category': parent.category = object()
    elif mode == 'opaque_category_name': parent_category.value = object()
    elif mode == 'nan_category_name': parent_category.value = float('nan')
    elif mode == 'infinite_category_name': parent_category.value = float('inf')
    elif mode == 'oversize_category_name': parent_category.value = 'x' * 65
    elif mode == 'wrong_mapping': parent_category.mapping = object()
    elif mode == 'missing_img': parent_category.mapping = {'cop2net': selected}
    elif mode == 'wrong_selected_type': parent_category.mapping = {'img': object()}
    elif mode == 'opaque_selected_name': selected.value = object()
    elif mode == 'nan_selected_name': selected.value = float('nan')
    elif mode == 'wrong_selected_name': selected.value = 'cop2net'
    elif mode == 'wrong_selected_parent': selected.parent = ReceiverCategory('Other')
    elif mode == 'wrong_selected_parent_type': selected.parent = object()
    elif mode.startswith('parent_comparison_'):
        parent_category.equality_result = {'opaque': object(), 'nan': float('nan'), 'infinite': float('inf'), 'integer': 1}[mode.rsplit('_', 1)[1]]
    elif mode.startswith('child_comparison_'):
        child.equality_result = {'opaque': object(), 'nan': float('nan'), 'infinite': float('inf'), 'integer': 1}[mode.rsplit('_', 1)[1]]
    elif mode == 'wrong_child_category': selected.child = object()
    elif mode == 'opaque_child_name': child.value = object()
    elif mode == 'nan_child_name': child.value = float('nan')
    elif mode == 'wrong_child_name': child.value = 'Sop'
    elif mode == 'wrong_child_identity': expected = ReceiverCategory('Cop2')
    hou = types.SimpleNamespace(Node=ReceiverParent, NodeTypeCategory=ReceiverCategory,
        NodeType=ReceiverType, node=lambda path: actual_parent if path == '/img' else None)
    observed = {}
    def resolve(): return namespace['resolve_container_parent'](hou, expected, observed)
    if mode == 'normal':
        assert resolve() is parent and observed['complete']
        assert observed['parent_category_name'] == 'ExistingActualCategory'
        assert observed['selected_name'] == 'img' and observed['selected_child_category_name'] == 'Cop2'
    else:
        rejected(resolve)
        assert observed.get('complete') is not True
    json.dumps(observed, allow_nan=False)
for mode in ('normal', 'missing_parent', 'wrong_parent', 'wrong_category', 'opaque_category_name',
             'nan_category_name', 'infinite_category_name', 'oversize_category_name', 'wrong_mapping',
             'missing_img', 'wrong_selected_type', 'opaque_selected_name', 'nan_selected_name',
             'wrong_selected_name', 'wrong_selected_parent', 'wrong_child_category', 'opaque_child_name',
             'nan_child_name', 'wrong_child_name', 'wrong_child_identity', 'wrong_selected_parent_type',
             'parent_comparison_opaque', 'parent_comparison_nan', 'parent_comparison_infinite', 'parent_comparison_integer',
             'child_comparison_opaque', 'child_comparison_nan', 'child_comparison_infinite', 'child_comparison_integer'):
    check('fixed_receiver_' + mode + '_strict_json', lambda mode=mode: receiver_case(mode))


# Actual reference maps come from a retained pre-mutation V3 read of the pinned sample.
fixture = json.loads((P / 'cop2-cooking-plane-buffer-evidence.json').read_text())['control_fixture_plan']
raw_sections = fixture['raw_api_section_references']['sections']
static_sections = fixture['static_extraction_section_hashes']
assert len(raw_sections) == len(static_sections) == 8
assert [name for name in raw_sections if raw_sections[name] != static_sections[name]] == ['ExtraFileOptions']
def section_case(mode='normal'):
    actual = dict(raw_sections)
    references = {'kind': 'raw_HDASection_contents', 'sections': dict(raw_sections)}
    if mode == 'swapped_kind': references['kind'] = 'hotl_x_rendered_text'
    elif mode == 'swapped_content': references['sections'] = dict(static_sections)
    elif mode == 'changed_raw_content': actual['PythonCook'] = hashlib.sha256(b'changed').hexdigest()
    elif mode == 'changed_binary_content': actual['ExtraFileOptions'] = hashlib.sha256(b'changed').hexdigest()
    elif mode == 'missing_section': actual.pop('ExtraFileOptions')
    observed = {}
    def validate(): namespace['check_raw_section_references'](actual, references, observed)
    if mode == 'normal':
        validate()
        assert observed['complete'] and observed['matching_sections'] == 8
    else:
        rejected(validate)
        assert observed.get('complete') is not True
    json.dumps(observed, allow_nan=False)
for mode in ('normal', 'swapped_kind', 'swapped_content', 'changed_raw_content', 'changed_binary_content', 'missing_section'):
    check('separate_raw_api_section_reference_' + mode, lambda mode=mode: section_case(mode))


for name, value in [('prior_name', 'multistamp'), ('renamed_metadata', 'cg_stubs_pixels_unique'),
                    ('bounded_opaque_encoding_not_inferred', 'metadata\nvalue')]:
    def recorded(value=value):
        observed = {}
        namespace['record_function_name_metadata'](value, observed)
        assert observed['complete'] and observed['sha256'] == hashlib.sha256(value.encode()).hexdigest()
        assert observed['bytes'] == len(value.encode())
        json.dumps(observed, allow_nan=False)
    check('copied_function_name_' + name + '_observed_not_immutable', recorded)
for name, value in [('opaque', object()), ('nan', float('nan')), ('oversize', 'x' * 4097)]:
    def refused(value=value):
        observed = {}
        rejected(lambda: namespace['record_function_name_metadata'](value, observed))
        json.dumps(observed, allow_nan=False)
    check('copied_function_name_' + name + '_refused_strict_json', refused)

# Execute the exact new installed-definition boundary with independent fakes.
class InstalledGroup:
    def __init__(self, entries=()): self.value = entries
    def entries(self): return self.value
class InstalledSection:
    def __init__(self, value): self.value = value
    def contents(self): return self.value
class InstalledDefinition:
    def __init__(self, category, mode):
        self.category, self.mode, self.edits = category, mode, 0
    def nodeTypeName(self): return 'owned' if self.mode != 'wrong_definition_name' else 'other'
    def nodeTypeCategory(self): return self.category
    def libraryFilePath(self): return '/owned/fixture.hda' if self.mode != 'wrong_library' else '/original/sample.hda'
    def setParmTemplateGroup(self, group, *, create_backup):
        assert isinstance(group, InstalledGroup) and create_backup is False
        self.edits += 1
        if self.mode == 'parameter_error': raise RuntimeError('parameter edit failed')
        if self.mode == 'parameter_fatal': raise Fatal()
    def parmTemplateGroup(self): return InstalledGroup(('unexpected',) if self.mode == 'nonempty' else ())
    def minNumInputs(self): return 0
    def maxNumInputs(self): return 1 if self.mode == 'wrong_inputs' else 0
    def sections(self):
        sections = {name: InstalledSection(value) for name, value in contents.items()}
        sections['PythonCook'] = InstalledSection('bad' if self.mode == 'changed_callback' else 'rendered')
        sections['DialogScript'] = InstalledSection('intentionally changed parameters')
        if self.mode == 'shelf_reappears': sections['Tools.shelf'] = InstalledSection('shelf')
        if self.mode == 'changed_create_script': sections['CreateScript'] = InstalledSection('bad')
        return sections
class InstalledType:
    def __init__(self, category, definition, mode): self.owner,self.asset,self.mode=category,definition,mode
    def name(self): return 'other' if self.mode == 'wrong_type' else 'owned'
    def category(self): return self.owner
    def definition(self): return self.asset
contents = {'PythonCook':'rendered','DialogScript':'old parameters','FunctionName':'renamed',
            'CreateScript':'original script','Help':'','TypePropertiesOptions':'options','ExtraFileOptions':'raw'}
install_plan = {'static_extraction_section_hashes': dict.fromkeys([*contents,'Tools.shelf']),
                'raw_api_section_references': {'sections':{name:hashlib.sha256(value.encode()).hexdigest() for name,value in contents.items()}}}
def installed_case(mode='normal'):
    category=types.SimpleNamespace()
    definition=InstalledDefinition(category, mode)
    selected=InstalledType(category, definition, mode)
    category.nodeTypes=lambda:{'owned':selected}
    hou=types.SimpleNamespace(OpNodeType=InstalledType,HDADefinition=InstalledDefinition,ParmTemplateGroup=InstalledGroup)
    observed={}
    def configure(): namespace['configure_installed_definition'](hou, category, 'owned', Path('/owned/fixture.hda'), 'rendered', install_plan, observed)
    if mode=='normal':
        configure();assert observed['installed_definition']['complete'] and definition.edits==1
        assert observed['installed_definition']['parameter_entries']==0
    else:
        try: configure()
        except (AssertionError,RuntimeError,Fatal): pass
        else: raise AssertionError('Invalid installed definition admitted')
        assert not observed['installed_definition']['complete']
        if mode in ('wrong_type','wrong_definition_name','wrong_library'): assert definition.edits==0
    json.dumps(observed,allow_nan=False)
for mode in ('normal','wrong_type','wrong_definition_name','wrong_library','parameter_error','parameter_fatal','nonempty','wrong_inputs','changed_callback','shelf_reappears','changed_create_script'):
    check('installed_owned_definition_'+mode,lambda mode=mode:installed_case(mode))
# Pin admission order to actual main AST, so successful fake checks cannot hide an early receiver.
main = next(n for n in ast.parse(child.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='main')
main_text = ast.unparse(main)
def lifecycle_order():
    needles=["definition.sections()['Tools.shelf'].destroy()", "definition.addSection('PythonCook', rendered)",
             "assert owned_sections['PythonCook'].contents() == rendered", 'installation_attempted = True',
             'hou.hda.installFile(', 'configure_installed_definition(', "parent.createNode("]
    positions=[main_text.index(n) for n in needles]
    assert positions==sorted(positions)
    assert 'setParmTemplateGroup' not in main_text
check('sanitize_install_parameter_readback_before_any_receiver_ast',lifecycle_order)
# Actual cleanup routine must admit zero nodes after failed parameter update.
def parameter_failure_cleanup():
    objects={};file=File();hda=HDA();attempts=[]
    hou=types.SimpleNamespace(hda=hda,node=objects.get)
    assert namespace['cleanup_owned']([],file,True,True,hou,attempts)==[]
    assert [row['kind'] for row in attempts]==['library','file']
    assert all(row['complete'] for row in attempts)
check('failed_parameter_edit_zero_nodes_uninstall_remove',parameter_failure_cleanup)

report = {'passed': True, 'completed': len(checks), 'expected': len(checks), 'checks': checks,
          'child_sha256': hashlib.sha256(child.read_bytes()).hexdigest(),
          'controls_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'callback_controls_setup_sha256': hashlib.sha256(callback_controls.read_bytes()).hexdigest(),
          'sdk_imports': 0, 'native_runs': 0, 'newly_typed_delta': 0,
          'limits': 'SDK-free outer gates and independent cleanup only; actual asset/cook/cache remains unproved.'}
(P / 'cop2-cooking-plane-v5-outer-controls-20261208.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': report['passed'], 'completed': len(checks)}))
