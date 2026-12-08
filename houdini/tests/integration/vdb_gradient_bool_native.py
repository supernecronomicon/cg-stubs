"""Three finite gradient/Boolean observations across two VDB owners."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':3,'target_owners_expected':2}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned VDB gradient/Boolean reads deadline exceeded')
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
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def invoke(vdb,name,arguments=(),case='range'):
            identity='hou.VDB.'+name;row={'historical_identity':identity,'case':case,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
            method=getattr(vdb,name);assert method.__func__ is vars(hou.VDB)[name]
            value=method(*arguments);row['return']=describe(value);row['stage']='return_captured';return row,value
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='sopNodeTypeCategory');module_actual=hou.sopNodeTypeCategory;module_native=_hou.sopNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='sopNodeTypeCategory'};result['source_bindings']['hou.sopNodeTypeCategory']=module_checks;assert all(module_checks.values())
        category=capture(setup,'category',hou.sopNodeTypeCategory);assert isinstance(category,hou.NodeTypeCategory)and category.nodeType.__func__ is vars(hou.NodeTypeCategory)['nodeType']
        result.update(route_status='not_started',annotation_defect_proved=False,producer_executions=0)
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
        values=(10.75, 11.25, 11.75, 12.25, 11.75, 12.25, 12.75, 13.25, 12.75, 13.25, 13.75, 14.25, 13.75, 14.25, 14.75, 15.25, 12.75, 13.25, 13.75, 14.25, 13.75, 14.25, 14.75, 15.25, 14.75, 15.25, 15.75, 16.25, 15.75, 16.25, 16.75, 17.25, 14.75, 15.25, 15.75, 16.25, 15.75, 16.25, 16.75, 17.25, 16.75, 17.25, 17.75, 18.25, 17.75, 18.25, 18.75, 19.25, 16.75, 17.25, 17.75, 18.25, 17.75, 18.25, 18.75, 19.25, 18.75, 19.25, 19.75, 20.25, 19.75, 20.25, 20.75, 21.25)
        source_geo=capture(setup,'source_geometry',hou.Geometry);geometries.append(source_geo);assert type(source_geo)is hou.Geometry
        volume=capture(setup,'source_volume',lambda:source_geo.createVolume(4,4,4));assert type(volume)is hou.Volume
        assert capture(setup,'source_write',lambda:volume.setAllVoxels(list(values)))is None
        source_points=capture(setup,'original_points',source_geo.points);assert type(source_points)is tuple and len(source_points)==1 and type(source_points[0])is hou.Point;source_point=source_points[0]
        def source_state(record):
            assert primitive(source_geo,record)==volume
            assert capture(record,'resolution',volume.resolution)==(4,4,4)
            box=capture(record,'bounds',volume.boundingBox);assert type(box)is hou.BoundingBox
            low=vector(record,'bounds_min',box.minvec);high=vector(record,'bounds_max',box.maxvec)
            assert valid_vector(low)and valid_vector(high)and(low,high)==((-1.,-1.,-1.),(1.,1.,1.))
            points=capture(record,'points_collection',source_geo.points);assert type(points)is tuple and len(points)==1 and points[0]==source_point
            position=vector(record,'origin',source_point.position);assert valid_vector(position)and position==(0.,0.,0.)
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
            requests=[{'conversion':1,'vdbclass':0,'vdbtype':storage,'vdbprecision':'32','prune':False,'flood':False,'activateinsidesdf':False}for storage in ('float','bool')]
            destinations=[];verbs=[];result['verb_configurations']=[]
            for index,request in enumerate(requests):
                record={'index':index,'requested':request};result['verb_configurations'].append(record)
                verb=capture(record,'verb',lambda:category.nodeVerb('convertvdb'))
                if verb is None:result['route_status']='convertvdb_verb_unavailable';return
                assert isinstance(verb,hou.SopVerb)and verb.execute.__func__ is vars(hou.SopVerb)['execute']and verb.setParms.__func__ is vars(hou.OpVerb)['setParms']and verb.parms.__func__ is vars(hou.OpVerb)['parms'];verbs.append(verb)
                baseline=verb.parms();record['baseline']={};configuration_value(baseline,record['baseline'],hou,safe_value)
                record['request_validation']={};validate_request(request,templates,{'conversion':'vdb','vdbclass':'none'},hou,record['request_validation'])
                for key in ('vdbtype','vdbprecision'):
                    tokens=capture(record,key+'_tokens',templates[key].menuItems);assert type(tokens)is tuple and len(tokens)<=64 and all(type(x)is str and len(x)<=256 for x in tokens)and request[key]in tokens
                    script_record={'observation_started':True};record[key+'_menu_generator_metadata']=script_record;script=templates[key].itemGeneratorScript();script_record['type']=type(script).__name__
                    if type(script)is str:script_record.update(length=len(script),sha256=hashlib.sha256(script.encode()).hexdigest(),present=bool(script))
                    assert type(script)is str and len(script)==0
                assert capture(record,'set_return',lambda:verb.setParms(request))is None
                actual=verb.parms();record['readback']={};configuration_value(actual,record['readback'],hou,safe_value);check_configuration(actual,request,templates,hou);configured.append((verb,request,record))
                geometry=capture(record,'destination',hou.Geometry);geometries.append(geometry);assert type(geometry)is hou.Geometry;empty={};record['empty']=empty;assert counts(geometry,empty)and empty['primitives']['value']==0;destinations.append(geometry)
            retained_templates.update(templates)
            assert len(verbs)==len(destinations)==len(configured)==plan['producer_execute_cap']==2
            result['executions']=[];retained_vdbs=[]
            for index,storage_name in enumerate(('Float','Boolean')):
                first={'operation':'float_to_'+storage_name.lower()+'_vdb','destination_index':index};result['executions'].append(first);result['producer_executions']+=1
                assert capture(first,'return',lambda index=index:verbs[index].execute(destinations[index],[source_geo]))is None
                vdb=primitive(destinations[index],first)
                if type(vdb)is not hou.VDB:result['route_status']='destination_not_one_vdb';return
                original_points=capture(first,'original_points',destinations[index].points);assert type(original_points)is tuple and len(original_points)==1 and type(original_points[0])is hou.Point
                retained_vdbs.append((vdb,original_points,first,storage_name))
            def vdb_state(index,record,case):
                vdb,original_points,first,storage_name=retained_vdbs[index];geometry=destinations[index]
                assert primitive(geometry,record)==vdb
                points=capture(record,'points_collection',geometry.points);assert type(points)is tuple and points==original_points
                position=vector(record,'origin',original_points[0].position);assert valid_vector(position)and all(abs(x)<=16 for x in position)
                if case=='after_reads':assert position==tuple(x['value']for x in first['before_reads']['origin_components']['items'])
                row={};record['storage']=row;dtype=capture(row,'return',vdb.dataType);name=enum(row,'enum',dtype)
                row['public_storage_binding']=getattr(hou.vdbData,storage_name)==getattr(_hou.cvar,'vdbData_'+storage_name)
                assert isinstance(dtype,hou.EnumValue)and dtype.__eq__.__func__ is vars(hou.EnumValue)['__eq__']and name==storage_name and row['public_storage_binding']and dtype==getattr(hou.vdbData,storage_name);row['stage']='passed'
                row={};record['active_count']=row;count=capture(row,'return',vdb.activeVoxelCount);assert type(count)is int and count==plan['active_voxels_cap']==64;row['stage']='passed'
                resolution=capture(record,'resolution',vdb.resolution);assert type(resolution)is tuple and resolution==(4,4,4)and all(type(x)is int for x in resolution)
                row={};record['active_bounds']=row;box=capture(row,'return',vdb.activeVoxelBoundingBox);assert type(box)is hou.BoundingBox
                low=vector(row,'minimum',box.minvec);high=vector(row,'maximum',box.maxvec)
                assert valid_vector(low)and valid_vector(high)and(low,high)==((0.,0.,0.),(4.,4.,4.));row['stage']='passed'
                record['stage']='passed';return box
            boxes=[]
            for index,(_,_,first,_)in enumerate(retained_vdbs):
                first['before_reads']={};boxes.append(vdb_state(index,first['before_reads'],'before_reads'))
            float_vdb=retained_vdbs[0][0];bool_vdb=retained_vdbs[1][0];gradient_rows=[]
            for position in ((0.,0.,0.),(.125,-.125,.125)):
                row,value=invoke(float_vdb,'gradient',(position,),case=str(position));row.update(argument=list(position),direction_expected=[1.,2.,4.],direction_only=True,direction_tolerance={'relative':2**-20,'absolute':0.0})
                parts=vector(row,'vector',lambda value=value:value);gradient_rows.append((row,parts))
            for row,parts in gradient_rows:
                assert valid_vector(parts)and parts[0]>0 and math.isclose(parts[1],2*parts[0],rel_tol=2**-20,abs_tol=0.0)and math.isclose(parts[2],4*parts[0],rel_tol=2**-20,abs_tol=0.0);row['stage']='passed'
            row,value=invoke(bool_vdb,'voxelRangeAsBool',(boxes[1],));row.update(expected_length=64,expected_all_true=True,conversion_truth_semantics='predeclared finite hypothesis, not explicit documented promise')
            assert type(value)is tuple and len(value)==64 and all(type(x)is bool and x is True for x in value);row['stage']='passed'
            for index,(_,_,first,_)in enumerate(retained_vdbs):
                first['after_reads']={};vdb_state(index,first['after_reads'],'after_reads')
            result['route_status']='gradient_boolean_vdb_read_fixture_passed'
            assert len(events)==3
            for owner in owners.values():
                expected_calls=2 if owner['historical_identity']=='hou.VDB.gradient'else 1
                owner['gate_passed']=len(owner['calls'])==expected_calls and all(events[i]['stage']=='passed'for i in owner['calls'])
            assert all(owner['gate_passed']for owner in owners.values())
        try:candidate()
        finally:
            result['source_after']={};source_state(result['source_after'])
            for verb,request,record in configured:
                actual=verb.parms();record['post_execution_readback']={};configuration_value(actual,record['post_execution_readback'],hou,safe_value);check_configuration(actual,request,retained_templates,hou);record['configuration_preserved']=True
        assert result['route_status']=='gradient_boolean_vdb_read_fixture_passed'and len(events)==3 and all(owner['gate_passed']for owner in owners.values())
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
    if not result['complete']:raise RuntimeError('VDB gradient/Boolean read validation failed: '+str(primary))
main()
