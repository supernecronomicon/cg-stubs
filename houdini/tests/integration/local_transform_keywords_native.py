"""Measure local-transform keyword/default forms without assuming header acceptance."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
readback, preserve = helpers.readback, helpers.preserve

def matrix_components(translation):
    return [1.,0.,0.,0.,0.,1.,0.,0.,0.,0.,1.,0.,*translation,1.]

def exercise(hou, result, cases):
    result['public_bindings'] = {}
    result['positional_control_by_owner'] = {}
    for family in cases['families']:
        method = family['method']
        assert method in ('combineLocalTransform', 'extractLocalTransform')
        builder = getattr(hou.hmath, method)
        binding = {'callable_type': type(builder).__name__, 'namespace_type': type(hou.hmath).__name__}
        function = getattr(builder, '__func__', None)
        code = getattr(function, '__code__', None)
        if type(code) is types.CodeType:
            binding.update(function_name=function.__name__, function_module=function.__module__, code_filename=code.co_filename, code_first_line=code.co_firstlineno, code_name=code.co_name, positional_argument_count=code.co_argcount, accepts_varargs=bool(code.co_flags & 4), accepts_varkwargs=bool(code.co_flags & 8), direct_owner_correspondence=function is vars(type(hou.hmath)).get(method))
        result['public_bindings'][method] = binding
        obs = {'owner': 'hou.hmath.' + method, 'measurement_completed': False, 'calls': [], 'cleanup': {'needed': False, 'completed': True, 'reason': 'Owned Matrix4 inputs/results only; no scene mutation.'}}
        result['observations'].append(obs)
        expected = matrix_components(family['expected_translation_if_returned'])
        for case in family['cases']:
            # Fresh direct literal fixtures per form prevent one invocation altering the next.
            fixtures = {}
            for name, translation in family['fixtures'].items():
                value = hou.Matrix4(tuple(matrix_components(translation)))
                result['setup_calls']['Matrix4'] += 1
                assert type(value) is hou.Matrix4
                fixtures[name] = value
            args = tuple(fixtures[name] if name is not None else None for name in case['args'])
            kwargs = {key: fixtures[name] for key, name in case['kwargs'].items()}
            row = {'method': obs['owner'], 'input_case': case['name'], 'args': case['args'], 'kwargs': case['kwargs'], 'fixture_translations': family['fixtures'], 'expected_components_if_returned': expected, 'positional_success_control': case['positional_success_control'], 'attempted': True, 'completed': False, 'domain_judgment': 'pending_separate_review', 'absolute_tolerance': cases['absolute_tolerance'], 'relative_tolerance': 0.}
            obs['calls'].append(row)
            result['target_method_attempts'] += 1
            try:
                value = builder(*args, **kwargs)
            except BaseException as error:
                cls = type(error)
                row.update(error_type=cls.__name__, error_module=cls.__module__, error_qualname=cls.__qualname__, accepted_form_judgment='pending_separate_review')
                if isinstance(error, (KeyboardInterrupt, SystemExit, TimeoutError, InterruptedError, MemoryError)):
                    raise
                result['measured_exceptions'] += 1
            else:
                row.update(completed=True, actual_type=type(value).__name__, accepted_form_judgment='pending_separate_review')
                result['target_method_invocations'] += 1
                if type(value) is hou.Matrix4:
                    row['finite16component_shape'] = readback(value, row, result)
                    row['fixed_matrix_passed'] = row['finite16component_shape'] and all(math.isclose(actual, target, rel_tol=0., abs_tol=cases['absolute_tolerance']) for actual, target in zip(row['components'], expected))
                else:
                    row['contents_uninspected'] = True
        controls = [row for row in obs['calls'] if row['positional_success_control']]
        obs['positional_control_passed'] = len(controls) == 1 and controls[0].get('fixed_matrix_passed') is True
        result['positional_control_by_owner'][obs['owner']] = obs['positional_control_passed']
        obs['all_successful_matrices_match'] = all(row.get('fixed_matrix_passed') is True for row in obs['calls'] if row['completed'])
        obs['measurement_completed'] = True

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    cases = json.loads(Path(plan['cases_path']).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Matrix4': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 0, 'numeric_semantics_limit': 'Thirteen fixed local-transform forms; only positional controls presuppose success. Keyword/default acceptance pending separate review; no nondefault inheritance or effective_local mutation proof.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Local-transform form deadline')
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
        assert [f['method'] for f in cases['families']] == ['combineLocalTransform', 'extractLocalTransform']
        assert cases['target_calls'] == 13 and sum(len(f['cases']) for f in cases['families']) == 13
        assert cases['absolute_tolerance'] == 1e-12 and cases['relative_tolerance'] == 0.
        exercise(hou, result, cases)
        assert result['target_method_attempts'] == 13 and result['target_method_invocations'] + result['measured_exceptions'] == 13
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
