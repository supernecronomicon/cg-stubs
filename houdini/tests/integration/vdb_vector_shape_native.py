"""Thirteen finite vector VDB value/shape observations across ten owners."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':13,'target_owners_expected':10}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned vector VDB reads deadline exceeded')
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
        values=(-4.,-3.,-2.,-1.,1.,2.,3.,4.)
        source_geo=capture(setup,'source_geometry',hou.Geometry);geometries.append(source_geo);assert type(source_geo)is hou.Geometry
        volume=capture(setup,'source_volume',lambda:source_geo.createVolume(2,2,2));assert type(volume)is hou.Volume
        assert capture(setup,'source_write',lambda:volume.setAllVoxels(list(values)))is None
        source_points=capture(setup,'original_points',source_geo.points);assert type(source_points)is tuple and len(source_points)==1 and type(source_points[0])is hou.Point;source_point=source_points[0]
        def source_state(record):
            assert primitive(source_geo,record)==volume
            assert capture(record,'resolution',volume.resolution)==(2,2,2)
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
            requests=[{'conversion':1,'vdbclass':0,'vdbtype':'vec3f','vdbprecision':'32','prune':False,'flood':False,'activateinsidesdf':False}]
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
            assert len(verbs)==len(destinations)==len(configured)==1
            result['executions']=[]
            first={};result['executions'].append(first);first['operation']='float_to_vector_vdb';result['producer_executions']+=1
            assert capture(first,'return',lambda:verbs[0].execute(destinations[0],[source_geo]))is None
            vdb=primitive(destinations[0],first)
            if type(vdb)is not hou.VDB:result['route_status']='intermediate_not_one_vdb';return
            assert type(vdb)is hou.VDB
            original_points=capture(first,'original_points',destinations[0].points);assert type(original_points)is tuple and len(original_points)==1 and type(original_points[0])is hou.Point
            def vdb_state(record,case):
                assert primitive(destinations[0],record)==vdb
                points=capture(record,'points_collection',destinations[0].points);assert type(points)is tuple and points==original_points
                position=vector(record,'origin',original_points[0].position);assert valid_vector(position)and all(abs(x)<=16 for x in position)
                if case=='after_reads':assert position==tuple(x['value']for x in first['before_reads']['origin_components']['items'])
                row={};record['storage']=row;dtype=capture(row,'return',vdb.dataType);name=enum(row,'enum',dtype);row['vector3_binding']=hou.vdbData.Vector3==_hou.cvar.vdbData_Vector3
                assert isinstance(dtype,hou.EnumValue)and dtype.__eq__.__func__ is vars(hou.EnumValue)['__eq__']and name=='Vector3'and row['vector3_binding']and dtype==hou.vdbData.Vector3;row['stage']='passed'
                row={};record['active_count']=row;count=capture(row,'return',vdb.activeVoxelCount);assert type(count)is int and count==8;row['stage']='passed'
                resolution=capture(record,'resolution',vdb.resolution);assert type(resolution)is tuple and resolution==(2,2,2)and all(type(x)is int for x in resolution)
                row={};record['active_bounds']=row;box=capture(row,'return',vdb.activeVoxelBoundingBox);assert type(box)is hou.BoundingBox
                low=vector(row,'minimum',box.minvec);high=vector(row,'maximum',box.maxvec)
                assert valid_vector(low)and valid_vector(high)and(low,high)==((0.,0.,0.),(2.,2.,2.));row['stage']='passed'
                record['stage']='passed';return box
            first['before_reads']={};box=vdb_state(first['before_reads'],'before_reads')
            def visualization(case):
                row,value=invoke(vdb,'visualization',case=case);name=enum(row,'enum',value)
                row['public_enum_binding']=name in plan['volume_visualization_names']and getattr(hou.volumeVisualization,name)==getattr(_hou.cvar,'volumeVisualization_'+name)
                assert row['public_enum_binding']and value==getattr(hou.volumeVisualization,name);row['stage']='passed';return value,name
            original_visual,original_visual_name=visualization('initial')
            expected=(-4.,-3.,-2.,-1.,1.,2.,3.,4.)
            row,returned=invoke(vdb,'voxelRangeAsVector3',(box,));assert type(returned)is tuple and len(returned)==8
            row['range_vectors']=[];components=[]
            for index,value in enumerate(returned):
                slot={'index':index};row['range_vectors'].append(slot);parts=vector(slot,'vector',lambda value=value:value);components.append(parts)
            assert all(valid_vector(parts)for parts in components)and sorted(components)==[(v,v,v)for v in expected];row['stage']='passed'
            sample_rows=[]
            for centre,scalar in [((-0.5,-0.5,-0.5),-4.),((0.5,0.5,0.5),4.)]:
                row,value=invoke(vdb,'samplev',(centre,),case=str(centre));row.update(argument=list(centre),expected=[scalar]*3)
                parts=vector(row,'vector',lambda value=value:value);sample_rows.append((row,parts,scalar))
            for row,parts,scalar in sample_rows:
                assert valid_vector(parts)and parts==(scalar,scalar,scalar);row['stage']='passed'
            for name in ('isEmpty','isHeightField','isSDF'):
                row,value=invoke(vdb,name);row['expected']=False;assert type(value)is bool and value is False;row['stage']='passed'
            row,value=invoke(vdb,'taper');row['expected']=1.;assert type(value)is float and value==1.;row['stage']='passed'
            row,value=invoke(vdb,'transform');assert type(value)is hou.Matrix3 and value.asTuple.__func__ is vars(hou.Matrix3)['asTuple']
            parts=capture(row,'matrix_tuple',value.asTuple);row['expected']=[1.,0.,0.,0.,1.,0.,0.,0.,1.]
            assert type(parts)is tuple and len(parts)==9 and all(type(x)is float and math.isfinite(x)for x in parts)and parts==(1.,0.,0.,0.,1.,0.,0.,0.,1.);row['stage']='passed'
            row,value=invoke(vdb,'vdbType');name=enum(row,'enum',value);row['public_enum_binding']=hou.vdbType.Vec3f==_hou.cvar.vdbType_Vec3f
            assert row['public_enum_binding']and name=='Vec3f'and value==hou.vdbType.Vec3f;row['stage']='passed'
            for index in (0,-1):
                row,value=invoke(vdb,'vertex',(index,),case=str(index));row['index']=index
                assert type(value)is hou.Vertex and value.prim.__func__ is vars(hou.Vertex)['prim']and value.point.__func__ is vars(hou.Vertex)['point']
                point=capture(row,'point',value.point);prim=capture(row,'primitive',value.prim)
                row['point_membership']=type(point)is hou.Point and point==original_points[0];row['primitive_membership']=type(prim)is hou.VDB and prim==vdb
                assert row['point_membership']and row['primitive_membership'];row['stage']='passed'
            final_visual,final_visual_name=visualization('preservation_recheck')
            result['visualization_preserved']=final_visual==original_visual and final_visual_name==original_visual_name;assert result['visualization_preserved']
            first['after_reads']={};vdb_state(first['after_reads'],'after_reads')
            result['route_status']='vector_vdb_values_shape_fixture_passed'
            assert len(events)==13
            for owner in owners.values():owner['gate_passed']=bool(owner['calls'])and all(events[i]['stage']=='passed'for i in owner['calls'])
            assert all(owner['gate_passed']for owner in owners.values())
        try:candidate()
        finally:
            result['source_after']={};source_state(result['source_after'])
            for verb,request,record in configured:
                actual=verb.parms();record['post_execution_readback']={};configuration_value(actual,record['post_execution_readback'],hou,safe_value);check_configuration(actual,request,retained_templates,hou);record['configuration_preserved']=True
        assert result['route_status']=='vector_vdb_values_shape_fixture_passed'and len(events)==13 and all(owner['gate_passed']for owner in owners.values())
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
    if not result['complete']:raise RuntimeError('Vector VDB value/shape validation failed: '+str(primary))
main()
