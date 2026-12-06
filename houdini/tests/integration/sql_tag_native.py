"""Read selected owned PDG SQL helper tag results; no SQL execution."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
import types
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg


def expired(signum, frame):
    raise TimeoutError('PDG query exercise exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'callbacks': 0, 'observations': [], 'negative_observations': [], 'newly_typed': 0}


class ProbeValue:
    pass


def describe(value):
    if value is None or type(value) in (int, float, str, bool):
        return {'type': type(value).__name__, 'value': value}
    if type(value) is list:
        return {'type': 'list', 'value': [describe(v) for v in value]}
    if type(value) is dict:
        return {'type': 'dict', 'value': {str(k): describe(v) for k, v in value.items()}}
    return {'type': type(value).__module__ + '.' + type(value).__qualname__}


def exercise(holder, generation_type):
    import pdg.types.utils.sql as sql
    result['callbacks'] += 1
    provider = Path(sql.__file__)
    assert provider == Path('/opt/hfs22.0.508/houdini/pdg/types/utils/sql.py')
    result['provider'] = {'module': 'pdg.types.utils.sql', 'relative_path': 'pdg/types/utils/sql.py', 'sha256': hashlib.sha256(provider.read_bytes()).hexdigest()}
    item = holder.addWorkItem(name='sql_tag_probe', index=0)
    item.setIntAttrib('typing_scalar', 7)
    item.setIntAttrib('typing_many', [3, 5])
    item.setStringAttrib('typing_label', 'checked')
    cases = [('no upstream', 'typing_scalar', None, None),
             ('missing', 'typing_missing', item, None),
             ('integer', 'typing_scalar', item, 7),
             ('integer array', 'typing_many', item, [3, 5]),
             ('string', 'typing_label', item, 'checked')]
    for name, tag, upstream, expected in cases:
        actual = sql.get_by_data_tag(tag, upstream)
        assert type(actual) is type(expected) and actual == expected
        result['observations'].append({'case': name, **describe(actual)})
    fake_path = str(output / 'not-created.txt')
    assert not Path(fake_path).exists()
    item.addOutputFile(fake_path, 'file/typing/probe', own=False)
    actual = sql.get_by_data_tag('file/typing/probe', item)
    assert actual == fake_path and type(actual) is str and not Path(fake_path).exists()
    result['observations'].append({'case': 'output tag metadata only', 'type': 'str', 'path_not_created': True})


parent = hou.node('/obj')
before = tuple(parent.children())
contexts = tuple(sorted(pdg.GraphContext.names()))
module_name = 'typing_sql_tag_' + uuid.uuid4().hex
module = types.ModuleType(module_name)
module.exercise = exercise
sys.modules[module_name] = module
network = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    network = parent.createNode('topnet', module_name)
    network.node('localscheduler').parm('pdg_workingdir').set(str(output / 'sql-tag-work'))
    processor = network.createNode('pythonprocessor', 'owned')
    processor.parm('generate').set('import sys\nsys.modules[' + repr(module_name) + '].exercise(item_holder, generation_type)')
    processor.cookWorkItems(block=True, generate_only=True)
    assert result['callbacks'] > 0
    result['work_item_count'] = len(processor.getPDGNode().workItems)
    assert result['work_item_count'] > 0
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    if network is not None:
        network.destroy()
    sys.modules.pop(module_name, None)
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(parent.children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['complete'] = result['complete'] and result['cleanup_preserved_scene'] and result['cleanup_preserved_contexts']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
