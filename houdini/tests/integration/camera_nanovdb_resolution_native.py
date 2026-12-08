"""Finite configured resolution pairs on owned standalone and in-memory cameras."""
import array,ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
class PrerequisiteUnavailable(RuntimeError):
    pass
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    root,plan_path=map(Path,sys.argv[1:3]);plan=json.loads(plan_path.read_text())
    result={'complete':False,'exercise_sha256':digest(__file__),'plan_sha256':digest(plan_path),'observations':[],'source_bindings':{},'actual_providers':{},'cleanup':{'attempts':[],'completed':False},'target_calls_expected':4,'target_owners_expected':2,'newly_typed_delta':0,'existing_signature_improvements_claimed':0,'evidence_limit':'Four finite configured resolution pairs on owned Camera and CameraPrim; no rendered image or UI behavior claim. NanoVDB evidence reused separately, no new call here. Zero public discovery or new typing.'}
    geometry=None;camera=None;primitive=None;cleanup_errors=[];primary=None;before_scene=before_contexts=None
    def expired(signum,frame):raise TimeoutError('Owned camera resolution deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        helper = Path(plan['measurement_helper']['path'])
        assert digest(helper) == plan['measurement_helper']['sha256']
        tree = ast.parse(helper.read_text())
        names = {'safe_value'}
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert len(selected) == 1
        namespace = {'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        original_safe_value = namespace['safe_value']
        def safe_value(value):
            if type(value) is str:
                return {'type_name': 'str', 'count': len(value), 'prefix': value[:64], 'truncated': len(value)>64}
            return original_safe_value(value)
        result['measurement_helper_sha256'] = digest(helper)
        import hou
        import _hou
        import pdg
        import _pdg
        import _struct
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg),
                             ('array', array), ('_struct', _struct)]:
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == plan['providers'][name], name
        result['runtime_version'] = hou.applicationVersionString()
        assert hou.applicationVersion() == (22, 0, 508)
        result['affinity']=sorted(os.sched_getaffinity(0));assert result['affinity']==[2,3]
        before_scene = tuple(hou.node('/obj').children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec',
                            flags=0, dont_inherit=True, optimize=sys.flags.optimize)
        code_helper = Path(plan['code_helper']['path'])
        assert digest(code_helper) == plan['code_helper']['sha256']
        helper_tree = ast.parse(code_helper.read_text())
        code_namespace = {'types': types, 'struct': struct, 'json': json}
        code_namespace['CODE_FIELDS'] = ast.literal_eval(next(
            n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        selected = [n for n in helper_tree.body
                    if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(selected) == 2
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(code_helper), 'exec'), code_namespace)
        snapshot = code_namespace['code_snapshot']
        for row in plan['binding_methods']:
            owner = row['class']
            name = row['method']
            if owner is None:
                actual = vars(hou)[name]
                expected = next(x for x in reference.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = name
            else:
                actual = vars(vars(hou)[owner])[name]
                cls = next(x for x in reference.co_consts
                           if type(x) is types.CodeType and x.co_name == owner)
                expected = next(x for x in cls.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = owner + '_' + name
            target_name=row.get('native_target',target_name)
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ == (tuple(row['expected_defaults']) if 'expected_defaults' in row else None) and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType
                          and native.__module__ == '_hou' and native.__name__ == target_name}
            if 'additional_native_targets' in row:
                for extra in row['additional_native_targets']:
                    target=getattr(_hou,extra)
                    checks['builtin_'+extra]=(type(target) is types.BuiltinFunctionType and target.__module__=='_hou' and target.__name__==extra)
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values()), (owner, name, checks)
        mapped = {str(Path(line.split()[-1]).resolve()) for line in Path('/proc/self/maps').read_text().splitlines() if len(line.split()) >= 6 and line.split()[-1].startswith('/')}
        for name, pin in plan['implementation_libraries'].items():
            library = Path(pin['path'])
            assert str(library.resolve()) in mapped and digest(library) == pin['sha256']
            result['actual_providers'][name] = {'path': str(library), 'sha256': digest(library)}
        cases=plan['cases']
        assert cases==[[320,240],[1280,720]]
        assert all(len(pair)==2 and all(type(x) is int and 0<x<=2048 for x in pair) for pair in cases)
        setup=result['setup']={'stage':'construct_standalone'}
        camera=hou.Camera();setup['camera_type']=type(camera).__name__;assert type(camera) is hou.Camera
        setup['stage']='construct_owned_geometry'
        geometry=hou.Geometry();setup['geometry_type']=type(geometry).__name__;assert type(geometry) is hou.Geometry
        assert geometry.points()==() and geometry.prims()==()
        setup['stage']='create_camera_primitive'
        primitive=geometry.createCameraPrim();setup['primitive_type']=type(primitive).__name__;assert type(primitive) is hou.CameraPrim
        setup['stage']='finite_configured_pairs'
        for owner, receiver in [('Camera',camera),('CameraPrim',primitive)]:
            for pair in cases:
                row={'identity':'hou.'+owner+'.resolution','expected':pair,'stage':'configure','passed':False};result['observations'].append(row)
                returned=receiver.setResolution(tuple(pair));row['setter_return']=safe_value(returned);assert returned is None
                row['stage']='target_call';actual=receiver.resolution();row.update(container=type(actual).__name__,stage='observed')
                if type(actual) is tuple:row.update(count=len(actual),items=[safe_value(x) for x in actual[:3]],element_kinds=[type(x).__name__ for x in actual[:3]],truncated=len(actual)>3)
                assert type(actual) is tuple and len(actual)==2 and all(type(x) is int for x in actual) and actual==tuple(pair)
                row.update(passed=True,stage='completed')
        result['finite_expected_contract_passed']=len(result['observations'])==4 and all(x['passed'] for x in result['observations'])
        assert result['finite_expected_contract_passed']
    except BaseException as error:
        primary=error;result['fatal_type']=type(error).__name__;traceback.print_exc()
    finally:
        if geometry is not None:
            entry={'kind':'owned_geometry_clear','completed':False};result['cleanup']['attempts'].append(entry)
            try:
                value=geometry.clear();entry.update(returned_type=type(value).__name__,returned=safe_value(value));assert value is None
                points=geometry.points();prims=geometry.prims();entry.update(points_type=type(points).__name__,points_count=len(points) if type(points) is tuple else None,prims_type=type(prims).__name__,prims_count=len(prims) if type(prims) is tuple else None)
                assert type(points) is tuple and not points and type(prims) is tuple and not prims
                entry['completed']=True
            except BaseException as error:entry['error_type']=type(error).__name__;cleanup_errors.append(error)
        camera=None;primitive=None
        try:
            result['scene_preserved']=before_scene is not None and tuple(hou.node('/obj').children())==before_scene
        except BaseException as error:result['scene_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['contexts_preserved']=before_contexts is not None and tuple(sorted(pdg.GraphContext.names()))==before_contexts
        except BaseException as error:result['contexts_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        result['cleanup']['completed']=not cleanup_errors and geometry is not None and len(result['cleanup']['attempts'])==1 and result['cleanup']['attempts'][0]['completed']
        result['cleanup_error_types']=[type(x).__name__ for x in cleanup_errors]
        result['complete']=primary is None and result.get('finite_expected_contract_passed',False) and result['cleanup']['completed'] and result.get('scene_preserved',False) and result.get('contexts_preserved',False)
        signal.alarm(0);(root/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if primary is not None:raise primary
    assert result['complete']

if __name__=='__main__':main()
