"""Measure scale/shear forms with separate finite per-owner result gates."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
readback, preserve = helpers.readback, helpers.preserve

def exercise(hou, result, cases):
    result['public_bindings'] = {}
    result['documented_form_results_by_owner'] = {}
    for family in cases['families']:
        method = family['method']
        assert method in ('buildScale', 'buildShear')
        builder = getattr(hou.hmath, method)
        binding = {'callable_type': type(builder).__name__, 'namespace_type': type(hou.hmath).__name__}
        function = getattr(builder, '__func__', None)
        code = getattr(function, '__code__', None)
        if type(code) is types.CodeType:
            binding.update(function_name=function.__name__, function_module=function.__module__, code_filename=code.co_filename, code_first_line=code.co_firstlineno, code_name=code.co_name, positional_argument_count=code.co_argcount, accepts_varargs=bool(code.co_flags & 4), accepts_varkwargs=bool(code.co_flags & 8), direct_owner_correspondence=function is vars(type(hou.hmath)).get(method))
        result['public_bindings'][method] = binding
        obs = {'owner': 'hou.hmath.' + method, 'measurement_completed': False, 'calls': [], 'cleanup': {'needed': False, 'completed': True, 'reason': 'Owned numeric values only; no scene mutation.'}}
        result['observations'].append(obs)
        components = tuple(family['components'])
        for name in cases['case_names']:
            args, kwargs = (), {}
            if name == 'scalar_three':
                args = components
            elif name == 'tuple':
                args = (components,)
            elif name == 'vector':
                vector = hou.Vector3(components)
                result['setup_calls']['Vector3'] += 1
                assert type(vector) is hou.Vector3
                args = (vector,)
            elif name == 'keyword_coordinates':
                kwargs = dict(zip(family['parameter_names'], components))
            elif name == 'scalar_one':
                args = components[:1]
            elif name == 'scalar_two':
                args = components[:2]
            else:
                raise AssertionError('Unreviewed input case')
            row = {'method': obs['owner'], 'input_case': name, 'documented_form_candidate': name in ('scalar_three', 'tuple', 'vector'), 'attempted': True, 'completed': False, 'domain_judgment': 'pending_separate_review'}
            obs['calls'].append(row)
            result['target_method_attempts'] += 1
            try:
                value = builder(*args, **kwargs)
            except BaseException as error:
                cls = type(error)
                row.update(error_type=cls.__name__, error_module=cls.__module__, error_qualname=cls.__qualname__, exact_builtin_ValueError=cls is ValueError, exact_builtin_TypeError=cls is TypeError, exact_hou_OperationFailed=cls is hou.OperationFailed)
                if isinstance(error, (KeyboardInterrupt, SystemExit, TimeoutError, InterruptedError, MemoryError)):
                    raise
                result['measured_exceptions'] += 1
            else:
                row.update(completed=True, actual_type=type(value).__name__)
                result['target_method_invocations'] += 1
                if type(value) is hou.Matrix4:
                    row['finite16component_shape'] = readback(value, row, result)
                    if method == 'buildScale':
                        row['exact_scale_diagonal'] = row['finite16component_shape'] and row['components'] == family['scale_diagonal']
                elif type(value) in (bool, int, float, type(None)):
                    row['value'] = value if type(value) is not float or math.isfinite(value) else {'nonfinite': True}
                elif type(value) is str:
                    row.update(value=value[:32], value_length=len(value))
                else:
                    row['contents_uninspected'] = True
        documented = [row for row in obs['calls'] if row['documented_form_candidate']]
        finite = len(documented) == 3 and all(row.get('finite16component_shape') is True for row in documented)
        if method == 'buildScale':
            obs['documented_form_results_passed'] = finite and all(row.get('exact_scale_diagonal') is True for row in documented)
        else:
            obs['cross_form_components_equal'] = finite and all(row['components'] == documented[0]['components'] for row in documented)
            obs['documented_form_results_passed'] = obs['cross_form_components_equal']
        result['documented_form_results_by_owner'][obs['owner']] = obs['documented_form_results_passed']
        obs['measurement_completed'] = True

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    cases = json.loads(Path(plan['cases_path']).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Vector3': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 0, 'numeric_semantics_limit': 'Scale diagonal and shear cross-form equivalence only; not arbitrary conversion or composition proof.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Scale/shear call-shape deadline')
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
        assert cases['case_names'] == ['scalar_three', 'tuple', 'vector', 'keyword_coordinates', 'scalar_one', 'scalar_two']
        assert [f['method'] for f in cases['families']] == ['buildScale', 'buildShear']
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
