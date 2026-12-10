"""Discriminate direct verb converter domains with finite owned geometry inputs."""
from pathlib import Path
import ast
import hashlib
import json
import os
import resource
import signal
import struct
import sys
import traceback
import types

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def raw(value, depth=0):
    kind = type(value)
    record = dict(kind=kind.__module__+'.'+kind.__qualname__)
    if kind in (type(None), bool, int, float):
        record.update(value=value, complete=True)
    elif kind in (str, bytes):
        record.update(value=value[:1024].hex() if kind is bytes else value[:1024],
            length=len(value), complete=len(value) <= 1024)
    elif kind in (list, tuple) and depth < 4:
        record.update(items=[raw(v, depth+1) for v in value[:4]], length=len(value), complete=len(value) <= 4)
        record['complete'] = record['complete'] and all(v['complete'] for v in record['items'])
    else:
        record.update(complete=False, limit='Opaque value;no repr or member inspection.')
    return record


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = dict(actor='root', role='pilot', complete=False, observations=[], support_reads=[],
        providers={}, cleanup={}, source_bindings={}, target_calls=0, geometry_constructions=0,
        point_creations=0, position_writes=0, data_id_increments=0,
        exercise_sha256=digest(__file__), plan_sha256=digest(plan_path))
    prior_handler = signal.getsignal(signal.SIGALRM)
    geometries = []
    parent = verb = category = destination = other = point = returned = inputs = None
    before_scene = before_contexts = before_dirty = None
    cleanup_errors = []
    def expired(signum, frame):
        raise TimeoutError('Owned geometry execution diagnostic deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert digest(__file__) == plan['child_sha256']
        assert sorted(os.sched_getaffinity(0)) == [2, 3]
        result['forbidden_process_attempts'] = []
        def no_process(event, args):
            if event in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn', 'os.exec'}:
                result['forbidden_process_attempts'].append(event)
                raise RuntimeError('Nested process forbidden')
        sys.addaudithook(no_process)
        import hou, _hou, pdg, _pdg
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg)]:
            path = Path(module.__file__).resolve()
            result['providers'][name] = dict(path=str(path), sha256=digest(path))
            assert result['providers'][name] == plan['providers'][name]
        assert hou.applicationVersion() == (22, 0, 508)
        result['runtime_version'] = hou.applicationVersionString()
        helper = Path(plan['code_helper']['path'])
        assert digest(helper) == plan['code_helper']['sha256']
        tree = ast.parse(helper.read_text())
        ns = dict(types=types, struct=struct, json=json)
        ns['CODE_FIELDS'] = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(functions) == 2
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(helper), 'exec'), ns)
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        classes = {c.co_name: c for c in reference.co_consts if type(c) is types.CodeType}
        for binding in plan['binding_methods']:
            class_name, name = binding['class'], binding['method']
            expected_code = next(c for c in classes[class_name].co_consts if type(c) is types.CodeType and c.co_name == name)
            owner = type(hou.hipFile) if class_name == 'hipFile' else getattr(hou, class_name)
            function = vars(owner)[name]
            native_name = binding.get('native_target', class_name+'_'+name)
            native = getattr(_hou, native_name)
            checks = dict(exact_function=type(function) is types.FunctionType,
                globals_are_hou=function.__globals__ is vars(hou),
                extension_binding=function.__globals__.get('_hou') is _hou,
                defaults=function.__defaults__ == (tuple(binding['expected_defaults']) if binding['expected_defaults'] else None)
                    and function.__kwdefaults__ is None,
                no_closure=function.__closure__ is None,
                source_code=ns['code_snapshot'](function.__code__) == ns['code_snapshot'](expected_code),
                builtin_target=type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == native_name)
            result['source_bindings'][class_name+'.'+name] = checks
            assert all(checks.values()), (class_name, name)
            if name == '__init__':
                native_init = getattr(_hou, class_name+'_swiginit')
                checks = dict(builtin_target=type(native_init) is types.BuiltinFunctionType
                    and native_init.__module__ == '_hou' and native_init.__name__ == class_name+'_swiginit')
                result['source_bindings'][class_name+'_swiginit'] = checks
                assert all(checks.values())
        for name in ('node', 'sopNodeTypeCategory', 'time', 'frame'):
            function, native = vars(hou)[name], getattr(_hou, name)
            if type(function) is types.BuiltinFunctionType:
                checks = dict(exact_native_alias=function is native, native_module=function.__module__ == '_hou',
                    native_name=function.__name__ == name,
                    source_alias=any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)
                        and isinstance(n.value, ast.Attribute) and isinstance(n.value.value, ast.Name)
                        and n.value.value.id == '_hou' and n.value.attr == name for n in ast.walk(ast.parse(source.read_text()))))
            else:
                expected_code = next(c for c in reference.co_consts if type(c) is types.CodeType and c.co_name == name)
                checks = dict(exact_function=type(function) is types.FunctionType,
                    globals_are_hou=function.__globals__ is vars(hou),
                    extension_binding=function.__globals__.get('_hou') is _hou,
                    defaults=function.__defaults__ == ((False,) if name == 'frame' else None) and function.__kwdefaults__ is None,
                    no_closure=function.__closure__ is None,
                    source_code=ns['code_snapshot'](function.__code__) == ns['code_snapshot'](expected_code),
                    builtin_target=type(native) is types.BuiltinFunctionType and native.__module__ == '_hou' and native.__name__ == name)
            result['source_bindings'][name] = checks
            assert all(checks.values()), name
        parent = hou.node('/obj')
        assert parent is not None
        before_scene = tuple(parent.children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        before_dirty = hou.hipFile.hasUnsavedChanges()
        category = hou.sopNodeTypeCategory()
        result['category_lookup_return'] = raw(category)
        assert isinstance(category, hou.NodeTypeCategory)
        assert category.nodeVerb.__func__ is vars(hou.OpNodeTypeCategory)['nodeVerb']
        verb = category.nodeVerb('merge')
        assert type(verb) is hou.SopVerb
        assert verb.execute.__func__ is vars(hou.SopVerb)['execute']
        result['setup'] = dict(category_lookups=1, verb_lookups=1, requested_verb_name='merge',
            scene_node_creations=0, external_files=0, direct_node_cooks=0)
        def make_geometry(position):
            geometry = hou.Geometry()
            geometries.append(geometry)
            result['geometry_constructions'] += 1
            created = geometry.createPoint()
            result['point_creations'] += 1
            created.setPosition(position)
            result['position_writes'] += 1
            geometry.incrementAllDataIds()
            result['data_id_increments'] += 1
            return geometry
        def positions(geometry, label):
            read = dict(label=label, stage='points_attempt')
            result['support_reads'].append(read)
            points = geometry.points()
            read.update(stage='points_return', raw=raw(points))
            primitive_count = geometry.primCount()
            read['primitive_count_raw'] = raw(primitive_count)
            assert type(points) is tuple and len(points) <= 3
            assert type(primitive_count) is int and primitive_count == 0
            coordinates = []
            read['positions'] = []
            for item in points:
                assert type(item) is hou.Point
                row = dict(stage='position_attempt')
                read['positions'].append(row)
                vector = item.position()
                row.update(stage='position_return', raw=raw(vector), coordinates=[])
                assert type(vector) is hou.Vector3
                values = []
                for index in range(3):
                    component = vector[index]
                    row['coordinates'].append(dict(index=index, raw=raw(component)))
                    assert type(component) is float
                    values.append(component)
                coordinates.append(values)
            return coordinates
        result['time_before'] = raw(hou.time())
        result['frame_before'] = raw(hou.frame())
        assert result['time_before']['kind'] == result['frame_before']['kind'] == 'builtins.float'
        for method_name in plan['target_methods']:
            for form in plan['forms']:
                label = method_name+'_'+form
                destination = make_geometry((1.0, 2.0, 3.0))
                other = make_geometry((4.0, 5.0, 6.0))
                row = dict(label=label, method=method_name, form=form, yielded_input_elements=0)
                result['observations'].append(row)
                if form == 'list_geometry':
                    inputs = [other]
                    expected_positions = [[4.0, 5.0, 6.0]]
                elif form == 'tuple_geometry':
                    inputs = (other,)
                    expected_positions = [[4.0, 5.0, 6.0]]
                elif form == 'iterator_geometry':
                    inputs = iter([other])
                    expected_positions = [[4.0, 5.0, 6.0]]
                elif form == 'generator_geometry':
                    def generate():
                        row['yielded_input_elements'] += 1
                        yield other
                    inputs = generate()
                    expected_positions = [[4.0, 5.0, 6.0]]
                elif form == 'list_optional_geometry':
                    inputs = [other, None]
                    expected_positions = [[4.0, 5.0, 6.0]]
                elif form == 'iterator_optional_geometry':
                    inputs = iter([other, None])
                    expected_positions = [[4.0, 5.0, 6.0]]
                else:
                    raise AssertionError('Unreviewed form')
                row['input_kind'] = raw(inputs)
                row['before_destination'] = positions(destination, label+'_destination_before')
                row['before_other'] = positions(other, label+'_other_before')
                row['time_before'] = raw(hou.time())
                row['frame_before'] = raw(hou.frame())
                method = getattr(verb, method_name)
                assert type(method) is types.MethodType and method.__self__ is verb
                assert method.__func__ is vars(hou.SopVerb)[method_name]
                result['target_calls'] += 1
                try:
                    returned = method(destination, inputs) if method_name == 'execute' else method(destination, inputs, 0.0, False)
                except Exception as error:
                    row.update(outcome='exception', exception_type=type(error).__name__,
                        exception_module=type(error).__module__, message=str(error)[:4096])
                else:
                    row.update(outcome='return', raw_return=raw(returned))
                row['after_destination'] = positions(destination, label+'_destination_after')
                row['after_other'] = positions(other, label+'_other_after')
                row['time_after'] = raw(hou.time())
                row['frame_after'] = raw(hou.frame())
                assert row['frame_before'] == row['frame_after'] == result['frame_before']
                assert row['time_before'] == row['time_after'] == result['time_before']
                assert row['before_destination'] == [[1.0, 2.0, 3.0]]
                assert row['before_other'] == row['after_other'] == [[4.0, 5.0, 6.0]]
                if row['outcome'] == 'return':
                    assert row['raw_return'] == raw(None)
                    assert row['after_destination'] == expected_positions
                    if form == 'generator_geometry':
                        assert row['yielded_input_elements'] == 1
                    if form.startswith('iterator_') or form == 'generator_geometry':
                        sentinel = object()
                        extra = next(inputs, sentinel)
                        row['iterator_exhausted'] = extra is sentinel
                        row['after_exhaustion_probe'] = raw(extra)
                        assert row['iterator_exhausted']
                else:
                    assert form not in ('list_geometry', 'tuple_geometry'), 'Accepted-domain control failed'
                    assert row['after_destination'] == row['before_destination'], 'Rejected candidate mutated destination'
                    row['iterator_exhaustion_probe'] = 'Not attempted on rejected candidates;would alter rejected input'
                row['passed_observation'] = True
        assert result['target_calls'] == plan['target_call_count'] == len(result['observations'])
        assert all(r.get('passed_observation') for r in result['observations'])
        result['time_after'] = raw(hou.time())
        result['frame_after'] = raw(hou.frame())
        assert result['time_after'] == result['time_before']
        assert result['frame_after'] == result['frame_before']
        assert not result['forbidden_process_attempts']
        result['complete'] = True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        result['cleanup']['geometry_results'] = []
        for geometry in geometries:
            try:
                geometry.clear()
                count = geometry.pointCount()
                record = dict(points=raw(count))
                result['cleanup']['geometry_results'].append(record)
                prims = geometry.primCount()
                record.update(primitives=raw(prims), passed=count == 0 and prims == 0)
            except BaseException as error:
                cleanup_errors.append('owned_geometry:'+type(error).__name__)
        for key, query, expected in [
            ('time_preserved', lambda: raw(hou.time()), result.get('time_before')),
            ('frame_preserved', lambda: raw(hou.frame()), result.get('frame_before')),
            ('scene_preserved', lambda: tuple(parent.children()), before_scene),
            ('contexts_preserved', lambda: tuple(sorted(pdg.GraphContext.names())), before_contexts),
            ('hip_dirty_preserved', lambda: hou.hipFile.hasUnsavedChanges(), before_dirty),
        ]:
            try:
                result['cleanup'][key] = expected is not None and query() == expected
            except BaseException as error:
                cleanup_errors.append(key+':'+type(error).__name__)
        destination = other = point = returned = inputs = verb = category = None
        geometries.clear()
        result['cleanup']['owned_wrapper_list_released'] = not geometries
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prior_handler)
        result['cleanup']['alarm_restored'] = signal.getsignal(signal.SIGALRM) == prior_handler
        result['cleanup_errors'] = cleanup_errors
        result['complete'] = result['complete'] and not cleanup_errors and all(
            result['cleanup'].get(k) for k in ['time_preserved', 'frame_preserved', 'scene_preserved', 'contexts_preserved', 'hip_dirty_preserved', 'owned_wrapper_list_released', 'alarm_restored'])
        result['complete'] = result['complete'] and len(result['cleanup']['geometry_results']) == plan['expected_geometry_constructions'] and all(r['passed'] for r in result['cleanup']['geometry_results'])
        (root/'native.json').write_text(json.dumps(result, indent=2)+'\n')
    assert result['complete'], 'Native contract incomplete;raw results preserved'


if __name__ == '__main__':
    main()
