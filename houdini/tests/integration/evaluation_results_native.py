"""Observe literal PDG evaluation and owned local values without external execution."""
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
    raise TimeoutError('PDG evaluation exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'literal_observations': [], 'local_observations': [], 'newly_typed': 0,
          'flag_semantics': 'Not inferred from finite observations'}


class ProbeValue:
    pass


def describe(value):
    return {'type': type(value).__name__, **({'value': value} if type(value) in (int, dict) or value is None else {})}


original = None
original_captured = False
scene_before = tuple(hou.node('/obj').children())
contexts_before = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22, 0, 508)
    context = pdg.EvaluationContext.get()
    result['context_type'] = type(context).__name__
    original_value = context.localDict()
    result['initial_local_value'] = describe(original_value)
    assert original_value is None or type(original_value) is dict
    original = dict(original_value) if type(original_value) is dict else None
    original_captured = True
    owned = {'typing_integer': 7, 'typing_dictionary': {'nested': {'count': 7}},
             'typing_none': None, 'typing_custom': ProbeValue()}
    context.setDict(owned)
    returned = context.localDict()
    assert type(returned) is dict
    for key, value in owned.items():
        actual = returned[key]
        assert actual is value
        result['local_observations'].append({'case': key, **describe(actual), 'same_object': actual is value})
    integer_success = False
    for flag in (False, True):
        for code in ('7', "{'nested': {'count': 7}}", 'None'):
            try:
                value = context.evaluateCode(code, flag)
            except Exception as error:
                result['literal_observations'].append({'code': code, 'flag': flag, 'exception': type(error).__name__})
            else:
                result['literal_observations'].append({'code': code, 'flag': flag, **describe(value)})
                integer_success = integer_success or type(value) is int and value == 7
    assert integer_success
    result['complete'] = True
finally:
    try:
        if original_captured:
            final = pdg.EvaluationContext.localDict()
            assert type(final) is dict
            for key in owned:
                final.pop(key, None)
            if original is not None:
                final.update(original)
            fresh = pdg.EvaluationContext.localDict()
            expected = original or {}
            result['cleanup_owned_entries'] = type(fresh) is dict and all(key not in fresh or key in expected for key in owned) and all(k in fresh and fresh[k] is v for k, v in expected.items())
            result['initial_none_restored_in_place'] = False
            result['cleanup_boundary'] = 'owned-key removal and isolated child disposal; launcher must verify normal exit'
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene_before
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts_before
        result['complete'] = result['complete'] and result.get('cleanup_owned_entries', result.get('cleanup_original_dictionary', False)) and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    except BaseException as error:
        result['cleanup_error'] = type(error).__name__
        result['complete'] = False
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
