"""Bounded loaded-surface discovery, with zero annotation or API call credit."""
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
          'scope': 'Stored public bindings in loaded owned module/class dictionaries only; class aliases not re-expanded, foreign providers and singleton instances excluded.',
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'c95af3fbd899f9669c6151f0399e4cec6d9b45372c7f21490fa46190da006cdb'
    signal.alarm(90)
    collect({'hou': hou, 'pdg': pdg}, helpers, result)
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
