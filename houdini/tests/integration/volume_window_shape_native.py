"""Six finite volume window and shape read contracts."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':6}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned volume window/shape deadline exceeded')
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
        result['enum_constant_binding']={'smoke_cvar_equal':hou.volumeVisualization.Smoke==_hou.cvar.volumeVisualization_Smoke,'public_enum':isinstance(hou.volumeVisualization.Smoke,hou.EnumValue)};assert all(result['enum_constant_binding'].values())
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(value=value[:128],length=len(value),truncated=len(value)>128)
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:64]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        baseline=(0.,1.,2.,3.,4.,5.,6.,7.,8.,9.,10.,11.,12.,13.,14.,15.,16.,17.,18.,19.,20.,21.,22.,23.)
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        fixture={};result['fixture']=fixture
        def vector(record,key,getter):
            record[key+'_readback']={'stage':'value_attempt','components':[]};observed=record[key+'_readback']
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
            except Exception as error:
                observed['error_type']=type(error).__name__;return None
        def valid_vector(components):
            return type(components)is tuple and len(components)==3 and all(type(x)is float and math.isfinite(x)for x in components)
        def state(record,expected_window,expected_scale):
            record['topology']={}
            for name,getter in [('points',geo.pointCount),('primitives',geo.primCount),('vertices',geo.vertexCount)]:
                count=capture(record['topology'],name,getter);assert type(count)is int and count==1
            owner=capture(record,'owner',volume.geometry);prims=capture(record,'primitive_collection',geo.prims);points=capture(record,'point_collection',geo.points)
            record['geometry_wrapper_equal']=owner==geo;record['original_point_preserved']=type(points)is tuple and len(points)==1 and points[0]==original
            assert type(owner)is hou.Geometry and type(prims)is tuple and len(prims)==1 and prims[0]==volume and record['original_point_preserved']
            position=vector(record,'origin',original.position);assert valid_vector(position)and position==(0.,0.,0.)
            resolution=capture(record,'resolution',volume.resolution);assert type(resolution)is tuple and resolution==(2,3,4)and all(type(x)is int for x in resolution)
            data=capture(record,'values',volume.allVoxels);assert type(data)is tuple and len(data)==24 and all(type(x)is float and math.isfinite(x)for x in data)and data==baseline
            box=capture(record,'bounds',volume.boundingBox);assert type(box)is hou.BoundingBox
            lo=vector(record,'minimum',box.minvec);hi=vector(record,'maximum',box.maxvec)
            assert valid_vector(lo)and valid_vector(hi)and(lo,hi)==((-1.,-1.,-1.),(1.,1.,1.))
            present=capture(record,'has_window',volume.hasWindow);scale=vector(record,'window_scale',volume.windowVoxelScale)
            assert type(present)is bool and present is expected_window and valid_vector(scale)and scale==expected_scale
            record['stage']='passed'
        def invoke(name,arguments=(),case='shape'):
            identity='hou.Volume.'+name;row={'historical_identity':identity,'case':case,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
            value=getattr(volume,name)(*arguments);row['return']=describe(value);row['stage']='return_captured';return row,value
        def window_size(case,expected):
            row,value=invoke('dataWindowSize',case=case)
            # Reuse the already-captured native return; vector attaches each scalar incrementally.
            components=vector(row,'vector',lambda:value);assert valid_vector(components)and components==expected;row['stage']='passed'
        geo=capture(fixture,'geometry',hou.Geometry);geometries.append(geo);assert type(geo)is hou.Geometry
        volume=capture(fixture,'volume',lambda:geo.createVolume(2,3,4));assert type(volume)is hou.Volume
        write=capture(fixture,'write',lambda:volume.setAllVoxels(list(baseline)));assert write is None
        points=capture(fixture,'initial_points',geo.points);assert type(points)is tuple and len(points)==1 and type(points[0])is hou.Point;original=points[0]
        fixture['before']={};state(fixture['before'],False,(1.,1.,1.));window_size('default',(2.,3.,4.))
        fixture['metadata']={};metadata=fixture['metadata']
        border=capture(metadata,'border',lambda:volume.intrinsicValue('volumebordertype'))
        visual=capture(metadata,'visualization',lambda:volume.intrinsicValue('volumevisualmode'))
        assert type(border)is str and border=='streak'
        # Retain independent visualization metadata without inventing an intrinsic encoding.
        assert type(visual)in (int,str)and(type(visual)is not str or len(visual)<=64)
        row,value=invoke('isSDF');assert type(value)is bool and value is False;row['stage']='passed'
        row,value=invoke('isHeightField');assert type(value)is bool and value is False;row['stage']='passed'
        for name in ('taperX','taperY'):
            row,value=invoke(name);assert type(value)is float and math.isfinite(value)and value==1.;row['stage']='passed'
        row,value=invoke('visualization');assert isinstance(value,hou.EnumValue)and value.name.__func__ is vars(hou.EnumValue)['name']and value.__eq__.__func__ is vars(hou.EnumValue)['__eq__']
        name=capture(row,'name',value.name);row['smoke_equal']=value==hou.volumeVisualization.Smoke
        assert type(name)is str and name=='Smoke'and row['smoke_equal'];row['stage']='passed'
        setter=capture(fixture,'set_window_scale',lambda:volume.setWindowVoxelScale((0.5,2.,3.)));assert setter is None
        fixture['scaled']={};state(fixture['scaled'],True,(0.5,2.,3.));window_size('scaled',(1.,6.,12.))
        clear=capture(fixture,'clear_window',volume.clearWindow);assert clear is None
        fixture['restored']={};state(fixture['restored'],False,(1.,1.,1.));window_size('restored',(2.,3.,4.))
        assert len(events)==8 and len(owners)==6 and all(event['stage']=='passed'for event in events)
        for owner in owners.values():
            assert len(owner['calls'])==(3 if owner['historical_identity']=='hou.Volume.dataWindowSize'else 1);owner.update(gate_passed=True,stage='passed')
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
    if not result['complete']:raise RuntimeError('Finite volume window/shape failed: '+str(primary))
main()
