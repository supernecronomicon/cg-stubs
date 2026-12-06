"""Read-only static metadata audit; no method calls or usage/typing credit."""
import hashlib
import inspect
import json
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Remaining-owner audit exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'rows': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    input_path = Path(__file__).with_name('remaining-owner-inputs.json')
    assert hashlib.sha256(input_path.read_bytes()).hexdigest() == '3b4a9b500a84899707674b683512bdb6e5f7f7846486f027405705a6328711eb'
    inputs = json.loads(input_path.read_text())
    identities = inputs['identities']
    assert len(identities) == len(set(identities)) == 852
    result['input_sha256'] = '3b4a9b500a84899707674b683512bdb6e5f7f7846486f027405705a6328711eb'
    for identity in identities:
        row = {'historical_identity': identity, 'status': 'not_statically_found'}
        try:
            parts = identity.split('.')
            parent = {'hou': hou, 'pdg': pdg}[parts[0]]
            for part in parts[1:-1]:
                parent = inspect.getattr_static(parent, part)
            value = inspect.getattr_static(parent, parts[-1])
            row.update(status='statically_found', descriptor_kind=type(value).__name__)
            if inspect.isclass(parent):
                owner = next((cls for cls in parent.__mro__ if parts[-1] in vars(cls)), None)
                row['defining_class'] = owner.__module__ + '.' + owner.__qualname__ if owner else None
                row['declared_on_public_class'] = parts[-1] in vars(parent)
                row['descriptor_matches_owner'] = owner is not None and value is vars(owner)[parts[-1]]
            else:
                row['parent_kind'] = type(parent).__name__
        except TimeoutError:
            raise
        except Exception as error:
            row['lookup_failure_type'] = type(error).__name__
        result['rows'].append(row)
    assert len(result['rows']) == 852
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
