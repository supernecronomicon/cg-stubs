"""Execute the real callback branches without importing the Houdini SDK."""
from pathlib import Path
import array
import ast
import builtins
import hashlib
import json
import struct
import sys
import types

P = Path(__file__).parent
child = P / 'cop2_cooking_plane_callback.py'
helper = Path.cwd() / 'houdini/tests/integration/geometry_attribute_buffer_native.py'
if not helper.exists():
    helper = Path(__file__).with_name('geometry_attribute_buffer_native.py')
assert not {'hou', '_hou', 'pdg', '_pdg'} & set(sys.modules)
events = []
files = {}


class Writer:
    def __init__(self, name, mode):
        self.name = name
        self.mode = mode

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def write(self, text):
        files[self.name] += text
        if self.name == 'callbacks.jsonl':
            events.append(json.loads(text))

    def fileno(self):
        return 11

    def seek(self, offset, whence):
        assert (offset, whence) == (0, 2)

    def tell(self):
        return len(files[self.name].encode('utf-8'))

    def flush(self):
        pass


class FakePath:
    def __init__(self, value, name=None):
        assert value == '/owned-root'
        self.value = value
        self.name = name

    def __truediv__(self, value):
        assert value in ('callbacks.jsonl', 'callback-first-failure.json')
        return FakePath(self.value, value)

    def open(self, mode):
        assert mode in ('a+', 'x')
        if mode == 'x' and self.name in files:
            raise FileExistsError()
        files.setdefault(self.name, '')
        return Writer(self.name, mode)


class Node:
    def __init__(self, case='bytes', phase='preflight', mode='normal'):
        self.case = case
        self.mode = mode
        self.data = {'cg_stubs_case': case, 'cg_stubs_phase': phase,
                     'cg_stubs_callbacks': '0', 'cg_stubs_target_calls': '0'}
        self.helpers = []
        self.targets = []
        self.raw = b'\0' * 4
        self.last_value = None

    def type(self):
        return types.SimpleNamespace(name=lambda: 'wrong' if self.mode == 'wrong_type' else 'cg_stubs_owned_type')

    def path(self):
        return '/owned/wrong' if self.mode == 'wrong_path' else '/owned/' + self.case

    def userData(self, key):
        return self.data.get(key)

    def setUserData(self, key, value):
        assert type(value) is str
        self.data[key] = value

    def setPixelsOfCookingPlane(self, values):
        self.helpers.append(values)
        if self.mode == 'fatal_helper':
            raise KeyboardInterrupt()
        self.raw = array.array('f', values).tobytes()
        return False if self.mode == 'bad_helper_return' else None

    def setPixelsOfCookingPlaneFromString(self, value):
        self.targets.append(type(value).__name__)
        self.last_value = value
        if self.mode == 'ordinary_target':
            raise ValueError()
        if self.mode == 'fatal_target':
            raise KeyboardInterrupt()
        self.raw = ns['payload_bytes'](value)
        if self.mode == 'mutates_input' and type(value) is array.array:
            value[0] = value[0] ^ 1
        return 1 if self.mode == 'bad_target_return' else None


ns = {'array': array, 'hashlib': hashlib, 'json': json, 'struct': struct,
      'Path': FakePath, 'FIXTURE_DIRECTORY': '/owned-root', 'EXPECTED_TYPE': 'cg_stubs_owned_type',
      'EXPECTED_NODE_PATHS': {case: '/owned/' + case for case in ('bytes', 'array', 'memoryview', 'text')},
      'CASES': ('bytes', 'array', 'memoryview', 'text'), 'hou': types.SimpleNamespace(
          Cop2Node=Node, imageDepth=types.SimpleNamespace(Float32='Float32'))}
renderer = P / 'render_cop2_cooking_plane_callback.py'
render_ns = {}
exec(compile(renderer.read_text(), str(renderer), 'exec'), render_ns)
rendered = render_ns['render_callback'](child.read_text(), helper.read_text(),
                                      '/owned-root', 'cg_stubs_owned_type', ns['EXPECTED_NODE_PATHS'])
original_import = builtins.__import__
fake_hou = ns['hou']
def only_fake_sdk(name, globals=None, locals=None, fromlist=(), level=0):
    if name == 'hou':
        return fake_hou
    assert name not in ('_hou', 'pdg', '_pdg')
    return original_import(name, globals, locals, fromlist, level)
ns['__builtins__'] = {**vars(builtins), '__import__': only_fake_sdk}
exec(compile(rendered, '<owned PythonCook>', 'exec'), ns)
assert ns['FIXTURE_DIRECTORY'] == '/owned-root' and ns['EXPECTED_TYPE'] == 'cg_stubs_owned_type'
ns['Path'] = FakePath
def flock(fd, operation):
    assert fd == 11 and operation in (1, 2)
ns['fcntl'] = types.SimpleNamespace(flock=flock, LOCK_EX=1, LOCK_UN=2)
metadata = {'resolution': [1, 1], 'alpha_component_count': 1, 'depth': 'Float32', 'zero_pixels': True}
results = []


def record(name, passed):
    assert passed, name
    results.append({'name': name, 'passed': True})


def invoke(node, plane='A', resolution=(1, 1)):
    before = len(events)
    error_type = None
    try:
        ns['cook'](node, plane, resolution)
    except BaseException as error:
        error_type = type(error).__name__
    observed = events[before:]
    json.dumps(observed, allow_nan=False)
    return observed, error_type


for case in ns['CASES']:
    node = Node(case)
    observed, error = invoke(node)
    record(case + '_preflight_zero_no_target', error is None and node.helpers == [(0.0,)]
           and not node.targets and node.raw == b'\0' * 4 and observed[-1]['complete'])
    node.data.update(cg_stubs_phase='target', cg_stubs_preflight=json.dumps(metadata))
    observed, error = invoke(node)
    record(case + '_one_target_exact_four_byte_float_and_input_preserved', error is None
           and len(node.targets) == 1 and node.raw == struct.pack('=f', 2.5)
           and observed[-1]['input_preserved'] and observed[-1]['returned_none']
           and node.data['cg_stubs_target_calls'] == '1')
    record(case + '_entry_and_completion_retained', [x['event'] for x in observed]
           == ['callback_entry', 'target_entry', 'callback'])
    if case == 'memoryview':
        released = False
        try:
            node.last_value.tobytes()
        except ValueError:
            released = True
        record('actual_view_released_after_success', released and observed[-1]['view_released'])
    before = len(node.targets)
    observed, error = invoke(node)
    record(case + '_recook_refused_without_another_target', error == 'AssertionError'
           and len(node.targets) == before and not observed[-1]['complete'])

for phase in ('preflight', 'target'):
    node = Node(phase=phase)
    observed, error = invoke(node, 'C')
    record(phase + '_color_three_floats_never_alpha_bytes', error is None
           and node.helpers == [(0.0, 0.0, 0.0)] and node.raw == b'\0' * 12
           and not node.targets and observed[-1]['helper'] == 'three_component_color_zero')

for label, plane, resolution in [('unknown_plane', 'Z', (1, 1)), ('wrong_size', 'A', (2, 1)),
                                 ('bool_size', 'A', (True, 1)), ('wrong_arity', 'A', (1,))]:
    node = Node()
    observed, error = invoke(node, plane, resolution)
    record(label + '_refused_before_any_setter', error == 'AssertionError'
           and not node.targets and not node.helpers and not observed[-1]['complete'])

for mode in ('wrong_type', 'wrong_path', 'fatal_helper', 'bad_helper_return'):
    node = Node(mode=mode)
    observed, error = invoke(node)
    record(mode + '_retained_without_target', error is not None and not node.targets
           and not observed[-1]['complete'] and observed[-1]['error_type'] == error)

for label, update in [('component_bool', {'alpha_component_count': True}),
                       ('component_count', {'alpha_component_count': 3}),
                       ('wrong_depth', {'depth': 'Int8'}), ('missing_zero_proof', {'zero_pixels': False}),
                       ('integer_zero_proof', {'zero_pixels': 1}), ('bool_metadata_size', {'resolution': [True, 1]}),
                       ('extra_key', {'extra': 1})]:
    node = Node(phase='target')
    node.data['cg_stubs_preflight'] = json.dumps({**metadata, **update})
    observed, error = invoke(node)
    record(label + '_metadata_refused_before_target', error == 'AssertionError' and not node.targets
           and not observed[-1]['complete'])

for mode in ('ordinary_target', 'fatal_target', 'bad_target_return', 'mutates_input'):
    node = Node('memoryview' if mode != 'mutates_input' else 'array', 'target', mode)
    node.data['cg_stubs_preflight'] = json.dumps(metadata)
    observed, error = invoke(node)
    record(mode + '_target_failure_retained_once', error is not None and len(node.targets) == 1
           and not observed[-1]['complete'] and observed[-1]['target_attempted'])
    if mode != 'mutates_input':
        released = False
        try:
            node.last_value.tobytes()
        except ValueError:
            released = True
        record(mode + '_view_released_independently', released and observed[-1]['view_released'])

for label, key, value in [('callback_limit', 'cg_stubs_callbacks', '16'),
                         ('unknown_case', 'cg_stubs_case', 'other'),
                         ('late_callback', 'cg_stubs_phase', 'done')]:
    node = Node()
    node.data[key] = value
    observed, error = invoke(node)
    record(label + '_refused_without_setter', error == 'AssertionError' and not node.targets
           and not node.helpers and not observed[-1]['complete'])

for label, key, value in [('limit', 'cg_stubs_callbacks', '16'),
                         ('invalid_phase', 'cg_stubs_phase', 'done')]:
    files.clear()
    events.clear()
    node = Node()
    node.data[key] = value
    invoke(node)
    first = files['callback-first-failure.json']
    for _ in range(1000):
        invoke(node)
    record(label + '_1001_refusals_keep_first_failure_and_bounded_files',
           files['callback-first-failure.json'] == first
           and len(files['callbacks.jsonl'].encode()) <= ns['MAX_LOG_BYTES']
           and len(first.encode()) <= 8192 and len(events) < 1001
           and not node.targets and not node.helpers)

for mode in ('ordinary_target', 'fatal_target', 'normal'):
    files.clear()
    events.clear()
    node = Node('memoryview', 'target', mode)
    node.data['cg_stubs_preflight'] = json.dumps(metadata)
    observed, error = invoke(node)
    prefix = [x for x in observed if x['event'] in ('callback_entry', 'target_entry')]
    limit = sum(len(json.dumps(x, sort_keys=True, allow_nan=False).encode()) + 1 for x in prefix)
    assert len(prefix) == 2
    files.clear()
    events.clear()
    ns['MAX_LOG_BYTES'] = limit
    node = Node('memoryview', 'target', mode)
    node.data['cg_stubs_preflight'] = json.dumps(metadata)
    observed, error = invoke(node)
    first = files['callback-first-failure.json']
    failure = json.loads(first)
    expected_error = {'ordinary_target': 'ValueError', 'fatal_target': 'KeyboardInterrupt',
                      'normal': 'CallbackLogCapacityExceeded'}[mode]
    released = False
    try:
        node.last_value.tobytes()
    except ValueError:
        released = True
    record(mode + '_at_log_boundary_retains_one_actual_attempt_and_view_cleanup',
           error is not None and len(node.targets) == 1 and failure['target_attempted']
           and failure['error_type'] == expected_error and failure['view_released']
           and released and not failure['complete'])
    for _ in range(40):
        invoke(node)
    record(mode + '_boundary_repeats_cannot_grow_or_repeat_target',
           len(files['callbacks.jsonl'].encode()) <= limit
           and files['callback-first-failure.json'] == first and len(node.targets) == 1)
    ns['MAX_LOG_BYTES'] = 65536

files.clear()
events.clear()
before = len(events)
rejected = False
try:
    ns['append_event']({'oversize': 'x' * 8192})
except AssertionError:
    rejected = True
record('oversize_log_refused_before_write', rejected and len(events) == before)
record('explicit_generator_metadata', ns['output_planes_to_cook'](None) == ('C', 'A')
       and ns['required_input_planes'](None, 'A') == () and ns['resolution'](None) == (1, 1)
       and ns['depth'](None, 'A') == 'Float32' and ns['frame_range'](None) is None)
report = {'passed': True, 'SDK_imported': False, 'completed': f'{len(results)}/{len(results)}',
          'callback_sha256': hashlib.sha256(child.read_bytes()).hexdigest(),
          'shared_helper_sha256': hashlib.sha256(helper.read_bytes()).hexdigest(),
          'renderer_sha256': hashlib.sha256(renderer.read_bytes()).hexdigest(),
          'final_rendered_section_sha256': hashlib.sha256(rendered.encode()).hexdigest(),
          'final_section_executed_with_fake_sdk': True,
          'controls': results, 'native_usage_credit': 0,
          'limits': ['SDK-free callback paths only. Copied Python type, actual metadata/cook scheduling, '
                     'cache invalidation, native pixel writes/readback and outer cleanup remain unproved.']}
(P / 'cop2-cooking-plane-callback-controls-20261208.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': True, 'completed': report['completed'], 'SDK_imported': False}))
