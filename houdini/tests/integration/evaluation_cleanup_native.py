"""Observe only the owned-key removal boundary; reuse prior literal evidence."""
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
    raise TimeoutError('PDG cleanup exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'scope': 'Owned-key removal only; literal/value cases are reused from their prior receipt'}
scene_before = tuple(hou.node('/obj').children())
contexts_before = tuple(sorted(pdg.GraphContext.names()))
try:
    initial = pdg.EvaluationContext.localDict()
    result['initial_type'] = type(initial).__name__
    assert initial is None
    owned = object()
    pdg.EvaluationContext.setDict({'typing_cleanup': owned})
    assert pdg.EvaluationContext.localDict()['typing_cleanup'] is owned
    mapping = pdg.EvaluationContext.localDict()
    mapping.pop('typing_cleanup')
    final = pdg.EvaluationContext.localDict()
    result['final_type'] = type(final).__name__
    result['owned_entries_absent'] = type(final) is dict and 'typing_cleanup' not in final
    assert result['owned_entries_absent']
    result['initial_none_restored'] = final is None
    result['complete'] = True
finally:
    try:
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene_before
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts_before
        result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
