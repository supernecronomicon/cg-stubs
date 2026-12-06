"""Bounded exact CPython code metadata discovery, with zero annotation or API call credit."""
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
          'call_usage_credit': 0, 'singleton_namespaces_expanded': True,
          'full_public_denominator_known': False,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'function_code_is_owner_proof': False,
          'scope': 'Stored public bindings plus explicit 22 documented singleton namespaces; fixed type dictionaries only, no descriptor binding/API invocation; not full denominator.',
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
before = tuple(hou.node('/obj').children())
modules_before = set(sys.modules)
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
    signal.alarm(90)
    collect({'hou': hou, 'pdg': pdg}, helpers, result, namespace_instances=('hou.anim', 'hou.anonstats', 'hou.clone', 'hou.crowds', 'hou.dop', 'hou.galleries', 'hou.hda', 'hou.hipFile', 'hou.hmath', 'hou.ik', 'hou.logging', 'hou.lop', 'hou.opencl', 'hou.perfMon', 'hou.playbar', 'hou.properties', 'hou.pypanel', 'hou.shelves', 'hou.styles', 'hou.takes', 'hou.text', 'hou.undos'))
    assert result['selected_namespace_instances'] == ['hou.anim', 'hou.anonstats', 'hou.clone', 'hou.crowds', 'hou.dop', 'hou.galleries', 'hou.hda', 'hou.hipFile', 'hou.hmath', 'hou.ik', 'hou.logging', 'hou.lop', 'hou.opencl', 'hou.perfMon', 'hou.playbar', 'hou.properties', 'hou.pypanel', 'hou.shelves', 'hou.styles', 'hou.takes', 'hou.text', 'hou.undos']
    result['new_modules_from_traversal'] = sorted(set(sys.modules) - modules_before)
    assert not result['new_modules_from_traversal']
    assert all('owner_provider' in r for r in result['rows'] if r['kind'] in ('callable', 'property'))
    assert all('function_name' in r and 'function_qualname' in r for r in result['rows'] if r['kind'] == 'function')
    assert all(r.get('function_code', {}).get('status') in ('python_code', 'builtin_unsupported') for r in result['rows'] if r['kind'] == 'function')
    result['function_code_fields_verified'] = True
    result['metadata_fields_verified'] = True
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
