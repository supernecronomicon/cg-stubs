"""Four integer dense Volume extrema owners on one public verb fixture."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':4}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned integer dense Volume extrema deadline exceeded')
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
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:32]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='sopNodeTypeCategory');module_actual=hou.sopNodeTypeCategory;module_native=_hou.sopNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='sopNodeTypeCategory'};result['source_bindings']['hou.sopNodeTypeCategory']=module_checks;assert all(module_checks.values())
        category=capture(setup,'category',hou.sopNodeTypeCategory);assert isinstance(category,hou.NodeTypeCategory)and category.nodeType.__func__ is vars(hou.NodeTypeCategory)['nodeType']
        result.update(route_status='not_started',integer_producer_established=False,annotation_defect_proved=False,producer_executions=0)
        helper_namespace={'math':math}
        for filename,names in [('geometry_attribute_buffer_native.py',('safe_value',)),('nanovdb_buffer_native_v4.py',('configuration_value','validate_request','check_configuration'))]:
            path=Path(plan['parameter_helpers'][filename]['path']);assert sha(path)==plan['parameter_helpers'][filename]['sha256'];tree=ast.parse(path.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in names];assert len(functions)==len(names);exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),helper_namespace)
        configuration_value=helper_namespace['configuration_value'];safe_value=helper_namespace['safe_value'];validate_request=helper_namespace['validate_request'];check_configuration=helper_namespace['check_configuration']
        def enum(record,key,value):
            assert isinstance(value,hou.EnumValue)and value.name.__func__ is vars(hou.EnumValue)['name'];name=capture(record,key+'_name',value.name);assert type(name)is str and len(name)<=64;return name
        def vector(record,key,getter):
            observed={'stage':'value_attempt','components':[]};record[key+'_readback']=observed
            try:
                value=capture(record,key,getter);observed['stage']='type_captured'
                if type(value)is not hou.Vector3:return None
                length=capture(record,key+'_length',lambda:len(value));observed['stage']='length_captured'
                if type(length)is not int or length!=3:return None
                parts=[]
                for index in range(3):
                    slot={'index':index,'stage':'component_attempt'};observed['components'].append(slot)
                    component=value[index];slot['observation']=describe(component);slot['stage']='captured';parts.append(component)
                components=tuple(parts);record[key+'_components']=describe(components);observed['stage']='captured';return components
            except Exception as error:observed['error_type']=type(error).__name__;return None
        def valid_vector(parts):return type(parts)is tuple and len(parts)==3 and all(type(x)is float and math.isfinite(x)for x in parts)
        node_type=capture(setup,'volume_type',lambda:category.nodeType('volume'));assert isinstance(node_type,hou.NodeType)
        group=capture(setup,'template_group',node_type.parmTemplateGroup);assert isinstance(group,hou.ParmTemplateGroup)and group.entries.__func__ is vars(hou.ParmTemplateGroup)['entries'];templates={};total=0
        setup['template_observations']={}
        def flatten(entries,record,depth=0):
            nonlocal total
            record.update(returned_entries=describe(entries),depth=depth)
            assert type(entries)is tuple and len(entries)<=512 and depth<=8;record['items']=[]
            for template in entries:
                row={'class':type(template).__name__,'stage':'name'};record['items'].append(row)
                total+=1;assert total<=512 and isinstance(template,hou.ParmTemplate);name=capture(row,'name',template.name);assert type(name)is str and len(name)<=256;templates[name]=template
                if isinstance(template,hou.FolderParmTemplate):
                    children=capture(row,'children_container',template.parmTemplates);row['children']={};flatten(children,row['children'],depth+1)
                row['stage']='passed'
        entries=capture(setup,'template_entries',group.entries);flatten(entries,setup['template_observations']);setup['template_count']=total
        request={'type':1,'components':1,'rank':0,'uniformsamples':0,'divs':(2,2,2),'size':(2.,2.,2.),'t':(0.,0.,0.),'initialval':(3.,3.,3.)}
        config={'requested':request};result['verb_configuration']=config
        verb=capture(config,'verb',lambda:category.nodeVerb('volume'));assert isinstance(verb,hou.SopVerb)and verb.execute.__func__ is vars(hou.SopVerb)['execute']and verb.setParms.__func__ is vars(hou.OpVerb)['setParms']and verb.parms.__func__ is vars(hou.OpVerb)['parms']
        config['baseline']={};configuration_value(verb.parms(),config['baseline'],hou,safe_value)
        config['integer_request_validation']=[]
        for name,expected,components in [('components',1,1),('divs',(2,2,2),3)]:
            row={'name':name,'requested':describe(expected),'stage':'template'};config['integer_request_validation'].append(row);template=templates[name];row['template_class']=type(template).__name__;assert type(template)is hou.IntParmTemplate
            observed=capture(row,'component_count',template.numComponents);assert type(observed)is int and observed==components
            parts=(expected,)if type(expected)is int else expected;assert len(parts)==components and all(type(x)is int and 1<=x<=2 for x in parts)
            row['stage']='passed'
        config['request_validation']={};validate_request({k:v for k,v in request.items()if k not in('components','divs')},templates,{'type':'int','rank':'scalar','uniformsamples':'nonsquare'},hou,config['request_validation'])
        assert capture(config,'set_return',lambda:verb.setParms(request))is None
        actual=verb.parms();config['readback']={};configuration_value(actual,config['readback'],hou,safe_value);check_configuration(actual,request,templates,hou)
        geo=capture(setup,'geometry',hou.Geometry);geometries.append(geo);assert type(geo)is hou.Geometry and geo.primCount()==geo.pointCount()==geo.vertexCount()==0
        result['producer_executions']=1;assert capture(setup,'producer_return',lambda:verb.execute(geo,[]))is None
        prims=capture(setup,'primitives',geo.prims);assert type(prims)is tuple and len(prims)==1 and type(prims[0])is hou.Volume;volume=prims[0]
        points=capture(setup,'points',geo.points);assert type(points)is tuple and len(points)==1 and type(points[0])is hou.Point;point=points[0]
        def state(record):
            owner=capture(record,'owner',volume.geometry);prims=capture(record,'primitive_collection',geo.prims);points=capture(record,'point_collection',geo.points)
            assert isinstance(owner,hou.Geometry)and type(prims)is tuple and prims==(volume,)and points==(point,)
            record['geometry_wrapper_equal']=owner==geo
            for key,getter in [('points_count',geo.pointCount),('primitives_count',geo.primCount),('vertices_count',geo.vertexCount)]:assert capture(record,key,getter)==1
            position=vector(record,'origin',point.position);assert valid_vector(position)and position==(0.,0.,0.)
            storage=capture(record,'storage',volume.storageType);assert enum(record,'storage',storage)=='Int'and storage==hou.volumeStorageType.Int and hou.volumeStorageType.Int==_hou.cvar.volumeStorageType_Int;record['public_storage_binding']=True
            assert capture(record,'channels',volume.channelCount)==1
            resolution=capture(record,'resolution',volume.resolution);assert type(resolution)is tuple and resolution==(2,2,2)and all(type(x)is int for x in resolution)
            box=capture(record,'bounds',volume.boundingBox);assert type(box)is hou.BoundingBox
            lo=vector(record,'minimum',box.minvec);hi=vector(record,'maximum',box.maxvec);assert valid_vector(lo)and valid_vector(hi)and lo==(-1.,-1.,-1.)and hi==(1.,1.,1.)
            record['voxel_value_preservation']='not_observed_float_only_allVoxels_refuses_Int_storage'
            record['stage']='passed'
        result['before']={};state(result['before']);result['integer_producer_established']=True
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        try:
            for name in plan['target_methods']:
                method=getattr(volume,name);assert method.__func__ is vars(hou.Volume)[name];identity='hou.Volume.'+name
                for mode in('default','explicit_channel_zero'):
                    row={'historical_identity':identity,'mode':mode,'expected_type':'int','expected_value':3,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
                    try:value=method()if mode=='default'else method(channel=0)
                    except Exception as error:row.update(stage='refusal_captured',error_type=type(error).__name__)
                    else:
                        row['return']=describe(value);row['stage']='return_captured'
                        if type(value)is int and value==3:row['stage']='passed'
        finally:
            result['after']={};state(result['after']);actual=verb.parms();config['post_execution_readback']={};configuration_value(actual,config['post_execution_readback'],hou,safe_value);check_configuration(actual,request,templates,hou);config['configuration_preserved']=True
        for owner in owners.values():owner['gate_passed']=len(owner['calls'])==2 and all(events[i]['stage']=='passed'for i in owner['calls'])
        assert len(events)==8 and len(owners)==4 and all(owner['gate_passed']for owner in owners.values())
        result['route_status']='integer_dense_volume_extrema_fixture_passed'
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
    if not result['complete']:raise RuntimeError('Integer dense Volume extrema failed: '+str(primary))
main()
