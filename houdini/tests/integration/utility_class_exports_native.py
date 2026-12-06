"""Finite already-loaded utility class export identity, with zero function annotation or API call credit."""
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
          'scope': 'Nine stored class export identities in already loaded modules; no utility/USD imports, instances, methods, stage/node/file creation; zero constructor/API usage credit; not full denominator.',
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'ac7d5dc92651c4d55a099c4979db144a70bb9955a324950f9fc6e47c5789bd16'
    signal.alarm(90)
    from types import ModuleType
    routes = {'pdg.types.utils.attribute': {'TypeRegistry': 'pdg.TypeRegistry'}, 'pdg.types.utils.genericfile': {'attribFlag': 'pdg.attribFlag'}, 'pdg.types.utils.usdfile': {'AttributeInfo': 'pdg.AttributeInfo', 'CookError': 'pdg.CookError', 'File': 'pdg.File', 'TypeRegistry': 'pdg.TypeRegistry', 'attribOrigin': 'pdg.attribOrigin', 'nodeType': 'pdg.nodeType', 'result': 'pdg.result'}}
    expected_paths = {'pdg.types.utils.attribute': '/opt/hfs22.0.508/houdini/pdg/types/utils/attribute.py', 'pdg.types.utils.genericfile': '/opt/hfs22.0.508/houdini/pdg/types/utils/genericfile.py', 'pdg.types.utils.usdfile': '/opt/hfs22.0.508/houdini/pdg/types/utils/usdfile.py'}
    expected_hashes = {'pdg.types.utils.attribute': '4c1d79f04618cbdbcd68ee33468b5d7be44791d56ffb0e92f9e5bc15a95648bf', 'pdg.types.utils.genericfile': '21b2749c22f08571f4d6bb198f02dc8ca92fcd3565d39cd5ae826b21577f471e', 'pdg.types.utils.usdfile': '3be74b6a98b6e8e05d950b4ed58ec4b8be183a9141806d20fa7c57f12a86180e'}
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
    result['export_identity_gates_passed'] = 9
    result['export_identity_gates_total'] = 9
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
