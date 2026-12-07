"""Observe exactly two stored MQ scheduler relay-class memberships without dynamic lookup."""
from pathlib import Path
import hashlib, importlib.util, json, math, os, resource, signal, sys, traceback, types
p = Path(__file__).with_name('hmath_rotation_orders_native.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == '69ece86b004ce09608397a96cf09e3e4771e20a6d72755d353b8e6a5075ea426'
spec = importlib.util.spec_from_file_location('reviewed_rotation_helpers', p)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
readback, preserve = helpers.readback, helpers.preserve

def observe_routes(modules, canonical, result):
    assert isinstance(canonical, type)
    for module_name in ('pdg.types.houdini.hqueue', 'pdg.types.schedulers.local'):
        module = modules[module_name]
        row = {'route': module_name + '.PDGNetMQRelay', 'ordinary_module': type(module) is types.ModuleType, 'domain_judgment': 'pending_separate_review', 'cleanup': {'needed': False, 'completed': True, 'reason': 'Stored metadata only; no owned SDK instance or scene mutation.'}}
        result['observations'].append(row)
        if not row['ordinary_module']:
            row['disposition'] = 'unresolved_custom_module_type'
            continue
        namespace = types.ModuleType.__dict__['__dict__'].__get__(module)
        row['stored_dynamic_lookup_hook'] = '__getattr__' in namespace
        row['stored_member_present'] = 'PDGNetMQRelay' in namespace
        if not row['stored_member_present']:
            row['stored_absence_without_dynamic_lookup'] = not row['stored_dynamic_lookup_hook']
            row['disposition'] = 'stored_absence' if row['stored_absence_without_dynamic_lookup'] else 'unresolved_dynamic_lookup'
            continue
        value = namespace['PDGNetMQRelay']
        row['stored_value_is_class'] = isinstance(value, type)
        row['same_canonical_class'] = value is canonical
        if row['stored_value_is_class']:
            stored_class = type.__dict__['__dict__'].__get__(value)
            module_field = stored_class.get('__module__')
            row['stored_class_module'] = module_field if type(module_field) is str else None
        row['disposition'] = 'same_canonical_class' if row['same_canonical_class'] else 'unresolved_different_value'

def exercise(result, plan):
    required = ('pdg', '_pdg', 'pdgutils', '_pdgutils', 'pdgutils.pdgnetmqrelay', 'pdg.types.houdini.hqueue', 'pdg.types.schedulers.local', 'pdg.job.callbackserver', 'pdg.job.eventdispatch')
    result['dependency_preflight'] = {name: name in sys.modules for name in required}
    assert all(result['dependency_preflight'].values())
    for name, expected in plan['source_modules'].items():
        assert hashlib.sha256(Path(expected['path']).read_bytes()).hexdigest() == expected['sha256']
    before_observation = set(sys.modules)
    result['module_sources'] = {}
    for name, expected in plan['source_modules'].items():
        module = sys.modules[name]
        if type(module) is not types.ModuleType:
            result['module_sources'][name] = {'ordinary_module': False, 'source_correspondence': 'unresolved'}
            continue
        namespace = types.ModuleType.__dict__['__dict__'].__get__(module)
        actual = Path(namespace['__file__']).resolve()
        observed = {'path': str(actual), 'sha256': hashlib.sha256(actual.read_bytes()).hexdigest()}
        result['module_sources'][name] = observed
        assert observed == expected
    compiled = sys.modules['pdgutils.pdgnetmqrelay']
    assert type(compiled) is types.ModuleType
    namespace = types.ModuleType.__dict__['__dict__'].__get__(compiled)
    canonical = namespace['PDGNetMQRelay']
    assert isinstance(canonical, type)
    result['canonical_dependency'] = {'stored_class': True, 'namespace': 'pdgutils.pdgnetmqrelay', 'name': 'PDGNetMQRelay'}
    observe_routes(sys.modules, canonical, result)
    assert len(result['observations']) == 2
    result['new_modules'] = sorted(set(sys.modules) - before_observation)
    assert not result['new_modules']

def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    result = {'complete': False, 'measurement_only': True, 'domain_judgment': 'pending_separate_review', 'observations': [], 'target_method_attempts': 0, 'target_method_invocations': 0, 'measured_exceptions': 0, 'helper_readbacks': 0, 'setup_calls': {'Vector3': 0}, 'newly_typed': 0, 'existing_signature_improvements': 0, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'reused_unchanged_valid_cases': 0, 'metadata_limit': 'Two stored module memberships only; no callable owners, signatures, construction, relay operations or API-usage proof. No additional module imports allowed.', 'preservation_limit': 'Only immediate /obj children and named PDG contexts, not whole-scene snapshot.'}
    def deadline(signum, frame):
        raise TimeoutError('Scheduler-relay stored-membership deadline')
    signal.signal(signal.SIGALRM, deadline)
    parent = before = contexts = pdg = None
    try:
        signal.alarm(90)
        import hou, pdg
        for name in ('hou', '_hou', '_pdg', '_pdgutils'):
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
        exercise(result, plan)
        assert result['target_method_attempts'] == result['target_method_invocations'] == 0
        result['complete'] = True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        try:
            preserve(result, parent, before, contexts, pdg)
        except BaseException as error:
            result.update(complete=False, preservation_error_type=type(error).__name__, preservation_traceback=traceback.format_exc())
        (out / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
    if not result['complete']:
        sys.exit(1)
if __name__ == '__main__':
    main()
