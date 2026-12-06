"""Read one launch's PDG discovery paths without loading discovered modules."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1])
result = {
    'complete': False, 'newly_typed': 0, 'existing_signature_improvements': 0,
    'property_annotation_improvements': 0, 'native_usage_delta': 0,
    'installed_usage_delta': 0, 'full_public_denominator_known': False,
    'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'discovered_modules_imported_by_exercise': False,
    'registration_called_by_exercise': False,
    'queries': {},
}
before = None


def timeout(signum, frame):
    raise TimeoutError('PDG path query deadline')


def strings(value, limit):
    assert type(value) is list and len(value) <= limit
    assert all(type(item) is str and len(item) <= 4096 for item in value)
    return value


def query(name, call, limit):
    record = {'attempted': True, 'completed': False}
    result['queries'][name] = record
    value = call()
    record['completed'] = True
    # Keep bounded discriminating evidence before rejecting an unexpected shape.
    observed = {'type': type(value).__name__}
    if type(value) is list:
        observed['length'] = len(value)
        observed['items'] = [
            {'type': type(item).__name__, 'value': item[:4096]}
            if type(item) is str else {'type': type(item).__name__}
            for item in value[:4096]
        ]
        observed['truncated'] = len(value) > 4096 or any(
            type(item) is str and len(item) > 4096 for item in value[:4096])
    record['observed'] = observed
    checked = strings(value, limit)
    record['validated'] = True
    return checked


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    import hou
    import _pdg

    assert hou.applicationVersion() == (22, 0, 508)
    assert sorted(os.sched_getaffinity(0)) == [2, 3]
    assert not hou.isUIAvailable()
    provider = Path(_pdg.__file__)
    assert provider.parent == Path('/opt/hfs22.0.508/houdini/python3.13libs')
    result['provider_sha256'] = hashlib.sha256(provider.read_bytes()).hexdigest()
    # Compare after the required SDK imports: the queries must add no type modules.
    before = {name for name in sys.modules if name.startswith('pdg.types.')}
    result['search_paths'] = query('searchPath', _pdg.TypeRegistry.searchPath, 128)
    result['module_paths'] = query(
        'globPythonModules', lambda: _pdg.TypeRegistry.globPythonModules(False, True), 4096)
    result['skip_names'] = query('moduleSkipList', _pdg.TypeRegistry.moduleSkipList, 256)
    assert all(Path(path).is_absolute() for path in result['module_paths'])
    after = {name for name in sys.modules if name.startswith('pdg.types.')}
    result['added_pdg_type_modules'] = sorted(after - before)
    assert before == after
    result['affinity'] = [2, 3]
    result['query_calls'] = 3
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    if before is not None:
        after = {name for name in sys.modules if name.startswith('pdg.types.')}
        result['added_pdg_type_modules'] = sorted(after - before)
        result['removed_pdg_type_modules'] = sorted(before - after)
        result['query_type_modules_unchanged'] = before == after
        if before != after:
            result['complete'] = False
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
