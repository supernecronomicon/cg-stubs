"""Measure six new rotation-builder forms; reuse prior unchanged nine cases."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
readback, preserve = helpers.readback, helpers.preserve

def exercise(hou, result, cases):
    obs = {'measurement_completed': False, 'calls': [], 'cleanup': {'needed': False, 'completed': True, 'reason': 'Owned numeric values only; no scene mutation.'}}
    result['observations'].append(obs)
    builder = hou.hmath.buildRotate
    result['public_binding'] = {'callable_type': type(builder).__name__, 'namespace_type': type(hou.hmath).__name__}
    function = getattr(builder, '__func__', None)
    code = getattr(function, '__code__', None)
    if type(code) is types.CodeType:
        result['public_binding'].update(function_name=function.__name__, function_module=function.__module__, code_filename=code.co_filename, code_first_line=code.co_firstlineno, code_name=code.co_name, positional_argument_count=code.co_argcount, accepts_varargs=bool(code.co_flags & 4), accepts_varkwargs=bool(code.co_flags & 8), direct_owner_correspondence=function is vars(type(hou.hmath)).get('buildRotate'))
    for case in cases['cases']:
        name = case['name']
        args, kwargs = (), {}
        if name == 'tuple_order':
            args = ((0., 0., 0.), 'xyz')
        elif name == 'vector_order':
            vector = hou.Vector3((0., 0., 0.))
            result['setup_calls']['Vector3'] += 1
            assert type(vector) is hou.Vector3
            args = (vector, 'xyz')
        elif name == 'keyword_order':
            args, kwargs = (0., 0., 0.), {'order': 'xyz'}
        elif name == 'keyword_angles':
            kwargs = {'rx': 0., 'ry': 0., 'rz': 0.}
        elif name == 'scalar_one':
            args = (0.,)
        elif name == 'scalar_two':
            args = (0., 0.)
        else:
            raise AssertionError('Unreviewed input case')
        row = {'method': 'hou.hmath.buildRotate', 'input_case': name, 'documented_alternate_candidate': case['documented_alternate_candidate'], 'attempted': True, 'completed': False, 'domain_judgment': 'pending_separate_review'}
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
                row['exact_identity'] = row['finite16component_shape'] and row['components'] == cases['identity']
            elif type(value) in (bool, int, float, type(None)):
                row['value'] = value if type(value) is not float or math.isfinite(value) else {'nonfinite': True}
            elif type(value) is str:
                row.update(value=value[:32], value_length=len(value))
            else:
                row['contents_uninspected'] = True
    candidates = [row for row in obs['calls'] if row['documented_alternate_candidate']]
    result['documented_alternate_form_results_passed'] = len(candidates) == 2 and all(row.get('exact_identity') is True for row in candidates)
    obs['measurement_completed'] = True

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    cases = json.loads(Path(plan['cases_path']).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Vector3': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 9, 'numeric_semantics_limit': 'Zero-angle results only, no order composition proof.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Rotation-builder call-shape deadline')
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
        assert [c['name'] for c in cases['cases']] == ['tuple_order', 'vector_order', 'keyword_order', 'keyword_angles', 'scalar_one', 'scalar_two']
        exercise(hou, result, cases)
        assert result['target_method_attempts'] == 6 and result['target_method_invocations'] + result['measured_exceptions'] == 6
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
