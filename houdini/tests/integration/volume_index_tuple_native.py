"""Finite owned Volume and empty Float32 VDB integer-triple result checks."""
import array,ast,hashlib,json,math,resource,signal,struct,sys,traceback,types
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
class PrerequisiteUnavailable(RuntimeError):
    pass
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def configuration_value(value, observed, hou, safe_value, depth=0):
    """Retain bounded exact built-in nested verb values; reject unknown shapes."""
    observed['type'] = type(value).__name__
    assert depth <= 4
    if type(value) is dict:
        observed['count'] = len(value)
        observed['items'] = []
        assert len(value) <= 64
        for name, item in value.items():
            row = {'name': safe_value(name), 'name_type': type(name).__name__}
            observed['items'].append(row)
            assert type(name) is str and len(name) <= 256
            configuration_value(item, row, hou, safe_value, depth+1)
    elif type(value) in (tuple, list):
        observed['count'] = len(value)
        observed['items'] = []
        assert len(value) <= 64
        for item in value:
            row = {}; observed['items'].append(row)
            configuration_value(item, row, hou, safe_value, depth+1)
    elif type(value) in (hou.Vector2, hou.Vector3, hou.Vector4):
        count = 2 if type(value) is hou.Vector2 else (3 if type(value) is hou.Vector3 else 4)
        observed['components'] = []
        for i in range(count):
            component = value[i]
            observed['components'].append(safe_value(component))
            assert type(component) is float and math.isfinite(component)
    else:
        observed['value'] = safe_value(value)
        assert type(value) in (int, bool, float, str, type(None))
        if type(value) is float: assert math.isfinite(value)
        if type(value) is str: assert len(value) <= 256

def validate_request(requested, templates, choices, hou, observed):
    """Validate this finite producer's wire domains before native mutation."""
    observed['leaves'] = []
    def scan(mapping):
        assert type(mapping) is dict and len(mapping)<=16
        for name, value in mapping.items():
            row={'name':name,'request_type':type(value).__name__,'stage':'template'}
            observed['leaves'].append(row)
            assert name in templates
            template=templates[name];row['template_class']=type(template).__name__
            components=template.numComponents();row['components_type']=type(components).__name__
            assert type(components) is int
            row['components']=components
            assert 1<=components<=4
            if type(template) is hou.MenuParmTemplate:
                row['stage']='integer_menu'
                assert type(value) is int
                tokens=template.menuItems()
                assert type(tokens) is tuple and 0<len(tokens)<=64 and all(type(x) is str and len(x)<=256 for x in tokens)
                row['index']=value
                assert 0<=value<len(tokens) and name in choices
                row['actual_token']=tokens[value];row['intended_token']=choices[name]
                assert tokens[value]==choices[name]
            elif type(template) is hou.ToggleParmTemplate:
                assert components==1 and type(value) is bool
            elif type(template) is hou.StringParmTemplate:
                assert components==1 and type(value) is str and len(value)<=256
            elif type(template) is hou.FloatParmTemplate:
                if components==1:assert type(value) is float and math.isfinite(value)
                else:assert type(value) is tuple and len(value)==components and all(type(x) is float and math.isfinite(x) for x in value)
            elif type(template) is hou.FolderParmTemplate:
                if name in ('ngrids','numprims'):
                    assert type(value) is list and len(value)==1 and type(value[0]) is dict
                    scan(value[0])
                else:
                    assert name=='source' and type(value) is int and value==0
            else:
                raise TypeError('Unreviewed request template kind')
            row['stage']='completed'
    scan(requested)
    observed['complete']=True

def check_configuration(actual, requested, templates, hou):
    assert type(actual) is dict
    for name, expected in requested.items():
        assert name in actual and name in templates
        value = actual[name]; template = templates[name]
        if type(expected) is list:
            assert type(value) is tuple and len(value) == len(expected) == 1
            check_configuration(value[0], expected[0], templates, hou)
        elif type(template) is hou.MenuParmTemplate:
            assert type(expected) is int and type(value) is int and value==expected
        elif type(expected) is bool:
            assert type(value) is int and value in (0,1) and value==int(expected)
        elif type(expected) is tuple:
            assert type(value) is hou.Vector3
            assert all(type(value[i]) is float and value[i] == expected[i] for i in range(3))
        else:
            assert type(value) is type(expected) and value == expected
def main():
    root,plan_path=map(Path,sys.argv[1:3]);plan=json.loads(plan_path.read_text())
    result={'complete':False,'exercise_sha256':digest(__file__),'plan_sha256':digest(plan_path),'observations':[], 'source_bindings':{},'actual_providers':{},'cleanup':{'attempts':[],'completed':False},'target_calls_expected':6,'target_owners_expected':4,'fixture_execution_attempts':0,'newly_typed_delta':0,'existing_signature_improvements_claimed':0,'evidence_limit':'Two finite owned receivers; empty uniform Float32 VDB. All six results have integer triple shape; only dense-volume resolution has independently configured exact numerical expectation. No position transform correctness or nonempty sparse-grid claim.'}
    geometries=[];cleanup_errors=[];primary=None;before_scene=before_contexts=None
    def expired(signum,frame): raise TimeoutError('Volume integer-triple deadline exceeded')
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
        library = Path(plan['implementation_library']['path'])
        assert str(library.resolve()) in mapped
        assert digest(library) == plan['implementation_library']['sha256']
        result['actual_providers']['implementation_library'] = {'path': str(library), 'sha256': digest(library)}
        metadata_helper = Path(plan['metadata_helper']['path'])
        assert digest(metadata_helper) == plan['metadata_helper']['sha256']
        m_tree = ast.parse(metadata_helper.read_text())
        m_functions = [n for n in m_tree.body if isinstance(n,ast.FunctionDef) and n.name in ('metadata_value','bounded_strings')]
        assert len(m_functions)==2
        m_namespace={'math':math}
        exec(compile(ast.Module(body=m_functions,type_ignores=[]),str(metadata_helper),'exec'),m_namespace)
        producer_helper = Path(plan['template_helper']['path'])
        assert digest(producer_helper)==plan['template_helper']['sha256']
        capture_functions=[n for n in ast.parse(producer_helper.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='capture_templates']
        assert len(capture_functions)==1
        capture_namespace={}
        exec(compile(ast.Module(body=capture_functions,type_ignores=[]),str(producer_helper),'exec'),capture_namespace)
        capture_templates=capture_namespace['capture_templates']
        prior_metadata=json.loads(Path(plan['metadata_result']['path']).read_text())['metadata']
        setup = result['setup'] = {'stage':'metadata','verbs':[]}
        retained_verbs=[]
        configurations=[
            {'ngrids':[{'enable#':True,'name#':'density','class#':2,'type#':0,'precision#':0,'bgfloat#':0.0}],
             'source':0,'voxelsize':1.0,'size':(1.0,1.0,1.0),'center':(0.0,0.0,0.0)},
        ]
        # Resolve the one exact producer and validate metadata before any configuration.
        for index, selection in enumerate(plan['verbs']):
            row={'selection':selection,'stage':'category'}; setup['verbs'].append(row)
            category=getattr(hou,selection['category_function'])()
            assert type(category) is hou.OpNodeTypeCategory
            verb=category.nodeVerb(selection['name'])
            row['verb_type']=type(verb).__name__
            if type(verb) is not getattr(hou,selection['verb_class']): raise PrerequisiteUnavailable('Exact producer unavailable')
            minimum=verb.minNumInputs();row['minimum_inputs']=safe_value(minimum)
            assert type(minimum) is int and minimum==0
            node_types=category.nodeTypes();assert type(node_types) is dict
            node_type=node_types.get(selection['name']);row['node_type']=type(node_type).__name__
            assert type(node_type) is getattr(hou,selection['node_type_class'])
            group=node_type.parmTemplateGroup();assert type(group) is hou.ParmTemplateGroup
            entries=group.entries()
            row['template_observations']={}
            capture_templates(entries,row['template_observations'],hou,m_namespace['metadata_value'],m_namespace['bounded_strings'])
            assert not row['template_observations']['metadata_truncated']
            assert row['template_observations']['templates']==prior_metadata[index]['templates']
            templates={}
            def collect(values,depth=0):
                assert type(values) is tuple and depth<=8
                for template in values:
                    assert len(templates)<512
                    name=template.name();assert name not in templates
                    templates[name]=template
                    if type(template) is hou.FolderParmTemplate: collect(template.parmTemplates(),depth+1)
            collect(entries)
            row['toggle_defaults']=[]
            for name,template in templates.items():
                if type(template) is hou.ToggleParmTemplate:
                    item={'name':name};row['toggle_defaults'].append(item)
                    actual=template.defaultValue();item.update(type=type(actual).__name__,value=safe_value(actual))
                    assert type(actual) is bool
            defaults=verb.parms();row['defaults']={}
            configuration_value(defaults,row['defaults'],hou,safe_value)
            requested=configurations[index]
            row['requested_configuration']=requested
            row['request_domain']={}
            validate_request(requested,templates,plan['menu_choices'][index],hou,row['request_domain'])
            retained_verbs.append((verb,templates,row))
        # Configure and read back before execution.
        for index,(verb,templates,row) in enumerate(retained_verbs):
            row['stage']='configure'
            returned=verb.setParms(configurations[index]);row['configure_return']=safe_value(returned)
            row['configure_return_type']=type(returned).__name__;assert returned is None
            actual=verb.parms();row['actual_configuration']={}
            configuration_value(actual,row['actual_configuration'],hou,safe_value)
            check_configuration(actual,configurations[index],templates,hou)
            row['configuration_verified']=True;row['stage']='configured'
        setup['stage']='owned_sop_geometry'
        geometry=hou.Geometry();geometries.append(geometry)
        setup['geometry_type']=type(geometry).__name__;assert type(geometry) is hou.Geometry
        setup['stage']='sop_execute';result['fixture_execution_attempts']+=1
        sop_return=retained_verbs[0][0].execute(geometry,[])
        setup['sop_return_type']=type(sop_return).__name__;setup['sop_return']=safe_value(sop_return)
        assert sop_return is None
        setup['stage']='sop_result_bounds'
        setup['sop_grid']={}
        grid=setup['sop_grid']
        prims=geometry.prims();grid['primitive_container_type']=type(prims).__name__
        if type(prims) is tuple: grid.update(primitive_count=len(prims),primitive_types=[type(x).__name__ for x in prims[:4]])
        assert type(prims) is tuple and len(prims)==1 and type(prims[0]) is hou.VDB
        vdb=prims[0]
        for name in ('activeVoxelCount','voxelSize','vdbType'):
            value=getattr(vdb,name)();item={};grid[name]=item
            if name=='vdbType': item.update(type=type(value).__name__,value=safe_value(value))
            else: configuration_value(value,item,hou,safe_value)
            if name=='activeVoxelCount': assert type(value) is int and value==0
            elif name=='voxelSize': assert type(value) is hou.Vector3 and all(value[i]==1.0 for i in range(3))
            else: assert type(value) is hou.EnumValue and value==hou.vdbType.Float
        name=vdb.stringAttribValue('name');grid['name']=safe_value(name)
        assert type(name) is str and name=='density'
        names=geometry.intrinsicNames();grid['intrinsic_names_type']=type(names).__name__
        if type(names) is tuple: grid.update(intrinsic_names_count=len(names),intrinsic_names_prefix=[safe_value(x) for x in names[:64]])
        assert type(names) is tuple and len(names)<=512 and all(type(x) is str and len(x)<=256 for x in names) and 'memoryusage' in names
        memory=geometry.intrinsicValue('memoryusage');grid['memoryusage']=safe_value(memory)
        assert type(memory) is int and 0<memory<=1024*1024
        volume_geometry=hou.Geometry();geometries.append(volume_geometry)
        assert type(volume_geometry) is hou.Geometry
        volume=volume_geometry.createVolume(2,3,4,hou.BoundingBox(0,0,0,2,3,4))
        result['volume_receiver_type']=type(volume).__name__;assert type(volume) is hou.Volume
        for owner,receiver in [('Volume',volume),('VDB',vdb)]:
            for method,args in [('resolution',()),('posToIndex',((0.5,0.5,0.5),)),('posToIndex',((1.25,-0.25,2.75),))]:
                row={'identity':'hou.'+owner+'.'+method,'arguments':args,'stage':'call','passed':False}
                result['observations'].append(row)
                value=getattr(receiver,method)(*args)
                row.update(container=type(value).__name__,stage='observed')
                if type(value) is tuple: row.update(count=len(value),items=[safe_value(x) for x in value[:4]],element_kinds=[type(x).__name__ for x in value[:4]],truncated=len(value)>4)
                assert type(value) is tuple and len(value)==3 and all(type(x) is int for x in value)
                if method=='resolution':
                    if owner=='Volume': assert value==(2,3,4)
                    else: assert all(0<=x<=16 for x in value)
                row.update(passed=True,stage='completed')
        result['finite_expected_contract_passed']=len(result['observations'])==6 and all(x['passed'] for x in result['observations'])
        assert result['finite_expected_contract_passed']
    except BaseException as error:
        primary=error;result['fatal_type']=type(error).__name__;traceback.print_exc()
    finally:
        for index,geometry in reversed(list(enumerate(geometries))):
            entry={'kind':'owned_geometry_clear','index':index,'completed':False};result['cleanup']['attempts'].append(entry)
            try:
                value=geometry.clear();entry.update(returned_type=type(value).__name__,returned=safe_value(value));assert value is None
                for name in ('points','prims'):
                    actual=getattr(geometry,name)();entry[name+'_type']=type(actual).__name__
                    if type(actual) is tuple: entry[name+'_count']=len(actual)
                    assert type(actual) is tuple and len(actual)==0
                entry['completed']=True
            except BaseException as error: entry['error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['scene_preserved']=before_scene is not None and tuple(hou.node('/obj').children())==before_scene
        except BaseException as error: result['scene_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['contexts_preserved']=before_contexts is not None and tuple(sorted(pdg.GraphContext.names()))==before_contexts
        except BaseException as error: result['contexts_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        result['cleanup']['completed']=not cleanup_errors and len(geometries)==2
        result['cleanup_error_types']=[type(x).__name__ for x in cleanup_errors]
        result['complete']=primary is None and result.get('finite_expected_contract_passed',False) and result['cleanup']['completed'] and result.get('scene_preserved',False) and result.get('contexts_preserved',False)
        signal.alarm(0);(root/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if primary is not None: raise primary
    if cleanup_errors: raise cleanup_errors[0]
    assert result['complete']
if __name__=='__main__': main()
