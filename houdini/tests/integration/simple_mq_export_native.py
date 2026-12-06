"""Finite simple_mq export identity, with zero function annotation or API call credit."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg
sys.path.insert(0, str(Path(__file__).parent))
from static_loaded_surface import InventoryLimit, collect
from prototype import capture_surface as helpers


def expired(signum, frame):
    raise InventoryLimit('90-second inventory deadline')


signal.signal(signal.SIGALRM, expired)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'rows': [], 'newly_typed': 0, 'native_usage_delta': 0,
          'call_usage_credit': 0, 'singleton_namespaces_expanded': False,
          'full_public_denominator_known': False,
          'scope': 'Three function and two enum export identities only; no helper or service calls; import initializes one TLS default config with zero constructor/usage credit; not full denominator.',
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'ac7d5dc92651c4d55a099c4979db144a70bb9955a324950f9fc6e47c5789bd16'
    signal.alarm(90)
    from types import ModuleType
    import importlib
    expected_source = Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/utils/simple_mq.py')
    assert hashlib.sha256(expected_source.read_bytes()).hexdigest() == '5ab03789d381f6cd2ed4d257917470dffa1bd0ce6d00a407368d74384fe04ed1'
    required = ('pdg', 'pdg.job.callbackserver', 'pdgutils', '_pdgutils')
    result['dependency_preflight'] = {name: name in sys.modules for name in required}
    assert all(result['dependency_preflight'].values())
    root_before_import = set(sys.modules)
    simple = importlib.import_module('pdg.utils.simple_mq')
    namespace = ModuleType.__dict__['__dict__'].__get__(simple)
    result['imported_source_matches_reviewed'] = Path(namespace['__file__']).resolve() == expected_source
    assert result['imported_source_matches_reviewed']
    result['new_modules'] = sorted(set(sys.modules) - root_before_import)
    backing = ModuleType.__dict__['__dict__'].__get__(sys.modules['pdgutils'])
    compiled = ModuleType.__dict__['__dict__'].__get__(sys.modules['_pdgutils'])
    result['exports'] = {}
    for name in ('mqCreateMessage', 'mqGetError', 'mqSetLogLevel', 'PDGNetMessageType', 'PDGNetLogLevel'):
        result['exports'][name] = {'same_public_owner': namespace[name] is backing[name],
                                   'same_compiled_owner': namespace[name] is compiled[name]}
        assert all(result['exports'][name].values())
    result['export_identity_gates_passed'] = 5
    result['export_identity_gates_total'] = 5
    result['target_method_invocations'] = 0
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
