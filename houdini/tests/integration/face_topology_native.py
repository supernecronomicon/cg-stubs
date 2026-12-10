"""Observe direct polygon ownership and closure contracts on one owned geometry."""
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
        providers={}, cleanup={}, source_bindings={}, target_calls=0,
        exercise_sha256=digest(__file__), plan_sha256=digest(plan_path))
    prior_handler = signal.getsignal(signal.SIGALRM)
    geometries = []
    parent = point = returned = None
    before_scene = before_contexts = before_dirty = None
    cleanup_errors = []
    points, created_vertices = [], []
    polygon = vertices = linked_point = linked_prim = vertex = geometry = None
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
        for name in ('node', 'time', 'frame'):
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
        def positions(geometry, label):
            read = dict(label=label, stage='points_attempt')
            result['support_reads'].append(read)
            points = geometry.points()
            read.update(stage='points_return', raw=raw(points))
            primitive_count = geometry.primCount()
            read['primitive_count_raw'] = raw(primitive_count)
            assert type(points) is tuple and len(points) <= 3
            assert type(primitive_count) is int and primitive_count == 1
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
        points, created_vertices = [], []
        result['setup'] = dict(geometry_constructions=0, point_creations=0, position_writes=0, polygon_constructions=0)
        result['support_calls'] = []
        selected = {'Face.addVertex', 'Face.isClosed', 'Face.setIsClosed', 'Prim.vertices'}
        def invoke(owner, receiver, method_name, args=(), target=False):
            identity = owner+'.'+method_name
            row = dict(identity=identity, stage='binding_attempt')
            (result['observations'] if target else result['support_calls']).append(row)
            function = vars(getattr(hou, owner))[method_name]
            method = getattr(receiver, method_name)
            row['bound_receiver_exact'] = type(method) is types.MethodType and method.__self__ is receiver and method.__func__ is function
            assert row['bound_receiver_exact']
            assert (identity in selected) == target
            row['stage'] = 'call_attempt'
            if target:
                result['target_calls'] += 1
            try:
                value = method(*args)
            except BaseException as error:
                row.update(stage='call_exception', exception_module=type(error).__module__,
                    exception_type=type(error).__name__, message=str(error)[:4096])
                raise
            row.update(stage='call_return', raw_return=raw(value))
            return value, row
        def associations(vertex, expected_point, polygon):
            linked_point, _ = invoke('Vertex', vertex, 'point')
            assert type(linked_point) is hou.Point
            linked_prim, _ = invoke('Vertex', vertex, 'prim')
            assert type(linked_prim) is hou.Polygon
            point_equal, _ = invoke('Point', linked_point, '__eq__', (expected_point,))
            prim_equal, _ = invoke('Prim', linked_prim, '__eq__', (polygon,))
            assert type(point_equal) is type(prim_equal) is bool and point_equal and prim_equal
            return dict(point_matches=raw(point_equal), primitive_matches=raw(prim_equal))
        setup_rows = []
        result['setup_observations'] = setup_rows
        row = dict(stage='geometry_construction_attempt')
        setup_rows.append(row)
        geometry = hou.Geometry()
        geometries.append(geometry)
        row.update(stage='geometry_construction_return', raw_return=raw(geometry))
        assert type(geometry) is hou.Geometry
        result['setup']['geometry_constructions'] += 1
        for coordinates in [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 3.0, 0.0)]:
            point, _ = invoke('Geometry', geometry, 'createPoint')
            assert type(point) is hou.Point
            points.append(point)
            result['setup']['point_creations'] += 1
            returned, _ = invoke('Point', point, 'setPosition', (coordinates,))
            assert returned is None
            result['setup']['position_writes'] += 1
        polygon, row = invoke('Geometry', geometry, 'createPolygon', (False,))
        assert type(polygon) is hou.Polygon
        result['setup']['polygon_constructions'] += 1
        result['before_points'] = positions(geometry, 'before_polygon_targets')
        initial_closed, row = invoke('Face', polygon, 'isClosed', target=True)
        assert type(initial_closed) is bool and initial_closed is False
        for point in points:
            vertex, row = invoke('Face', polygon, 'addVertex', (point,), target=True)
            assert type(vertex) is hou.Vertex
            created_vertices.append(vertex)
            row['associations'] = associations(vertex, point, polygon)
        vertices, row = invoke('Prim', polygon, 'vertices', target=True)
        assert type(vertices) is hou._VertexTupleGenerator
        count, _ = invoke('_VertexTupleGenerator', vertices, '__len__')
        assert type(count) is int and count == 3
        row['indexed_vertices'] = []
        for index in range(3):
            vertex, _ = invoke('_VertexTupleGenerator', vertices, '__getitem__', (index,))
            item = dict(index=index, raw=raw(vertex))
            row['indexed_vertices'].append(item)
            assert type(vertex) is hou.Vertex
            item['associations'] = associations(vertex, points[index], polygon)
        before_count, _ = invoke('Prim', polygon, 'numVertices')
        returned, row = invoke('Face', polygon, 'setIsClosed', (True,), target=True)
        assert returned is None
        final_closed, row = invoke('Face', polygon, 'isClosed', target=True)
        assert type(final_closed) is bool and final_closed is True
        after_count, _ = invoke('Prim', polygon, 'numVertices')
        assert type(before_count) is type(after_count) is int and before_count == after_count == 3
        result['after_points'] = positions(geometry, 'after_polygon_targets')
        assert result['before_points'] == result['after_points'] == [[0.0,0.0,0.0], [2.0,0.0,0.0], [0.0,3.0,0.0]]
        result['time_after'] = raw(hou.time())
        result['frame_after'] = raw(hou.frame())
        assert result['time_after'] == result['time_before'] and result['frame_after'] == result['frame_before']
        assert result['target_calls'] == plan['target_call_count'] == len(result['observations']) == 7
        assert len(result['support_calls']) == 37
        for row in result['observations']:
            assert row['stage'] == 'call_return' and row['bound_receiver_exact']
        result['completed_target_owners'] = sorted({r['identity'] for r in result['observations']})
        assert len(result['completed_target_owners']) == 4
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
                record.update(primitives=raw(prims), passed=type(count) is int and type(prims) is int and count == 0 and prims == 0)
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
        point = returned = None
        geometries.clear()
        points.clear()
        created_vertices.clear()
        polygon = vertices = linked_point = linked_prim = vertex = geometry = None
        result['cleanup']['owned_wrapper_list_released'] = not geometries and not points and not created_vertices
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
