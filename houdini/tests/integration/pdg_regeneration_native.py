"""Capture raw _pdg inspection and lexical overlay candidates; never package output."""
import ast
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1]).resolve()
planfile = Path(__file__).with_name('pdg-regeneration-launch-inputs-20261206.json')
result = {'complete': False, 'phase': 'preflight', 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'native_usage_delta': 0, 'installed_usage_delta': 0,
          'package_stubs_called': False, 'constructors_probed': 0,
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def timeout(signum, frame):
    raise TimeoutError('Isolated PDG inspection deadline')


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    assert sha(planfile) == 'a64322955a30a192290ea5e5980a2cb47cf55b49f4637d9b3fa0b0485117166a'
    plan = json.loads(planfile.read_text())
    result['plan_sha256'] = sha(planfile)
    project = Path(plan['project_houdini']).resolve()
    assert project.is_dir() and output.is_dir() and output != project
    for name, expected in plan['project_inputs'].items():
        assert sha(project / name) == expected, name
    before = {name: sha(project / name) for name in plan['project_inputs']}
    for path, expected in plan['tool_inputs'].items():
        assert sha(Path(path)) == expected, path
    import hou
    assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
    assert sorted(os.sched_getaffinity(0)) == [2, 3]
    for path, expected in plan['SDK_inputs'].items():
        assert sha(Path(path)) == expected, path
    modules_before = set(sys.modules)
    # Explicit scoped tool roots; no activation, PATH changes or inherited tool environment.
    sys.path[:0] = [str(project), plan['tool_site_packages']]
    import stubgen_houdini_libs as generator
    result['tool_providers'] = {}
    for module_name, expected in plan['tool_providers'].items():
        module = importlib.import_module(module_name)
        actual = str(Path(module.__file__).resolve())
        result['tool_providers'][module_name] = actual
        assert actual == expected, module_name
    module = importlib.import_module('_pdg')
    assert str(Path(module.__file__).resolve()) == plan['pdg_extension']
    raw = output / 'raw'
    assert not raw.exists()
    result['phase'] = 'raw_inspection'
    args = ['--inspect-mode', '--include-docstrings', '-o', str(raw), '-m', '_pdg']
    result['stubgen_arguments'] = args
    generator.run_stubgen(args)
    paths = sorted(raw.rglob('*.pyi'))
    result['raw_outputs'] = {str(p.relative_to(output)): sha(p) for p in paths}
    assert [str(p.relative_to(raw)) for p in paths] == ['_pdg.pyi']
    text = paths[0].read_text()
    assert len(text.encode()) <= 8 * 1024 * 1024
    ast.parse(text)
    result['phase'] = 'post_overlay_with_runtime_attribute_reads'
    fixed = generator.fix_compiled_stub(text, module)
    overlaid = generator.apply_compiled_overlay(fixed, '_pdg')
    intermediate = output / 'post-overlay.pyi'
    intermediate.write_text(overlaid)
    result['post_overlay_sha256'] = sha(intermediate)
    tree = ast.parse(overlaid)
    candidates = []
    for qualname, cls in generator.class_bodies(tree.body):
        for item in cls.body:
            if not isinstance(item, ast.FunctionDef) or item.name != '__init__':
                continue
            a = item.args
            names = (*(p.arg for p in a.posonlyargs + a.args),
                     *(p.arg for p in (a.vararg, a.kwarg) if p and p.annotation is None))
            if names in generator.UNTYPED_INIT_ARGS and not a.kwonlyargs:
                candidates.append({'class': '.'.join(qualname),
                                   'declaration': ast.unparse(item)})
    result['tentative_constructor_candidates'] = candidates
    result['candidate_limit'] = ('Lexical post-overlay shapes only. Later packaging passes '
                                 'may alter them; no constructor or package_stubs call made.')
    result['post_overlay_declarations'] = {
        'top_level_classes': sum(isinstance(x, ast.ClassDef) for x in tree.body),
        'all_function_declarations': sum(isinstance(x, ast.FunctionDef) for x in ast.walk(tree)),
    }
    assert {name: sha(project / name) for name in before} == before
    result['project_inputs_unchanged'] = True
    result['phase'] = 'captured'
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    if 'modules_before' in locals():
        result['imported_module_names'] = sorted(set(sys.modules) - modules_before)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    sys.exit(1)
