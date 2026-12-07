"""Measure four geometric predicates against fixed sign and exact-zero cases."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
preserve = helpers.preserve

def exercise(hou, result, cases):
    result['public_bindings'] = {}
    result['finite_results_by_owner'] = {}
    methods = ('orient2d', 'orient3d', 'inCircle', 'inSphere')
    for family in cases['families']:
        method = family['method']
        assert method in methods
        builder = getattr(hou.hmath, method)
        binding = {'callable_type': type(builder).__name__, 'namespace_type': type(hou.hmath).__name__}
        function = getattr(builder, '__func__', None)
        code = getattr(function, '__code__', None)
        if type(code) is types.CodeType:
            binding.update(function_name=function.__name__, function_module=function.__module__, code_filename=code.co_filename, code_first_line=code.co_firstlineno, code_name=code.co_name, positional_argument_count=code.co_argcount, accepts_varargs=bool(code.co_flags & 4), accepts_varkwargs=bool(code.co_flags & 8), direct_owner_correspondence=function is vars(type(hou.hmath)).get(method))
        result['public_bindings'][method] = binding
        obs = {'owner': 'hou.hmath.' + method, 'measurement_completed': False, 'calls': [], 'cleanup': {'needed': False, 'completed': True, 'reason': 'Owned finite coordinate tuples and scalar values only; no scene mutation.'}}
        result['observations'].append(obs)
        for case in family['cases']:
            row = {'method': obs['owner'], 'input_case': case['name'], 'args': case['points'], 'expected_sign': case['expected_sign'], 'rational_determinant_rationale': case['rational_determinant_rationale'], 'attempted': True, 'completed': False, 'domain_judgment': 'pending_separate_review'}
            obs['calls'].append(row)
            result['target_method_attempts'] += 1
            try:
                value = builder(*(tuple(point) for point in case['points']))
            except BaseException as error:
                cls = type(error)
                row.update(error_type=cls.__name__, error_module=cls.__module__, error_qualname=cls.__qualname__)
                if isinstance(error, (KeyboardInterrupt, SystemExit, TimeoutError, InterruptedError, MemoryError)):
                    raise
                result['measured_exceptions'] += 1
            else:
                row.update(completed=True, actual_type=type(value).__name__)
                result['target_method_invocations'] += 1
                if type(value) is float:
                    row['finite_float'] = math.isfinite(value)
                    if row['finite_float']:
                        row['value'] = value
                        row['fixed_result_passed'] = value == 0.0 if case['expected_sign'] == 0 else (value > 0) - (value < 0) == case['expected_sign']
                else:
                    row['contents_uninspected'] = True
        obs['finite_results_passed'] = len(obs['calls']) == len(family['cases']) and all(row.get('fixed_result_passed') is True for row in obs['calls'])
        result['finite_results_by_owner'][obs['owner']] = obs['finite_results_passed']
        obs['measurement_completed'] = True

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    cases = json.loads(Path(plan['cases_path']).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Vector3': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 0, 'numeric_semantics_limit': 'Twelve fixed finite predicate cases across four existing owners. Sign or exact-zero checks only, no magnitude or near-degenerate robustness proof.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Geometric predicate deadline')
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
        assert [f['method'] for f in cases['families']] == ['orient2d', 'orient3d', 'inCircle', 'inSphere']
        assert cases['target_calls'] == 12 and sum(len(f['cases']) for f in cases['families']) == 12
        for family, size, dimension in zip(cases['families'], [3, 4, 4, 5], [2, 3, 2, 3]):
            assert len(family['cases']) == 3
            for case in family['cases']:
                assert len(case['points']) == size and case['expected_sign'] in (-1, 0, 1)
                assert all(len(point) == dimension and all(type(x) is float and math.isfinite(x) for x in point) for point in case['points'])
        exercise(hou, result, cases)
        assert result['target_method_attempts'] == 12 and result['target_method_invocations'] + result['measured_exceptions'] == 12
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
