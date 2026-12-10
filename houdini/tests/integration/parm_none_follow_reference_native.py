"""Observe None/reference-flag combinations on one owned geometry parameter."""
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
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def raw(value, depth=0):
    kind = type(value)
    out = dict(kind=kind.__module__ + '.' + kind.__qualname__)
    if kind in (type(None), bool, int, float):
        out.update(value=value, complete=True)
    elif kind in (str, bytes):
        out.update(value=value[:1024].hex() if kind is bytes else value[:1024],
                   length=len(value), complete=len(value) <= 1024)
    elif kind in (list, tuple) and depth < 4:
        out.update(items=[raw(item, depth + 1) for item in value[:4]],
                   length=len(value), complete=len(value) <= 4)
        out['complete'] = out['complete'] and all(item['complete'] for item in out['items'])
    else:
        out.update(complete=False, limit='Opaque SDK/foreign value or depth four; no repr or member inspection.')
    return out

def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = dict(actor='root', role='pilot', complete=False, observations=[],
                  source_bindings={}, actual_providers={}, cleanup={},
                  exercise_sha256=digest(__file__), plan_sha256=digest(plan_path),
                  target_calls=0, newly_typed_delta=0, public_owner_discoveries=0)
    prior_handler = signal.getsignal(signal.SIGALRM)
    parent = owned = geometry = None
    before_scene = before_contexts = None
    cleanup_errors = []

    def expired(signum, frame):
        raise TimeoutError('Owned parameter diagnostic deadline exceeded')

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
            observed = dict(path=str(path), sha256=digest(path))
            result['actual_providers'][name] = observed
            assert observed == plan['providers'][name]
        assert hou.applicationVersion() == (22, 0, 508)
        result['runtime_version'] = hou.applicationVersionString()
        helper = Path(plan['code_helper']['path'])
        assert digest(helper) == plan['code_helper']['sha256']
        tree = ast.parse(helper.read_text())
        ns = dict(types=types, struct=struct, json=json)
        ns['CODE_FIELDS'] = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(functions) == 2
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(helper), 'exec'), ns)
        snapshot = ns['code_snapshot']
        companion = Path(plan['companion_source']['path'])
        assert digest(companion) == plan['companion_source']['sha256']
        compiled = compile(companion.read_text(), str(companion), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        expected = next(c for c in compiled.co_consts if type(c) is types.CodeType and c.co_name == 'set')
        actual = vars(hou.Parm)['set']
        module = sys.modules['houpythonportion.Parm']
        checks = dict(exact_function=type(actual) is types.FunctionType,
                      actual_source_module=actual.__globals__ is vars(module),
                      source_provider=digest(Path(module.__file__).resolve()) == plan['companion_source']['sha256'],
                      public_hou_binding=actual.__globals__.get('hou') is hou,
                      no_closure=actual.__closure__ is None,
                      actual_defaults=actual.__defaults__ == (None, None) and actual.__kwdefaults__ is None,
                      code_matches_source=snapshot(actual.__code__) == snapshot(expected))
        result['source_bindings']['hou.Parm.set'] = checks
        assert all(checks.values())
        parent = hou.node('/obj')
        assert parent is not None
        before_scene = tuple(parent.children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        name = 'typing_parm_none_' + uuid.uuid4().hex
        assert all(node.name() != name for node in before_scene)
        owned = parent.createNode('null', node_name=name, run_init_scripts=False, load_contents=False, exact_type_name=True, force_valid_node_name=False)
        result['owned_node_path'] = owned.path()
        assert owned.path() == '/obj/' + name and not owned.children()
        template = hou.DataParmTemplate('typing_geometry', 'Typing geometry', 1, data_parm_type=hou.dataParmType.Geometry)
        owned.addSpareParmTuple(template)
        parameter = owned.parm('typing_geometry')
        assert type(parameter) is hou.Parm
        geometry = hou.Geometry()
        point = geometry.createPoint()
        point.setPosition((1.0, 2.0, 3.0))
        result['setup'] = dict(owned_node_creations=1, spare_template_constructions=1,
                               spare_tuple_additions=1, geometry_constructions=1,
                               point_creations=1, point_position_writes=1, node_cooks=0)
        result['support_readbacks'] = []
        def state():
            entry = dict(stage='evalAsGeometry_attempt')
            result['support_readbacks'].append(entry)
            try:
                value = parameter.evalAsGeometry()
            except Exception as error:
                entry.update(stage='evalAsGeometry_exception', exception_type=type(error).__name__, message=str(error)[:4096])
                raise
            entry.update(stage='evalAsGeometry_return', kind=type(value).__module__ + '.' + type(value).__qualname__, raw=raw(value))
            if value is None:
                return dict(kind='None')
            assert type(value) is hou.Geometry
            entry['points_stage'] = 'attempt'
            points = value.points()
            entry['points_kind'] = type(points).__module__ + '.' + type(points).__qualname__
            entry['points_raw'] = raw(points)
            if type(points) is tuple:
                entry['point_count'] = len(points)
                entry['point_kinds'] = [type(item).__module__ + '.' + type(item).__qualname__ for item in points[:2]]
            assert type(points) is tuple and len(points) <= 2
            positions = []
            entry['position_reads'] = []
            for item in points:
                assert type(item) is hou.Point
                position_entry = dict(stage='position_attempt')
                entry['position_reads'].append(position_entry)
                position = item.position()
                position_entry.update(stage='position_return', kind=type(position).__module__ + '.' + type(position).__qualname__, raw=raw(position))
                assert type(position) is hou.Vector3
                coordinates = []
                position_entry['coordinate_reads'] = []
                for index in (0, 1, 2):
                    coordinate = position[index]
                    coordinate_record = dict(index=index, kind=type(coordinate).__name__)
                    position_entry['coordinate_reads'].append(coordinate_record)
                    if type(coordinate) in (int, float, str, bool, type(None)):
                        coordinate_record['value'] = coordinate
                    assert type(coordinate) is float
                    coordinates.append(coordinate)
                positions.append(coordinates)
            entry['primitive_count_stage'] = 'attempt'
            count = value.primCount()
            entry.update(primitive_count_kind=type(count).__name__, primitive_count_raw=raw(count))
            if type(count) in (int, float, str, bool, type(None)):
                entry['primitive_count'] = count
            assert type(count) is int
            return dict(kind='hou.Geometry', point_count=len(points), positions=positions, primitive_count=count)
        expected_geometry = dict(kind='hou.Geometry', point_count=1, positions=[[1.0, 2.0, 3.0]], primitive_count=0)
        missing = object()
        def invoke(value, flag, label, purpose):
            row = dict(label=label, purpose=purpose, value_kind='None' if value is None else 'hou.Geometry',
                       flag_kind='omitted' if flag is missing else 'None' if flag is None else type(flag).__name__,
                       flag_value=None if flag is missing else flag)
            result['observations'].append(row)
            row['before_support_index'] = len(result['support_readbacks'])
            row['before'] = state()
            method = parameter.set
            assert type(method) is types.MethodType and method.__self__ is parameter and method.__func__ is actual
            result['target_calls'] += 1
            try:
                returned = method(value) if flag is missing else method(value, follow_parm_reference=flag)
            except Exception as error:
                row.update(outcome='exception', exception_type=type(error).__name__, exception_module=type(error).__module__, message=str(error)[:4096])
                tb = error.__traceback__
                while tb.tb_next is not None:
                    tb = tb.tb_next
                row['exception_origin_is_source_set'] = tb.tb_frame.f_code is actual.__code__
                row['after_support_index'] = len(result['support_readbacks'])
                row['after'] = state()
                assert type(error) is hou.OperationFailed and value is None and type(flag) is bool
                assert row['exception_origin_is_source_set'] and 'follow_parm_reference is not supported when value is None' in row['message']
                assert row['after'] == row['before'] == expected_geometry
            else:
                row.update(outcome='return', return_kind=type(returned).__name__)
                if type(returned) in (int, float, str, bool, type(None)):
                    row['return_value'] = returned
                row['after_support_index'] = len(result['support_readbacks'])
                row['after'] = state()
                assert returned is None
                assert row['after'] == (dict(kind='None') if value is None else expected_geometry)
                assert not (value is None and type(flag) is bool)
            return row
        for label, flag in [('omitted', missing), ('explicit_none', None), ('true', True), ('false', False)]:
            invoke(geometry, missing, label + '_seed', 'setup_target')
            invoke(None, flag, label, 'selected_none')
        for label, flag in [('omitted', missing), ('explicit_none', None), ('true', True), ('false', False)]:
            invoke(None, missing, label + '_clear', 'setup_target')
            invoke(geometry, flag, label, 'selected_non_none_control')
        selected = [r for r in result['observations'] if r['purpose'] == 'selected_none']
        assert result['target_calls'] == 16 and len(selected) == 4
        assert [r['outcome'] for r in selected] == ['return', 'return', 'exception', 'exception']
        assert not result['forbidden_process_attempts']
        result['complete'] = True
    except BaseException as error:
        result.update(fatal_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        if owned is not None:
            try:
                owned.destroy(False)
                result['cleanup']['owned_path_absent'] = hou.node(result['owned_node_path']) is None
            except BaseException as error:
                cleanup_errors.append('owned_node:' + type(error).__name__)
        if geometry is not None:
            try:
                geometry.clear()
                result['cleanup']['source_geometry_cleared'] = geometry.pointCount() == 0 and geometry.primCount() == 0
            except BaseException as error:
                cleanup_errors.append('owned_geometry:' + type(error).__name__)
        for key, query, expected in [
            ('scene_preserved', lambda: tuple(parent.children()), before_scene),
            ('contexts_preserved', lambda: tuple(sorted(pdg.GraphContext.names())), before_contexts),
        ]:
            try:
                result['cleanup'][key] = expected is not None and query() == expected
            except BaseException as error:
                result['cleanup'][key] = False
                cleanup_errors.append(key + ':' + type(error).__name__)
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prior_handler)
        result['cleanup']['alarm_restored'] = signal.alarm(0) == 0 and signal.getsignal(signal.SIGALRM) == prior_handler
        result['cleanup']['errors'] = cleanup_errors
        result['inputs_preserved'] = {path: digest(path) == expected for path, expected in plan['input_files'].items()}
        result['exercise_preserved'] = digest(__file__) == result['exercise_sha256']
        result['plan_preserved'] = digest(plan_path) == result['plan_sha256']
        result['complete'] = bool(result['complete'] and not cleanup_errors and all(result['cleanup'].get(k, False) for k in ('owned_path_absent', 'source_geometry_cleared', 'scene_preserved', 'contexts_preserved', 'alarm_restored')) and all(result['inputs_preserved'].values()) and result['exercise_preserved'] and result['plan_preserved'])
        (root / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
    if not result['complete']:
        sys.exit(1)

if __name__ == '__main__':
    main()
