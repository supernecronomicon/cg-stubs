"""Reuse raw _pdg output for existing pre-constructor passes and fixed metadata."""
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
from types import WrapperDescriptorType

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1]).resolve()
planfile = Path(__file__).with_name('pdg-constructor-prerequisites-launch-inputs-20261206.json')
result = {'complete': False, 'phase': 'preflight', 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'native_usage_delta': 0, 'installed_usage_delta': 0,
          'package_stubs_called': False, 'constructors_probed': 0,
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def timeout(signum, frame):
    raise TimeoutError('PDG constructor prerequisite deadline')


signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    assert sha(planfile) == '01c40df3c69047bfe4b388ef3b662ba14f3e99bd39131815c4744b75acd53ce2'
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
    result['phase'] = 'reuse_saved_raw'
    saved = Path(plan['saved_raw']['path'])
    assert sha(saved) == plan['saved_raw']['sha256']
    raw.mkdir()
    destination = raw / '_pdg.pyi'
    destination.write_bytes(saved.read_bytes())
    result['saved_raw_sha256'] = sha(saved)
    result['raw_inspection_repeated'] = False
    text = destination.read_text()
    assert len(text.encode()) <= 8 * 1024 * 1024
    ast.parse(text)
    result['phase'] = 'post_overlay_with_runtime_attribute_reads'
    fixed = generator.fix_compiled_stub(text, module)
    overlaid = generator.apply_compiled_overlay(fixed, '_pdg')
    text = overlaid
    stages = [
        generator.drop_callable_attributes_of_methods,
        generator.prune_unreachable_overloads,
        lambda value: generator.fix_nested_enums(value, module),
        lambda value: generator.stub_unsigned_methods(value, module),
        lambda value: generator.parameterize_compiled_generics(value, module),
        generator.accept_bound_vectors,
        generator.type_enum_format,
    ]
    for step, function in enumerate(stages):
        result['phase'] = 'postprocessor_' + str(step)
        text = function(text)
    intermediate = output / 'before-type-constructors.pyi'
    intermediate.write_text(text)
    result['pre_constructor_sha256'] = sha(intermediate)
    tree = ast.parse(text)
    helper = Path(plan['capture_helper']['path'])
    assert sha(helper) == plan['capture_helper']['sha256']
    spec = importlib.util.spec_from_file_location('existing_capture_helpers', helper)
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    candidates = []
    result['actual_pre_constructor_candidates'] = candidates
    for qualname, cls in generator.class_bodies(tree.body):
        for item in cls.body:
            if not isinstance(item, ast.FunctionDef) or item.name != '__init__':
                continue
            a = item.args
            names = (*(p.arg for p in a.posonlyargs + a.args),
                     *(p.arg for p in (a.vararg, a.kwarg) if p and p.annotation is None))
            if names in generator.UNTYPED_INIT_ARGS and not a.kwonlyargs:
                row = {'class': '.'.join(qualname), 'declaration': ast.unparse(item)}
                candidates.append(row)
                runtime = generator.runtime_class(module, qualname)
                row['is_class'] = isinstance(runtime, type)
                assert row['is_class']
                own = type.__dict__['__dict__'].__get__(runtime)
                row['runtime_module'] = own.get('__module__')
                row['binding_family'] = generator.binding_of(runtime)
                row['class_doc'] = own.get('__doc__')
                row['own_init_present'] = '__init__' in own
                mro = type.__dict__['__mro__'].__get__(runtime)
                owner = next(base for base in mro if '__init__' in type.__dict__['__dict__'].__get__(base))
                owner_dict = type.__dict__['__dict__'].__get__(owner)
                descriptor = owner_dict['__init__']
                row['init_owner_module'] = owner_dict.get('__module__')
                row['init_owner_name'] = type.__dict__['__name__'].__get__(owner)
                row['descriptor_kind'] = type(descriptor).__name__
                assert row['runtime_module'] == '_pdg'
                assert row['binding_family'] == 'pybind11'
                assert type(descriptor) is WrapperDescriptorType
                row['constructor_metadata'] = helpers.callable_record('_pdg.' + row['class'] + '.__init__', descriptor)
                assert row['class_doc'] is None or type(row['class_doc']) is str
                assert len((row['class_doc'] or '').encode()) <= 65536
                assert len(row['constructor_metadata']['doc'].encode()) <= 65536
    result['actual_pre_constructor_candidates'] = candidates
    result['candidate_limit'] = ('Actual shapes immediately before type_constructors. '
                                 'No constructor or package_stubs call made; metadata does not prove safe rejection.')
    result['pre_constructor_declarations'] = {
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
