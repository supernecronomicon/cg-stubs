"""Bounded public detached geometry conversion prerequisite for integer Volume extrema."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_conditional_maximum':8,'target_owners_conditional_maximum':4}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned integer VDB conversion deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
        assert sorted(os.sched_getaffinity(0))==[2,3]
        result['forbidden_process_attempts']=[]
        def no_process(event,args):
            if event in {'subprocess.Popen','os.system','os.fork','os.forkpty','os.posix_spawn','os.exec'}:
                result['forbidden_process_attempts'].append(event);raise RuntimeError('Nested process forbidden')
        sys.addaudithook(no_process)
        import hou,_hou,pdg,_pdg
        for name,module in [('hou',hou),('_hou',_hou),('_pdg',_pdg)]:
            path=Path(module.__file__).resolve();actual={'path':str(path),'sha256':sha(path)};result['actual_providers'][name]=actual;assert actual==plan['providers'][name]
        assert hou.applicationVersion()==(22,0,508);result['runtime_version']=hou.applicationVersionString()
        helper=Path(plan['code_helper']['path']);assert sha(helper)==plan['code_helper']['sha256'];tree=ast.parse(helper.read_text());namespace={'types':types,'struct':struct,'json':json}
        namespace['CODE_FIELDS']=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CODE_FIELDS'for t in n.targets)))
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('code_value','code_snapshot')];assert len(functions)==2;exec(compile(ast.Module(body=functions,type_ignores=[]),str(helper),'exec'),namespace);snapshot=namespace['code_snapshot']
        source=Path(plan['providers']['hou']['path']);reference=compile(source.read_text(),str(source),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize);class_codes={x.co_name:x for x in reference.co_consts if type(x)is types.CodeType}
        for row in plan['binding_methods']:
            name=row['method'];class_name=row['class'];cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(getattr(hou,class_name))[name];native_name=row.get('native_target',class_name+'_'+name);native=getattr(_hou,native_name)
            checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name};result['source_bindings'][class_name+'.'+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(length=len(value),value=value[:1024],truncated=len(value)>1024)
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:256]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='sopNodeTypeCategory');module_actual=hou.sopNodeTypeCategory;module_native=_hou.sopNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='sopNodeTypeCategory'};result['source_bindings']['hou.sopNodeTypeCategory']=module_checks;assert all(module_checks.values())
        category=capture(setup,'category',hou.sopNodeTypeCategory);assert isinstance(category,hou.NodeTypeCategory)and category.nodeType.__func__ is vars(hou.NodeTypeCategory)['nodeType']
        result.update(route_status='not_started',integer_producer_established=False,annotation_defect_proved=False,producer_executions=0,target_invocations=[])
        helper_namespace={'math':math}
        for filename,names in [('geometry_attribute_buffer_native.py',('safe_value',)),('nanovdb_buffer_native_v4.py',('configuration_value','validate_request','check_configuration'))]:
            path=Path(plan['parameter_helpers'][filename]['path']);assert sha(path)==plan['parameter_helpers'][filename]['sha256'];tree=ast.parse(path.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in names];assert len(functions)==len(names);exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),helper_namespace)
        configuration_value=helper_namespace['configuration_value'];safe_value=helper_namespace['safe_value'];validate_request=helper_namespace['validate_request'];check_configuration=helper_namespace['check_configuration']
        def enum(record,key,value):
            assert isinstance(value,hou.EnumValue)and value.name.__func__ is vars(hou.EnumValue)['name'];name=capture(record,key+'_name',value.name);assert type(name)is str and len(name)<=64;return name
        def counts(geo,record):
            for name,getter in [('points',geo.pointCount),('primitives',geo.primCount),('vertices',geo.vertexCount)]:
                value=capture(record,name,getter)
                if type(value)is not int or not 0<=value<=16:return False
            return True
        def primitive(geo,record):
            if not counts(geo,record):return None
            prims=capture(record,'primitive_collection',geo.prims)
            if type(prims)is not tuple or len(prims)!=1:return None
            prim=prims[0];record['primitive_class']=type(prim).__name__;owner=capture(record,'primitive_owner',prim.geometry);record['owner_equal']=owner==geo
            assert isinstance(owner,hou.Geometry);record['retained_geometry_membership']=prim in prims;assert record['retained_geometry_membership'];return prim
        values=(-4.,-3.,-2.,-1.,1.,2.,3.,4.)
        source_geo=capture(setup,'source_geometry',hou.Geometry);geometries.append(source_geo);assert type(source_geo)is hou.Geometry
        volume=capture(setup,'source_volume',lambda:source_geo.createVolume(2,2,2));assert type(volume)is hou.Volume
        assert capture(setup,'source_write',lambda:volume.setAllVoxels(list(values)))is None
        def source_state(record):
            assert primitive(source_geo,record)==volume
            assert capture(record,'resolution',volume.resolution)==(2,2,2)
            box=capture(record,'bounds',volume.boundingBox);assert type(box)is hou.BoundingBox
            assert capture(record,'bounds_min',lambda:tuple(box.minvec()))==(-1.,-1.,-1.)
            assert capture(record,'bounds_max',lambda:tuple(box.maxvec()))==(1.,1.,1.)
            storage=capture(record,'storage',volume.storageType);enum(record,'storage',storage);assert storage==hou.volumeStorageType.Float
            data=capture(record,'all_values',volume.allVoxels);assert type(data)is tuple and data==values and all(type(x)is float for x in data)
            record['passed']=True
        source_before={};result['source_before']=source_before;source_state(source_before)
        configured=[];retained_templates={}
        def candidate():
            assert category.nodeVerb.__func__ is vars(hou.OpNodeTypeCategory)['nodeVerb']
            node_type=capture(setup,'convertvdb_type',lambda:category.nodeType('convertvdb'))
            if node_type is None:result['route_status']='node_type_unavailable';return
            assert isinstance(node_type,hou.NodeType)
            group=capture(setup,'template_group',node_type.parmTemplateGroup);assert isinstance(group,hou.ParmTemplateGroup)and group.entries.__func__ is vars(hou.ParmTemplateGroup)['entries']
            templates={};template_count=0;setup['template_observations']={}
            def flatten(entries,record,depth=0):
                nonlocal template_count
                record['returned_entries']=describe(entries);record['depth']=depth
                assert type(entries)is tuple and len(entries)<=64 and depth<=4
                record['items']=[]
                for template in entries:
                    row={'class':type(template).__name__,'stage':'template'};record['items'].append(row)
                    template_count+=1;assert template_count<=64 and isinstance(template,hou.ParmTemplate)
                    name=capture(row,'name',template.name);assert type(name)is str and len(name)<=256;templates[name]=template
                    if isinstance(template,hou.FolderParmTemplate):
                        children=capture(row,'children_container',template.parmTemplates);row['children']={};flatten(children,row['children'],depth+1)
                    row['stage']='passed'
            entries=capture(setup,'template_entries',group.entries);flatten(entries,setup['template_observations'])
            retained_templates.update(templates)
            requests=[{'conversion':1,'vdbclass':0,'vdbtype':'int','vdbprecision':'32','prune':False,'flood':False,'activateinsidesdf':False},{'conversion':0,'vdbclass':0,'vdbtype':'none','vdbprecision':'none','splitdisjointvolumes':False,'prune':False,'flood':False}]
            destinations=[];verbs=[];result['verb_configurations']=[]
            for index,request in enumerate(requests):
                record={'index':index,'requested':request};result['verb_configurations'].append(record)
                verb=capture(record,'verb',lambda:category.nodeVerb('convertvdb'))
                if verb is None:result['route_status']='convertvdb_verb_unavailable';return
                assert isinstance(verb,hou.SopVerb)and verb.execute.__func__ is vars(hou.SopVerb)['execute']and verb.setParms.__func__ is vars(hou.OpVerb)['setParms']and verb.parms.__func__ is vars(hou.OpVerb)['parms'];verbs.append(verb)
                baseline=verb.parms();record['baseline']={};configuration_value(baseline,record['baseline'],hou,safe_value)
                record['request_validation']={};validate_request(request,templates,{'conversion':'vdb'if index==0 else 'volume','vdbclass':'none'},hou,record['request_validation'])
                for key in ('vdbtype','vdbprecision'):
                    tokens=capture(record,key+'_tokens',templates[key].menuItems);assert type(tokens)is tuple and len(tokens)<=64 and all(type(x)is str and len(x)<=256 for x in tokens)and request[key]in tokens
                    script_record={'observation_started':True};record[key+'_menu_generator_metadata']=script_record;script=templates[key].itemGeneratorScript();script_record['type']=type(script).__name__
                    if type(script)is str:script_record.update(length=len(script),sha256=hashlib.sha256(script.encode()).hexdigest(),present=bool(script))
                    assert type(script)is str and len(script)==0
                assert capture(record,'set_return',lambda:verb.setParms(request))is None
                actual=verb.parms();record['readback']={};configuration_value(actual,record['readback'],hou,safe_value);check_configuration(actual,request,templates,hou);configured.append((verb,request,record))
                geometry=capture(record,'destination',hou.Geometry);geometries.append(geometry);assert type(geometry)is hou.Geometry;empty={};record['empty']=empty;assert counts(geometry,empty)and empty['primitives']['value']==0;destinations.append(geometry)
            retained_templates.update(templates)
            assert len(verbs)==len(destinations)==len(configured)==2
            result['executions']=[]
            first={};result['executions'].append(first);first['operation']='float_to_integer_vdb';result['producer_executions']+=1
            assert capture(first,'return',lambda:verbs[0].execute(destinations[0],[source_geo]))is None
            vdb=primitive(destinations[0],first)
            if type(vdb)is not hou.VDB:result['route_status']='intermediate_not_one_vdb';return
            dtype=capture(first,'data_type',vdb.dataType);enum(first,'data_type',dtype)
            count=capture(first,'active_voxel_count',vdb.activeVoxelCount);resolution=capture(first,'active_region_resolution',vdb.resolution)
            if type(count)is not int or not 0<count<=4096:result['route_status']='active_count_outside_predeclared_bound';return
            if type(resolution)is not tuple or len(resolution)!=3 or not all(type(x)is int and 0<x<=16 for x in resolution)or math.prod(resolution)>4096:result['route_status']='active_extent_outside_predeclared_bound';return
            first['active_region_product']=math.prod(resolution)
            box=capture(first,'active_bounds',vdb.activeVoxelBoundingBox);assert type(box)is hou.BoundingBox
            low=capture(first,'active_min',lambda:tuple(box.minvec()));high=capture(first,'active_max',lambda:tuple(box.maxvec()))
            if not(type(low)is type(high)is tuple and len(low)==len(high)==3 and all(type(x)is float and math.isfinite(x)and abs(x)<=16 for x in low+high)and all(0<high[i]-low[i]<=16 for i in range(3))):result['route_status']='active_bounds_outside_predeclared_bound';return
            if dtype!=hou.vdbData.Int:result['route_status']='intermediate_storage_not_integer';return
            second={};result['executions'].append(second);second['operation']='integer_vdb_to_dense_volume';result['producer_executions']+=1
            assert capture(second,'return',lambda:verbs[1].execute(destinations[1],[destinations[0]]))is None
            dense=primitive(destinations[1],second)
            if type(dense)is not hou.Volume:result['route_status']='dense_not_one_volume';return
            storage=capture(second,'storage',dense.storageType);enum(second,'storage',storage)
            if storage!=hou.volumeStorageType.Int:result['route_status']='dense_storage_not_integer';return
            result['integer_producer_established']=True
            channels=capture(second,'channels',dense.channelCount);resolution=capture(second,'resolution',dense.resolution)
            if type(channels)is not int or channels!=1 or type(resolution)is not tuple or resolution!=(2,2,2)or not all(type(x)is int for x in resolution):result['route_status']='integer_dense_fixture_shape_not_preserved';return
            data=capture(second,'all_values',dense.allVoxels)
            if type(data)is not tuple or len(data)!=8 or not all(type(x)in (float,int)and math.isfinite(x)for x in data)or data!=values:result['route_status']='integer_dense_fixture_values_not_preserved';return
            result['route_status']='integer_dense_fixture_preserved'
            for name in ('computeMin','computeMax','volumeMin','volumeMax'):
                method=getattr(dense,name);assert method.__func__ is vars(hou.Volume)[name];expected=-4 if name.endswith('Min')else 4
                for mode in ('default','channel0'):
                    row={'owner':'hou.Volume.'+name,'mode':mode,'expected':expected};result['target_invocations'].append(row)
                    value=capture(row,'return',lambda:method()if mode=='default'else method(0))
                    assert type(value)in (int,float)and value==expected;row['passed']=True
            result['annotation_defect_proved']=any(row['return']['type']=='int'for row in result['target_invocations'])
        try:candidate()
        finally:
            result['source_after']={};source_state(result['source_after'])
            for verb,request,record in configured:
                actual=verb.parms();record['post_execution_readback']={};configuration_value(actual,record['post_execution_readback'],hou,safe_value);check_configuration(actual,request,retained_templates,hou);record['configuration_preserved']=True
        assert not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['geometries']=[]
        for index,geometry in enumerate(geometries):
            clear={'index':index,'stage':'clear_attempt'};result['cleanup']['geometries'].append(clear)
            try:
                geometry.clear();clear['stage']='post_clear_readback';counts={};clear['observed_counts']=counts
                for key,getter in [('points',geometry.pointCount),('primitives',geometry.primCount),('vertices',geometry.vertexCount)]:
                    clear['stage']='post_clear_'+key;count=getter();counts[key]={'type':type(count).__name__,'value':count if type(count)is int else None};assert type(count)is int and count==0
                clear['stage']='passed'
            except BaseException as error:clear['error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_geometries=len(geometries),owned_geometry_clear_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Integer VDB conversion prerequisite failed: '+str(primary))
main()
