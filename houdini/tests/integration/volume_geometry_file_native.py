"""Inspect one self-produced dense Volume geometry file."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':2,'target_owners_expected':2}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned Volume file inspection deadline exceeded')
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
        def invoke(geo,name,argument):
            identity='hou.Geometry.'+name;row={'historical_identity':identity,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
            method=getattr(geo,name);assert method.__func__ is vars(hou.Geometry)[name]
            value=method(argument);row['return']=describe(value);row['stage']='return_captured';return row,value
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
        source_points=capture(setup,'source_points',source_geo.points);assert type(source_points)is tuple and len(source_points)==1 and type(source_points[0])is hou.Point
        def state(geo,expected_prim,expected_point,record):
            actual=primitive(geo,record);assert type(actual)is hou.Volume and actual==expected_prim
            assert all(record[k]['value']==1 for k in ('points','primitives','vertices'))
            assert capture(record,'resolution',actual.resolution)==(2,2,2)
            box=capture(record,'bounds',actual.boundingBox);assert type(box)is hou.BoundingBox
            low=vector(record,'bounds_min',box.minvec);high=vector(record,'bounds_max',box.maxvec)
            assert valid_vector(low)and valid_vector(high)and(low,high)==((-1.,-1.,-1.),(1.,1.,1.))
            points=capture(record,'points_collection',geo.points);assert type(points)is tuple and len(points)==1 and points[0]==expected_point and type(points[0])is hou.Point
            position=vector(record,'origin',points[0].position);assert valid_vector(position)and position==(0.,0.,0.)
            storage=capture(record,'storage',actual.storageType);enum(record,'storage',storage);assert storage==hou.volumeStorageType.Float
            data=capture(record,'all_values',actual.allVoxels);assert type(data)is tuple and data==values and all(type(x)is float for x in data)
            record['passed']=True
        result['source_before']={};state(source_geo,volume,source_points[0],result['source_before'])
        destination=capture(setup,'destination_geometry',hou.Geometry);geometries.append(destination);assert type(destination)is hou.Geometry
        result['destination_before']={};assert counts(destination,result['destination_before'])and all(result['destination_before'][k]['value']==0 for k in ('points','primitives','vertices'))
        path=root/'owned-volume.geo';assert root.is_dir()and path.parent==root and not path.exists()and not path.is_symlink()
        result['file']={'path':str(path),'cap_bytes':1048576,'mutations':0,'save_calls':0,'load_calls':0}
        try:
            result['file']['save_calls']=1;row,returned=invoke(source_geo,'saveToFile',str(path));assert returned is None;row['stage']='passed'
            import stat
            status=path.lstat();result['file'].update(bytes=status.st_size,regular=stat.S_ISREG(status.st_mode),symlink=path.is_symlink())
            assert stat.S_ISREG(status.st_mode)and not path.is_symlink()and 0<status.st_size<=1048576
            identity=(status.st_dev,status.st_ino,status.st_mode,status.st_size,status.st_mtime_ns,status.st_ctime_ns)
            result['file']['identity']=list(identity)
            payload=path.read_bytes();assert len(payload)==status.st_size;result['file']['sha256']=hashlib.sha256(payload).hexdigest()
            def unchanged_file(stage):
                observed=path.lstat();record={'regular':stat.S_ISREG(observed.st_mode),'symlink':stat.S_ISLNK(observed.st_mode),'identity':[observed.st_dev,observed.st_ino,observed.st_mode,observed.st_size,observed.st_mtime_ns,observed.st_ctime_ns]};result['file'][stage]=record
                assert record['regular']and not record['symlink']and tuple(record['identity'])==identity
                raw=path.read_bytes();record.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),unchanged=raw==payload)
                assert record['bytes']==len(payload)and record['unchanged'];record['passed']=True
            # Exact writer bytes retained; partial schema capture is explicitly qualified.
            result['file']['json_parse_attempted']=True
            try:
                decoded=json.loads(payload)
            except (ValueError,UnicodeError,RecursionError) as error:
                result['file'].update(json_parsed=False,json_error_type=type(error).__name__,json_capture_complete=False,json_capture_status='unfamiliar_or_unparseable_json')
            else:
                result['file'].update(json_parsed=True,json_root_type=type(decoded).__name__,json_capture_complete=True,json_capture_status='complete')
                entries=[];nodes=0;result['file']['json_structure']=entries
                def bounded_string(value):
                    truncated=len(value)>1024
                    if truncated:result['file'].update(json_capture_complete=False,json_capture_status='string_or_key_truncated')
                    return {'value':value[:1024],'length':len(value),'truncated':truncated}
                def inspect(value,route=(),depth=0,key=None):
                    nonlocal nodes
                    item={'path_ordinals':list(route),'type':type(value).__name__,'depth':depth}
                    if key is not None:item['dictionary_key']=bounded_string(key)
                    if nodes>=16384 or depth>32:
                        item['boundary']='node_budget'if nodes>=16384 else'depth_budget';entries.append(item);result['file'].update(json_capture_complete=False,json_capture_status=item['boundary']);return False
                    nodes+=1;result['file']['json_nodes']=nodes;entries.append(item)
                    if type(value)is str:item.update(bounded_string(value))
                    elif type(value)in (int,float,bool,type(None)):item['value']=value
                    elif type(value)in (list,dict):
                        item['length']=len(value)
                        children=enumerate(value)if type(value)is list else enumerate(value.items())
                        for index,child in children:
                            child_key=None
                            if type(value)is dict:child_key,child=child
                            if not inspect(child,route+(index,),depth+1,child_key):return False
                    return True
                inspect(decoded)
            unchanged_file('before_load')
            result['file']['load_calls']=1;row,returned=invoke(destination,'loadFromFile',str(path));assert returned is None;row['stage']='passed'
            unchanged_file('after_load')
            result['destination_after']={};loaded=primitive(destination,result['destination_after']);assert type(loaded)is hou.Volume
            points=capture(setup,'destination_points',destination.points);assert type(points)is tuple and len(points)==1 and type(points[0])is hou.Point
            state(destination,loaded,points[0],result['destination_after'])
            result['file']['bytes_preserved_after_load']=path.read_bytes()==payload;assert result['file']['bytes_preserved_after_load']
            for owner in owners.values():owner['gate_passed']=bool(owner['calls'])and all(events[i]['stage']=='passed'for i in owner['calls'])
            assert len(events)==2 and all(owner['gate_passed']for owner in owners.values())
            result['route_status']='exact_unmodified_float_geo_roundtrip_passed'
        finally:
            result['source_after']={};state(source_geo,volume,source_points[0],result['source_after'])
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
    if not result['complete']:raise RuntimeError('Volume geometry file inspection failed: '+str(primary))
main()
