"""Read owned PDG expression keywords; reuse established local mapping cleanup."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('Expression keyword exercise exceeded 90 seconds')


class ProbeValue:
    pass


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': []}
scene = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))
original = None
captured = False
owned = {}
try:
    assert hou.applicationVersion() == (22, 0, 508)
    initial = pdg.kwargs()
    assert initial is None or type(initial) is dict
    original = dict(initial) if type(initial) is dict else None
    captured = True
    result['initial_type'] = type(initial).__name__
    assert pdg.kwargs(None) is initial and pdg.kwargs('') is initial
    try:
        pdg.kwargs('typing_absent')
    except Exception as error:
        result['initial_named_exception'] = type(error).__name__
    else:
        raise AssertionError('Missing keyword unexpectedly returned a value')
    planned = {'typing_kw_integer': 7, 'typing_kw_dictionary': {'nested': {'count': 7}},
             'typing_kw_none': None, 'typing_kw_custom': ProbeValue()}
    assert original is None or not set(original) & set(planned)
    owned = planned
    pdg.EvaluationContext.setDict(owned)
    whole = pdg.kwargs()
    assert type(whole) is dict and pdg.kwargs('') is whole
    for key, expected in owned.items():
        actual = pdg.kwargs(key)
        assert actual is expected and whole[key] is expected
        record = {'case': key, 'type': type(actual).__name__, 'same_object': True}
        if actual is None or type(actual) in (int, dict):
            record['value'] = actual
        result['observations'].append(record)
    result['complete'] = True
finally:
    try:
        if captured and owned:
            mapping = pdg.EvaluationContext.localDict()
            assert type(mapping) is dict
            for key in owned:
                mapping.pop(key, None)
            fresh = pdg.kwargs()
            result['cleanup_owned_entries'] = type(fresh) is dict and all(key not in fresh for key in owned)
            result['cleanup_original_entries'] = original is None or type(fresh) is dict and all(key in fresh and fresh[key] is value for key, value in original.items())
            result['initial_none_restored_in_place'] = False
            result['cleanup_boundary'] = 'owned-key removal and normal isolated child exit'
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        result['complete'] = result['complete'] and result.get('cleanup_owned_entries', False) and result.get('cleanup_original_entries', False) and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    except BaseException as error:
        result['cleanup_error'] = type(error).__name__
        result['complete'] = False
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
