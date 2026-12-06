"""Focused actual iterator stub generation; no target method invocation; no method calls or usage/typing credit."""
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
    raise TimeoutError('Iterator generation exceeded 90 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'rows': [], 'call_usage_credit': 0, 'newly_typed': 0}
before = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    import contextlib
    import site
    repo = Path('/home/houdini/worktrees/cg-stubs-houdini-integration')
    site.addsitedir(str(repo / 'houdini/.venv/lib/python3.13/site-packages'))
    sys.path.insert(0, str(repo / 'houdini'))
    sys.path.insert(0, str(repo / 'common/src'))
    import stubgen_houdini as generator
    import annotation_overlays
    sdk = Path('/opt/hfs22.0.508/houdini/python3.13libs/hou.py')
    tree = ast.parse(sdk.read_text())
    wanted = {'SwigPyIterator', '_AgentDefnMap', '_StringMapMat4'}
    selected = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name in wanted]
    assert {node.name for node in selected} == wanted
    sample = output / 'tmp/iterator_source.py'
    sample.write_text('from __future__ import annotations\n' + '\n\n'.join(ast.unparse(node) for node in selected))
    generated = output / 'tmp/generated'
    with (output / 'generation.log').open('w') as log, contextlib.redirect_stdout(log):
        generator.mypy.stubgen.main(['--parse-only', '--include-docstrings',
                                    '-o', str(generated), str(sample)])
    path = generated / 'iterator_source.pyi'
    generator.fix_swig_attributes(str(path))
    overlay_path = repo / 'houdini/annotations/hou.pyi'
    overlay_tree = ast.parse(overlay_path.read_text())
    overlay_cls = next(node for node in overlay_tree.body if isinstance(node, ast.ClassDef) and node.name == 'SwigPyIterator')
    merged = annotation_overlays.merge(path.read_text(), ast.unparse(overlay_cls), stub=True)
    assert not merged.unmatched, merged.unmatched
    path.write_text(merged.code)
    generator.mark_positional_only(str(path))
    actual_classes = {node.name for node in ast.parse(path.read_text()).body if isinstance(node, ast.ClassDef)}
    assert 'SwigPyIterator' in actual_classes and not (wanted - {'SwigPyIterator'}) & actual_classes
    def methods(text):
        cls = next(node for node in ast.parse(text).body if isinstance(node, ast.ClassDef) and node.name == 'SwigPyIterator')
        return {node.name: (ast.dump(node.args, include_attributes=False), ast.unparse(node.returns))
                for node in cls.body if isinstance(node, ast.FunctionDef)}
    actual = methods(path.read_text())
    shipped = methods((repo / 'houdini/stubs/hou-stubs/__init__.pyi').read_text())
    assert len(actual) == 18 and actual == shipped, (actual, shipped)
    result.update(generation_passed=True, method_count=18,
                  focused_source_sha256=hashlib.sha256(sample.read_bytes()).hexdigest(),
                  generated_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  generator_sha256=hashlib.sha256((repo / 'houdini/stubgen_houdini.py').read_bytes()).hexdigest(),
                  excluded_classes_preserved=sorted(wanted - {'SwigPyIterator'}),
                  methods=actual,
                  scope='Actual three-class SDK source sample through existing generator, attribute fixes, canonical class overlay and positional pass; not whole-SDK generation or runtime usage.')
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == before
    result['complete'] = result['complete'] and result['cleanup_preserved_scene']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
