"""Measure four documented transform blend modes; no outside-domain native calls."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
readback, preserve = helpers.readback, helpers.preserve

def exercise(hou, result, cases):
    builder = hou.hmath.slerpTransforms
    function = getattr(builder, '__func__', None)
    code = getattr(function, '__code__', None)
    binding = {'callable_type': type(builder).__name__, 'namespace_type': type(hou.hmath).__name__}
    if type(code) is types.CodeType:
        binding.update(function_name=function.__name__, function_module=function.__module__, code_filename=code.co_filename, code_first_line=code.co_firstlineno, direct_owner_correspondence=function is vars(type(hou.hmath)).get('slerpTransforms'))
    result['public_bindings'] = {'slerpTransforms': binding}
    obs = {'owner': 'hou.hmath.slerpTransforms', 'measurement_completed': False, 'calls': [], 'cleanup': {'needed': False, 'completed': True, 'reason': 'Owned Matrix4 inputs/results only; no scene mutation.'}}
    result['observations'].append(obs)
    for case in cases['cases']:
        xforms = tuple(hou.Matrix4(tuple(cases['identity'])) for _ in range(2))
        result['setup_calls']['Matrix4'] += 2
        assert all(type(value) is hou.Matrix4 for value in xforms)
        method, flip = case['slerp_method'], case['slerp_flip_mehtod']
        assert type(method) is int and type(flip) is int and method in (0,1) and flip in (0,1)
        row = {'method': obs['owner'], 'input_case': case, 'weights': cases['input_weights'], 'normalize_weigths': True, 'attempted': True, 'completed': False, 'domain_judgment': 'pending_separate_review', 'absolute_tolerance': cases['absolute_tolerance'], 'relative_tolerance': 0., 'expected_components': cases['identity']}
        obs['calls'].append(row)
        result['target_method_attempts'] += 1
        try:
            value = builder(xforms, tuple(cases['input_weights']), normalize_weigths=True, slerp_method=method, slerp_flip_mehtod=flip)
        except BaseException as error:
            cls = type(error)
            row.update(error_type=cls.__name__, error_module=cls.__module__, error_qualname=cls.__qualname__)
            if isinstance(error, (KeyboardInterrupt,SystemExit,TimeoutError,InterruptedError,MemoryError)):
                raise
            result['measured_exceptions'] += 1
        else:
            row.update(completed=True, actual_type=type(value).__name__)
            result['target_method_invocations'] += 1
            if type(value) is hou.Matrix4:
                row['finite16component_shape'] = readback(value,row,result)
                row['fixed_matrix_passed'] = row['finite16component_shape'] and all(math.isclose(actual,target,rel_tol=0.,abs_tol=cases['absolute_tolerance']) for actual,target in zip(row['components'],cases['identity']))
            else:
                row['contents_uninspected'] = True
    obs['all_documented_fixed_results_passed'] = len(obs['calls'])==4 and all(row.get('fixed_matrix_passed') is True for row in obs['calls'])
    obs['measurement_completed'] = True

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    cases = json.loads(Path(plan['cases_path']).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Matrix4': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 0, 'numeric_semantics_limit': 'Four documented selector combinations with fixed identity matrices and positive weights; not interpolation/hemisphere semantics or outside-domain rejection proof.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Transform-blend documented-form deadline')
    signal.signal(signal.SIGALRM, deadline)
    parent = before = contexts = pdg = None
    try:
        signal.alarm(90)
        import hou, pdg
        for name in ('hou', '_hou', '_pdg'):
            actual = Path(vars(sys.modules[name])['__file__']).resolve()
            expected = plan['providers'][name]
            row = {'path': str(actual), 'sha256': hashlib.sha256(actual.read_bytes()).hexdigest()}
            result.setdefault('actual_providers', {})[name] = row
            assert str(actual) == expected['path'] and row['sha256'] == expected['sha256']
        assert hou.applicationVersion() == (22, 0, 508) and sorted(os.sched_getaffinity(0)) == [2, 3] and not hou.isUIAvailable()
        result['affinity'] = [2, 3]
        result['runtime_version'] = hou.applicationVersionString()
        parent = hou.node('/obj')
        before = tuple(parent.children())
        contexts = tuple(sorted(pdg.GraphContext.names()))
        assert [(c['slerp_method'],c['slerp_flip_mehtod']) for c in cases['cases']]==[(1,1),(0,1),(0,0),(1,0)] and cases['target_calls']==4
        assert cases['input_weights']==[0.25,0.75] and cases['normalize_weigths'] is True
        assert cases['absolute_tolerance'] == 1e-12 and cases['relative_tolerance'] == 0.
        exercise(hou, result, cases)
        assert result['target_method_attempts'] == 4 and result['target_method_invocations'] + result['measured_exceptions'] == 4
        result['complete'] = True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        preserve(result, parent, before, contexts, pdg)
        (out / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
    if not result['complete']:
        sys.exit(1)
if __name__ == '__main__':
    main()
