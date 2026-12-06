"""Finite already-loaded scheduler class export identity, with zero function annotation or API call credit."""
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
          'scope': 'Seventeen stored class export identities in already loaded modules; no scheduler imports, instances, methods or farm activity; zero constructor/API usage credit; not full denominator.',
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'ac7d5dc92651c4d55a099c4979db144a70bb9955a324950f9fc6e47c5789bd16'
    signal.alarm(90)
    from types import ModuleType
    routes = {'pdg.types.houdini.hqueue': {'CookError': 'pdg.CookError', 'ServiceError': 'pdg.ServiceError', 'attribFlag': 'pdg.attribFlag', 'scheduleResult': 'pdg.scheduleResult', 'serviceState': 'pdg.serviceState', 'tickResult': 'pdg.tickResult'}, 'pdg.types.schedulers.local': {'Scheduler': 'pdg.Scheduler', 'ServiceError': 'pdg.ServiceError', 'scheduleResult': 'pdg.scheduleResult', 'tickResult': 'pdg.tickResult'}, 'pdg.types.schedulers.tbdeadline': {'CookError': 'pdg.CookError', 'PDGNetMessageType': 'pdgutils.PDGNetMessageType', 'ServiceError': 'pdg.ServiceError', 'attribFlag': 'pdg.attribFlag', 'scheduleResult': 'pdg.scheduleResult', 'serviceState': 'pdg.serviceState', 'tickResult': 'pdg.tickResult'}}
    expected_paths = {'pdg.types.houdini.hqueue': '/opt/hfs22.0.508/houdini/pdg/types/houdini/hqueue.py', 'pdg.types.schedulers.local': '/opt/hfs22.0.508/houdini/pdg/types/schedulers/local.py', 'pdg.types.schedulers.tbdeadline': '/opt/hfs22.0.508/houdini/pdg/types/schedulers/tbdeadline.py'}
    expected_hashes = {'pdg.types.houdini.hqueue': '0dfdf28ef1316c1bfd756832c5ea1aa29d6d443f0b026e9bd77799bda4be01b6', 'pdg.types.schedulers.local': '5e421f3df08522a5aeae1c8e817dbdc3d1bedaac85311fd7437f1c4e3bc2d2d6', 'pdg.types.schedulers.tbdeadline': '4a5c123a006dcc281f4dc556e0d31006dcf0c3db8f5ab1c4574d5e5572c86968'}
    required = ('pdg', '_pdg', 'pdgutils', '_pdgutils', *routes)
    result['dependency_preflight'] = {name: name in sys.modules for name in required}
    assert all(result['dependency_preflight'].values())
    module_set = set(sys.modules)
    result['module_source_matches'] = {}
    result['exports'] = {}
    for module, names in routes.items():
        namespace = ModuleType.__dict__['__dict__'].__get__(sys.modules[module])
        expected = Path(expected_paths[module])
        result['module_source_matches'][module] = Path(namespace['__file__']).resolve() == expected.resolve()
        assert result['module_source_matches'][module]
        assert hashlib.sha256(expected.read_bytes()).hexdigest() == expected_hashes[module]
        for name, origin in names.items():
            owner_module, owner_name = origin.rsplit('.', 1)
            public_owner = ModuleType.__dict__['__dict__'].__get__(sys.modules[owner_module])
            compiled_owner = ModuleType.__dict__['__dict__'].__get__(sys.modules['_' + owner_module])
            result['exports'][module + '.' + name] = {'same_public_owner': namespace[name] is public_owner[owner_name],
                'same_compiled_owner': namespace[name] is compiled_owner[owner_name]}
            assert all(result['exports'][module + '.' + name].values())
    result['new_modules'] = sorted(set(sys.modules) - module_set)
    assert not result['new_modules']
    result['export_identity_gates_passed'] = 17
    result['export_identity_gates_total'] = 17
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
