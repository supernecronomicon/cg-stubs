"""Observe only no-active-work-item expression attribute fallbacks."""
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
    raise TimeoutError('Expression attribute exercise exceeded 90 seconds')


class ProbeValue:
    pass


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'scope': 'Fallbacks with no active work item only; active attribute reads remain unvalidated',
          'observations': []}
scene = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))
try:
    assert hou.applicationVersion() == (22, 0, 508)
    result['active_work_item_is_none'] = pdg.workItem() is None
    assert result['active_work_item_is_none']
    for name, arguments, expected in [('omitted', {}, []), ('explicit_none', {'default_value': None}, []),
                                       ('indexed', {'index': 0}, 0), ('integer', {'default_value': 7}, 7),
                                       ('dictionary', {'default_value': {'nested': {'count': 7}}}, None),
                                       ('custom', {'default_value': ProbeValue()}, None)]:
        actual = pdg.attrib('typing_absent', **arguments)
        record = {'case': name, 'type': type(actual).__name__}
        if arguments.get('default_value') is not None:
            assert actual is arguments['default_value']
            record['same_object'] = True
        else:
            assert type(actual) is type(expected) and actual == expected
        if actual is None or type(actual) in (int, dict, list):
            record['value'] = actual
        result['observations'].append(record)
    result['complete'] = True
finally:
    try:
        result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
        result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    finally:
        signal.alarm(0)
        (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
