"""Read-only iterator source and compiled documentation audit; no method calls or usage/typing credit."""
import ast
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
import _hou


def expired(signum, frame):
    raise TimeoutError('Iterator documentation audit exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'rows': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    sdk = Path('/opt/hfs22.0.508/houdini/python3.13libs/hou.py')
    result['sdk_source_sha256'] = hashlib.sha256(sdk.read_bytes()).hexdigest()
    tree = ast.parse(sdk.read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'SwigPyIterator')
    methods = [node for node in cls.body if isinstance(node, ast.FunctionDef)]
    assert len(methods) == 18
    for method in methods:
        row = {'identity': 'hou.SwigPyIterator.' + method.name,
               'source_signature': ast.unparse(method.args),
               'source_return': ast.unparse(method.returns) if method.returns else None,
               'source_body': ast.unparse(method), 'compiled_docs': {}}
        targets = sorted({node.func.attr for node in ast.walk(method)
                          if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                          and isinstance(node.func.value, ast.Name) and node.func.value.id == '_hou'})
        for name in targets:
            function = inspect.getattr_static(_hou, name)
            row['compiled_docs'][name] = function.__doc__
        result['rows'].append(row)
    assert len(result['rows']) == 18
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
