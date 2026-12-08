"""Finite named-component singleton and null/empty broad pixel controls."""
import array,ast,hashlib,json,math,resource,signal,struct,sys,traceback,types
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
class PrerequisiteUnavailable(RuntimeError):
    pass
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def resolve_container_parent(hou, category, observed):
    """Resolve the fixed SDK example route /img -> img -> Cop2 before asset mutation."""
    parent = hou.node('/img')
    observed['parent_exists'] = parent is not None
    observed['parent_type'] = type(parent).__name__
    assert isinstance(parent, hou.Node)
    parent_category = parent.childTypeCategory()
    observed['parent_category_type'] = type(parent_category).__name__
    assert isinstance(parent_category, hou.NodeTypeCategory)
    name = parent_category.name()
    observed['parent_category_name_type'] = type(name).__name__
    assert type(name) is str and len(name) <= 64
    observed['parent_category_name'] = name
    mapping = parent_category.nodeTypes()
    observed['mapping_type'] = type(mapping).__name__
    assert type(mapping) is dict and len(mapping) <= 4096
    observed['mapping_count'] = len(mapping)
    selected = mapping.get('img')
    observed['selected_exists'] = selected is not None
    observed['selected_type'] = type(selected).__name__
    assert isinstance(selected, hou.NodeType)
    actual_name = selected.name()
    observed['selected_name_type'] = type(actual_name).__name__
    assert type(actual_name) is str and len(actual_name) <= 64
    observed['selected_name'] = actual_name
    assert actual_name == 'img'
    selected_parent = selected.category()
    observed['selected_parent_category_type'] = type(selected_parent).__name__
    assert isinstance(selected_parent, hou.NodeTypeCategory)
    same_parent = selected_parent == parent_category
    observed['selected_parent_comparison_type'] = type(same_parent).__name__
    assert type(same_parent) is bool
    observed['selected_parent_category_matches'] = same_parent
    assert same_parent is True
    child_category = selected.childTypeCategory()
    observed['selected_child_category_type'] = type(child_category).__name__
    assert isinstance(child_category, hou.NodeTypeCategory)
    child_name = child_category.name()
    observed['selected_child_category_name_type'] = type(child_name).__name__
    assert type(child_name) is str and len(child_name) <= 64
    observed['selected_child_category_name'] = child_name
    same_child = child_category == category
    observed['selected_child_comparison_type'] = type(same_child).__name__
    assert type(same_child) is bool
    observed['selected_child_category_matches'] = same_child
    assert same_child is True and child_name == 'Cop2'
    observed['complete'] = True
    return parent

def main():
    root,plan_path=map(Path,sys.argv[1:3]);plan=json.loads(plan_path.read_text())
    result={'complete':False,'exercise_sha256':digest(__file__),'plan_sha256':digest(plan_path),'observations':[],'source_bindings':{},'actual_providers':{},'cleanup':{'attempts':[],'completed':False},'target_calls_expected':7,'target_owners_expected':1,'newly_typed_delta':0,'existing_signature_improvements_claimed':0,'evidence_limit':'Four named-component singleton samples and three omitted/None/empty C-plane controls on one owned built-in1x1 image. Shape only, no independent numerical pixel or interpolation correctness claim; no new owner or typing.'}
    nodes=[];cleanup_errors=[];primary=None;before_scene=before_contexts=before_img=None;parent=None
    def expired(signum,frame):raise TimeoutError('Owned component pixel deadline exceeded')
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
        recipe_pin=plan['parameter_recipe'];recipe_path=Path(recipe_pin['path'])
        assert digest(recipe_path)==recipe_pin['sha256']
        actual=vars(hou.ParmTuple)['set']
        recipe_reference=compile(recipe_path.read_text(),str(recipe_path),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
        expected=next(c for c in recipe_reference.co_consts if type(c) is types.CodeType and c.co_name=='set')
        module=sys.modules.get('houpythonportion.ParmTuple')
        checks={'exact_function':type(actual) is types.FunctionType,'loaded_module':module is not None,'globals_are_provider':module is not None and actual.__globals__ is vars(module),'globals_hou':actual.__globals__.get('hou') is hou,'defaults':actual.__defaults__==(None,True) and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected)}
        if module is not None:
            path=Path(module.__file__).resolve();result['actual_providers']['houpythonportion.ParmTuple']={'path':str(path),'sha256':digest(path)}
            checks['provider']=str(path)==str(recipe_path) and digest(path)==recipe_pin['sha256']
        result['source_bindings']['ParmTuple.set']=checks;assert all(checks.values()),checks
        setup=result['setup']={'stage':'resolve_builtin','route':{}}
        category=hou.cop2NodeTypeCategory();assert isinstance(category,hou.NodeTypeCategory)
        parent=resolve_container_parent(hou,category,setup['route'])
        before_img=tuple(parent.children())
        mapping=category.nodeTypes();setup['mapping_type']=type(mapping).__name__
        if type(mapping) is dict:setup['mapping_count']=len(mapping)
        assert type(mapping) is dict and len(mapping)<=4096
        selected=mapping.get('color');setup['selected_type']=type(selected).__name__
        if selected is None:raise PrerequisiteUnavailable('Exact built-in Color COP unavailable')
        assert isinstance(selected,hou.NodeType) and selected.name()=='color' and selected.category()==category
        container_name='owned_component_'+root.name.rsplit('-',1)[-1][:12]
        container_path='/img/'+container_name
        assert hou.node(container_path) is None
        container=parent.createNode('img',node_name=container_name,run_init_scripts=False,load_contents=False,exact_type_name=True)
        nodes.append((container_path,container))
        setup['container_type']=type(container).__name__
        assert isinstance(container,hou.Node) and container.path()==container_path and container.childTypeCategory()==category
        assert container.children()==()
        node_path=container_path+'/color'
        assert hou.node(node_path) is None
        node=container.createNode('color',node_name='color',run_init_scripts=False,load_contents=False,exact_type_name=True)
        nodes.append((node_path,node));setup['receiver_type']=type(node).__name__
        assert isinstance(node,hou.Cop2Node) and node.path()==node_path and node.type().name()=='color'
        setup['configuration']=[]
        for name,klass,expected in [('overridesize',hou.ToggleParmTemplate,(1,)),('size',hou.IntParmTemplate,(1,1))]:
            row={'name':name,'expected':expected,'stage':'parameter','passed':False};setup['configuration'].append(row)
            parameter=node.parmTuple(name);row['parameter_type']=type(parameter).__name__
            assert type(parameter) is hou.ParmTuple
            template=parameter.parmTemplate();row['template_type']=type(template).__name__
            assert type(template) is klass
            components=template.numComponents();row['components_type']=type(components).__name__;row['components']=safe_value(components)
            assert type(components) is int and components==len(expected)
            actual_name=template.name();row['template_name']=safe_value(actual_name);assert actual_name==name
            row['stage']='set_constant';returned=parameter.set(expected);row['returned']=safe_value(returned);assert returned is None
            row['stage']='constant_readback';actual=parameter.eval();row['container']=type(actual).__name__
            if type(actual) is tuple:row.update(count=len(actual),items=[safe_value(x) for x in actual[:3]],kinds=[type(x).__name__ for x in actual[:3]])
            assert type(actual) is tuple and actual==expected and all(type(x) is int for x in actual)
            row.update(passed=True,stage='completed')
        setup['pre_cook_output_bounds_configured']=True
        setup['stage']='resolution'
        setup['resolution']={}
        dimensions=[]
        for name in ('xRes','yRes'):
            value=getattr(node,name)();setup['resolution'][name]={'kind':type(value).__name__,'value':safe_value(value)}
            assert type(value) is int and value==1;dimensions.append(value)
        setup['stage']='C_plane'
        planes=node.planes();setup['planes_container']=type(planes).__name__
        if type(planes) is tuple:setup.update(planes_count=len(planes),planes_prefix=[safe_value(x) for x in planes[:8]])
        assert type(planes) is tuple and 0<len(planes)<=8 and all(type(x) is str and len(x)<=64 for x in planes) and 'C' in planes
        components=node.components('C');setup['C_components_container']=type(components).__name__
        if type(components) is tuple:setup.update(C_components_count=len(components),C_components_prefix=[safe_value(x) for x in components[:4]])
        assert type(components) is tuple and len(components)==3 and all(type(x) is str and len(x)<=64 for x in components)
        assert components == ('r', 'g', 'b') and 'A' in planes
        alpha_components=node.components('A');setup['A_components_container']=type(alpha_components).__name__
        if type(alpha_components) is tuple:setup.update(A_components_count=len(alpha_components),A_components_prefix=[safe_value(x) for x in alpha_components[:4]])
        assert type(alpha_components) is tuple and alpha_components == ('A',)
        cases=[
            ('red_positional_default', ('C',0.25,0.75,'r'), {}, 1),
            ('green_keyword_default', ('C',0.25,0.75), {'component':'g'}, 1),
            ('blue_positional_false', ('C',0.75,0.25,'b',False), {}, 1),
            ('alpha_keyword_true', ('A',0.25,0.75), {'component':'A','interpolate':True}, 1),
            ('omitted_C_broad', ('C',0.25,0.75), {}, 3),
            ('none_C_broad', ('C',0.25,0.75,None), {}, 3),
            ('empty_C_broad', ('C',0.25,0.75,''), {}, 3),
        ]
        for label,args,kwargs,expected_count in cases:
            row={'identity':'hou.Cop2Node.getPixelByUV','case':label,'arguments':args,'keyword_arguments':kwargs,'expected_count':expected_count,'stage':'call','passed':False};result['observations'].append(row)
            value=node.getPixelByUV(*args,**kwargs);row.update(container=type(value).__name__,stage='observed')
            if type(value) is tuple:row.update(count=len(value),items=[safe_value(x) for x in value[:4]],element_kinds=[type(x).__name__ for x in value[:4]],truncated=len(value)>4)
            assert type(value) is tuple and len(value)==expected_count and all(type(x) is float and math.isfinite(x) for x in value)
            row.update(passed=True,stage='completed')
        result['finite_expected_contract_passed']=len(result['observations'])==7 and all(x['passed'] for x in result['observations'])
        assert result['finite_expected_contract_passed']
    except BaseException as error:
        primary=error;result['fatal_type']=type(error).__name__;traceback.print_exc()
    finally:
        for path,node in reversed(nodes):
            entry={'kind':'owned_node_destroy','path':path,'completed':False};result['cleanup']['attempts'].append(entry)
            try:
                value=node.destroy();entry.update(returned_type=type(value).__name__,returned=safe_value(value));assert value is None
                entry['absent']=hou.node(path) is None;assert entry['absent'];entry['completed']=True
            except BaseException as error:entry['error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['scene_preserved']=before_scene is not None and tuple(hou.node('/obj').children())==before_scene
        except BaseException as error:result['scene_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['image_context_preserved']=before_img is not None and parent is not None and tuple(parent.children())==before_img
        except BaseException as error:result['image_context_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        try:
            result['contexts_preserved']=before_contexts is not None and tuple(sorted(pdg.GraphContext.names()))==before_contexts
        except BaseException as error:result['contexts_preservation_error_type']=type(error).__name__;cleanup_errors.append(error)
        result['cleanup']['completed']=not cleanup_errors and len(nodes)==2
        result['cleanup_error_types']=[type(x).__name__ for x in cleanup_errors]
        result['complete']=primary is None and result.get('finite_expected_contract_passed',False) and result['cleanup']['completed'] and result.get('scene_preserved',False) and result.get('contexts_preserved',False) and result.get('image_context_preserved',False)
        signal.alarm(0);(root/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if primary is not None:raise primary
    if cleanup_errors:raise cleanup_errors[0]
    assert result['complete']
if __name__=='__main__':main()
