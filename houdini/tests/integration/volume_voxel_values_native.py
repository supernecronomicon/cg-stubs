"""Five public scalar volume creation and voxel data owners on two detached fixtures."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':6,'target_owners_expected':5}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry transfer deadline exceeded')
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
            elif type(value)is str:item.update(value=value[:128],length=len(value))
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:16]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        values=(-3.,-2.75,-2.5,-2.25,-2.,-1.75,-1.5,-1.25,-1.,-.75,-.5,-.25,0.,.25,.5,.75,1.,1.25,1.5,1.75,2.,2.25,2.5,2.75)
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        def event(identity,mode):
            row={'historical_identity':identity,'mode':mode,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row);return row
        def returned(row,value):row['return']=describe(value);row['stage']='return_captured'
        bounds=capture(setup,'bounding_box',lambda:hou.BoundingBox(-1.,-3.,-6.,1.,3.,6.));assert isinstance(bounds,hou.BoundingBox)
        fixtures=[];result['fixtures']=fixtures
        def shape(geo,volume,row,minimum,maximum):
            owner=capture(row,'owner',volume.geometry);prims=capture(row,'primitive_collection',geo.prims);resolution=capture(row,'resolution',volume.resolution)
            box=capture(row,'bounds',volume.boundingBox);assert isinstance(box,hou.BoundingBox)
            lo=capture(row,'minimum',lambda:tuple(box.minvec()));hi=capture(row,'maximum',lambda:tuple(box.maxvec()))
            row['geometry_wrapper_equal']=owner==geo
            assert isinstance(owner,hou.Geometry)and type(prims)is tuple and len(prims)==1 and prims[0]==volume
            assert type(resolution)is tuple and resolution==(2,3,4)and all(type(x)is int for x in resolution)
            assert lo==minimum and hi==maximum and all(type(x)is float for x in lo+hi)
        for mode in ('default','explicit'):
            item={'mode':mode,'setup':{}};fixtures.append(item);sr=item['setup'];geo=capture(sr,'geometry',hou.Geometry);geometries.append(geo);assert isinstance(geo,hou.Geometry)
            row=event('hou.Geometry.createVolume',mode);volume=geo.createVolume(2,3,4)if mode=='default'else geo.createVolume(2,3,4,bounds);returned(row,volume);assert type(volume)is hou.Volume
            minimum=(-1.,-1.,-1.)if mode=='default'else(-1.,-3.,-6.);maximum=(1.,1.,1.)if mode=='default'else(1.,3.,6.)
            row['shape']={};shape(geo,volume,row['shape'],minimum,maximum);row['stage']='passed';item.update(geometry_index=len(geometries)-1);item['before']={};shape(geo,volume,item['before'],minimum,maximum)
            if mode=='explicit':selected_geo,selected_volume=geo,volume
            else:default_geo,default_volume=geo,volume
        row=event('hou.Volume.setAllVoxels','literal_24_float_values');value=selected_volume.setAllVoxels(list(values));returned(row,value);assert value is None;row['stage']='passed'
        row=event('hou.Volume.allVoxels','after_write');value=selected_volume.allVoxels();returned(row,value);row['observed_values']=list(value)if type(value)is tuple else None
        assert type(value)is tuple and len(value)==24 and all(type(x)is float for x in value)and value==values
        row['indexed_observations']=[]
        for z in range(4):
            for y in range(3):
                for x in range(2):
                    item={'index':(x,y,z),'expected':values[x+2*y+6*z]};row['indexed_observations'].append(item);actual=capture(item,'voxel',lambda:selected_volume.voxel((x,y,z)));assert type(actual)is float and actual==item['expected']
        row['stage']='passed'
        row=event('hou.Volume.allVoxelsAsString','after_write');value=selected_volume.allVoxelsAsString();returned(row,value);assert type(value)is bytes
        row.update(byte_length=len(value),bytes_sha256=hashlib.sha256(value).hexdigest(),expected_bytes_sha256=hashlib.sha256(struct.pack('=24f',*values)).hexdigest())
        assert len(value)==96 and value==struct.pack('=24f',*values);row['stage']='passed'
        row=event('hou.Volume.voxelSize','explicit_bounds');value=selected_volume.voxelSize();returned(row,value);assert type(value)is hou.Vector3
        components=capture(row,'components',lambda:tuple(value));assert components==(1.,2.,3.)and all(type(x)is float for x in components);row['stage']='passed'
        result['explicit_after']={};shape(selected_geo,selected_volume,result['explicit_after'],(-1.,-3.,-6.),(1.,3.,6.))
        result['default_after']={};shape(default_geo,default_volume,result['default_after'],(-1.,-1.,-1.),(1.,1.,1.))
        result['input_bounds_after']={};minimum=capture(result['input_bounds_after'],'minimum',lambda:tuple(bounds.minvec()));maximum=capture(result['input_bounds_after'],'maximum',lambda:tuple(bounds.maxvec()));assert minimum==(-1.,-3.,-6.)and maximum==(1.,3.,6.)
        assert len(events)==6 and len(owners)==5 and all(owner['calls']for owner in owners.values())
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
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
    if not result['complete']:raise RuntimeError('Finite geometry transfer failed: '+str(primary))
main()
