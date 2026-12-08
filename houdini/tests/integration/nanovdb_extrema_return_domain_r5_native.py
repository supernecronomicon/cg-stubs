"""Integer and Float NanoVDB extrema from independently validated nonempty VDBs."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':2}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;owned=[];owned_ids=set();primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned NanoVDB extrema deadline exceeded')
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
            if class_name=='Geometry' and name=='addAttrib':
                module=sys.modules.get('houpythonportion.Geometry');provider=Path(plan['delegate_provider']['path']);compiled=compile(provider.read_text(),str(provider),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize)
                factory=next(x for x in compiled.co_consts if type(x)is types.CodeType and x.co_name=='_addAttribDelegate');delegate=next(x for x in factory.co_consts if type(x)is types.CodeType and x.co_name=='addAttrib')
                checks={'exact_function':type(actual)is types.FunctionType,'module_loaded':type(module)is types.ModuleType,'provider':module is not None and Path(module.__file__).resolve()==provider and sha(provider)==plan['delegate_provider']['sha256'],'globals_are_delegate_module':module is not None and actual.__globals__ is vars(module),'hou_binding':actual.__globals__.get('hou')is hou,'defaults':type(actual.__defaults__)is tuple and len(actual.__defaults__)==2 and all(type(x)is bool and x is False for x in actual.__defaults__)and actual.__kwdefaults__ is None,'source_code':snapshot(actual.__code__)==snapshot(delegate),'freevars':actual.__code__.co_freevars==('orig_method',),'closure':type(actual.__closure__)is tuple and len(actual.__closure__)==1 and type(actual.__closure__[0])is types.CellType}
                result['source_bindings']['Geometry.addAttrib.delegate']=checks;assert all(checks.values()),'addAttrib delegate'
                actual=actual.__closure__[0].cell_contents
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
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='copNodeTypeCategory');module_actual=hou.copNodeTypeCategory;module_native=_hou.copNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='copNodeTypeCategory'};result['source_bindings']['hou.copNodeTypeCategory']=module_checks;assert all(module_checks.values())

        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='sopNodeTypeCategory');module_actual=hou.sopNodeTypeCategory;module_native=_hou.sopNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='sopNodeTypeCategory'};result['source_bindings']['hou.sopNodeTypeCategory']=module_checks;assert all(module_checks.values())


        sop=hou.sopNodeTypeCategory();cop=hou.copNodeTypeCategory();assert type(sop)is type(cop)is hou.OpNodeTypeCategory
        result.update(producer_executions=0,owned_handles=[],fixtures=[],target_invocations=[])
        def register(value,alias):
            if id(value)not in owned_ids:
                owned_ids.add(id(value));owned.append(value);result['owned_handles'].append({'index':len(owned)-1,'type':type(value).__name__,'first_alias':alias})
            return value
        helper_namespace={'math':math}
        for filename,names in [('geometry_attribute_buffer_native.py',('safe_value',)),('nanovdb_buffer_native_v4.py',('configuration_value','validate_request','check_configuration'))]:
            path=Path(plan['parameter_helpers'][filename]['path']);assert sha(path)==plan['parameter_helpers'][filename]['sha256'];tree=ast.parse(path.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in names];assert len(functions)==len(names);exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),helper_namespace)
        configuration_value=helper_namespace['configuration_value'];safe_value=helper_namespace['safe_value'];validate_request=helper_namespace['validate_request'];check_configuration=helper_namespace['check_configuration']
        setup['producer_templates']=[];templates_by_kind={}
        for category,verb_name,verb_kind in [(sop,'convertvdb','SopVerb'),(cop,'geotolayer::2.0','CopVerb')]:
            row={'name':verb_name,'templates':[]};setup['producer_templates'].append(row)
            node_type=capture(row,'node_type',lambda:category.nodeType(verb_name));assert isinstance(node_type,hou.NodeType)
            group=capture(row,'template_group',node_type.parmTemplateGroup);assert type(group)is hou.ParmTemplateGroup
            templates={}
            def flatten(entries,depth=0):
                assert type(entries)is tuple and len(entries)<=64 and depth<=8
                for template in entries:
                    observed={'class':type(template).__name__,'stage':'template'};row['templates'].append(observed);assert len(row['templates'])<=512 and isinstance(template,hou.ParmTemplate)
                    name=capture(observed,'name',template.name);assert type(name)is str and len(name)<=256 and name not in templates;templates[name]=template
                    if type(template)is hou.FolderParmTemplate:
                        children=capture(observed,'children',template.parmTemplates);flatten(children,depth+1)
                    observed['stage']='passed'
            entries=capture(row,'entries',group.entries);flatten(entries);templates_by_kind[verb_kind]=templates;row['stage']='passed'
        def config(verb,request,record):
            assert type(verb)in(hou.SopVerb,hou.CopVerb);templates=templates_by_kind[type(verb).__name__]
            actual=verb.parms();configuration_value(actual,record,hou,safe_value);check_configuration(actual,request,templates,hou);return record
        def vector(record,key,getter):
            observed={'stage':'getter','components':[]};record[key]=observed
            try:
                value=getter();observed['returned']=describe(value);assert type(value)is hou.Vector3
                for index in range(3):
                    item={'index':index,'stage':'component_getter'};observed['components'].append(item)
                    component=value[index];item['returned']=describe(component);item['stage']='captured'
                parts=tuple(item['returned'].get('value')for item in observed['components'])
                assert all(type(x)is float and math.isfinite(x)and abs(x)<=32 for x in parts);observed['stage']='passed';return parts
            except Exception as error:observed['error_type']=type(error).__name__;return None
        def enum(record,key,getter,namespace,name):
            value=capture(record,key,getter);assert type(value)is hou.EnumValue and value.name.__func__ is vars(hou.EnumValue)['name']
            observed=capture(record,key+'_name',value.name);record[key+'_public_binding']=observed==name and value==getattr(namespace,name)and value==getattr(_hou.cvar,namespace.__name__+'_'+name)
            assert type(observed)is str and record[key+'_public_binding'];return observed
        def geometry(geo,record,expected_primitive,retained=None):
            for name in('pointCount','primCount','vertexCount'):
                value=capture(record,name,getattr(geo,name));assert type(value)is int and 0<=value<=16
            prims=capture(record,'primitive_collection',geo.prims);points=capture(record,'point_collection',geo.points)
            assert type(prims)is tuple and len(prims)==1 and type(prims[0])is expected_primitive and type(points)is tuple and len(points)==1 and type(points[0])is hou.Point
            prim=prims[0];record['primitive_type']=type(prim).__name__
            owner=capture(record,'reported_geometry',prim.geometry);record['reported_geometry_same_wrapper']=owner is geo;assert type(owner)is hou.Geometry
            if retained is not None:record['retained_primitive_member']=retained in prims;assert record['retained_primitive_member']
            name=capture(record,'name',lambda:prim.stringAttribValue('name'));assert type(name)is str and name=='density'
            position=vector(record,'position',points[0].position);assert position is not None;record['position_components']=position;return prim
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=result['target_invocations']
        for kind,values,vdb_token,output_index,expected_type in[
            ('Float',(-4.5,-3.5,-2.5,-1.5,1.5,2.5,3.5,4.5),'float',6,'float'),
            ('Int32',(-4.,-3.,-2.,-1.,1.,2.,3.,4.),'int',5,'int')]:
            fixture={'kind':kind,'literal_source_values':values,'stage':'source_geometry'};result['fixtures'].append(fixture)
            source=register(hou.Geometry(),kind+':source');assert type(source)is hou.Geometry
            volume=source.createVolume(2,2,2);assert type(volume)is hou.Volume
            name_attrib=source.addAttrib(hou.attribType.Prim,'name','density');assert type(name_attrib)is hou.Attrib
            fixture['name_assignment']={'stage':'setter_attempt'};assigned=volume.setAttribValue('name','density');fixture['name_assignment']['returned']=describe(assigned);assert assigned is None
            assert volume.setAllVoxels(list(values))is None
            def source_state(record):
                geometry(source,record,hou.Volume,volume);assert record['position_components']==(0.,0.,0.)
                record_resolution=capture(record,'resolution',volume.resolution);assert record_resolution==(2,2,2)
                bounds=capture(record,'bounds',volume.boundingBox);assert type(bounds)is hou.BoundingBox
                low=vector(record,'minimum',bounds.minvec);high=vector(record,'maximum',bounds.maxvec);assert(low,high)==((-1.,-1.,-1.),(1.,1.,1.))
                data=capture(record,'values',volume.allVoxels);assert type(data)is tuple and data==values and all(type(x)is float for x in data)
                return(tuple(record[k]['value']for k in('pointCount','primCount','vertexCount')),record['name']['value'],record['position_components'],record_resolution,low,high,data)
            fixture['source_before']={};source_before=source_state(fixture['source_before'])
            conversion={'conversion':1,'vdbclass':0,'vdbtype':vdb_token,'vdbprecision':'32','prune':False,'flood':False,'activateinsidesdf':False}
            convert=sop.nodeVerb('convertvdb');assert type(convert)is hou.SopVerb
            minimum=capture(fixture,'convert_minimum_inputs',convert.minNumInputs);assert type(minimum)is int and minimum==1
            fixture['convert_request_validation']={};convert_templates=templates_by_kind['SopVerb'];validate_request(conversion,convert_templates,{'conversion':'vdb','vdbclass':'none'},hou,fixture['convert_request_validation'])
            fixture['convert_string_choices']={}
            for key in('vdbtype','vdbprecision'):
                observation={};fixture['convert_string_choices'][key]=observation;template=convert_templates[key]
                tokens=capture(observation,'tokens',template.menuItems);assert type(tokens)is tuple and 0<len(tokens)<=64 and all(type(x)is str and len(x)<=256 for x in tokens)and conversion[key]in tokens
                script=capture(observation,'generator',template.itemGeneratorScript);assert type(script)is str and script==''
            assert convert.setParms(conversion)is None;fixture['convert_configuration_before']={};initial_convert=config(convert,conversion,fixture['convert_configuration_before'])
            destination=register(hou.Geometry(),kind+':vdb');assert type(destination)is hou.Geometry
            fixture['stage']='convert_execute';result['producer_executions']+=1;assert convert.execute(destination,[source])is None
            expected_values=tuple(int(x)for x in values)if expected_type=='int'else values
            retained_vdb=geometry(destination,fixture.setdefault('vdb_initial_membership',{}),hou.VDB)
            def vdb_state(record):
                geometry(destination,record,hou.VDB,retained_vdb);prim=retained_vdb
                enum(record,'storage',prim.vdbType,hou.vdbType,kind)
                enum(record,'data_type',prim.dataType,hou.vdbData,'Int'if expected_type=='int'else'Float')
                active=capture(record,'active_voxels',prim.activeVoxelCount);assert type(active)is int and active==8
                resolution=capture(record,'resolution',prim.resolution);assert type(resolution)is tuple and resolution==(2,2,2)
                bounds=capture(record,'bounds',prim.activeVoxelBoundingBox);assert type(bounds)is hou.BoundingBox
                low=vector(record,'minimum',bounds.minvec);high=vector(record,'maximum',bounds.maxvec);assert(low,high)==((0.,0.,0.),(2.,2.,2.))
                data=capture(record,'values',lambda:prim.voxelRange(bounds));assert type(data)is tuple and len(data)==8 and all(type(x).__name__==expected_type for x in data)and sorted(data)==sorted(expected_values)
                intrinsic_names=capture(record,'intrinsic_names',prim.intrinsicNames);assert type(intrinsic_names)is tuple and len(intrinsic_names)<=512 and all(type(x)is str and len(x)<=256 for x in intrinsic_names);record['intrinsic_names_full']=intrinsic_names;record['background_advertised']='background'in intrinsic_names;assert record['background_advertised']
                background=capture(record,'background',lambda:prim.intrinsicValue('background'));assert type(background)in(int,float)and math.isfinite(background)and min(expected_values)<=background<=max(expected_values)
                return(tuple(record[k]['value']for k in('pointCount','primCount','vertexCount')),record['name']['value'],record['position_components'],record['storage_name']['value'],record['data_type_name']['value'],active,resolution,low,high,tuple(sorted(data)),record['background'])
            fixture['vdb_before']={};vdb_before=vdb_state(fixture['vdb_before'])
            layer_request={'numprims':[{'primitive#':'density','outtype#':output_index,'optional#':False}],'densifyvdb':False,'setprecision':True,'precision':2}
            layer=cop.nodeVerb('geotolayer::2.0');assert type(layer)is hou.CopVerb
            minimum=capture(fixture,'layer_minimum_inputs',layer.minNumInputs);assert type(minimum)is int and minimum==0
            fixture['layer_request_validation']={};validate_request(layer_request,templates_by_kind['CopVerb'],{'outtype#':'intvdb'if kind=='Int32'else'floatvdb','precision':'b32'},hou,fixture['layer_request_validation'])
            assert layer.setParms(layer_request)is None;fixture['layer_configuration_before']={};initial_layer=config(layer,layer_request,fixture['layer_configuration_before'])
            fixture['stage']='layer_execute';result['producer_executions']+=1;outputs=layer.execute({'geometry':destination});fixture['outputs_type']=type(outputs).__name__
            if type(outputs)is not dict:register(outputs,kind+':unexpected');raise TypeError('Expected output dictionary')
            fixture['outputs_count']=len(outputs);fixture['output_aliases']=[]
            for index,(key,value)in enumerate(outputs.items()):
                register(value,kind+':'+str(index))
                if index<8:fixture['output_aliases'].append({'index':index,'key':key if type(key)is str and len(key)<=64 else None,'type':type(value).__name__})
            assert len(outputs)==2 and set(outputs)=={'layer','0'}and all(type(v)is hou.NanoVDB for v in outputs.values());nano=outputs['layer']
            def nano_state(record):
                storage=enum(record,'storage',nano.vdbType,hou.vdbType,kind)
                channels=capture(record,'channels',nano.channelCount);leaves=capture(record,'leaves',nano.leafCount);resolution=capture(record,'resolution',nano.resolution)
                assert type(channels)is int and channels==1 and type(leaves)is int and 0<leaves<=8
                assert type(resolution)is tuple and len(resolution)==3 and all(type(x)is int and 0<x<=16 for x in resolution)and math.prod(resolution)<=4096
                voxel_size=vector(record,'voxel_size',nano.voxelSize);assert voxel_size==(1.,1.,1.)
                record['residency']={}
                for name in('onCPU','onGPU'):
                    value=capture(record['residency'],name,getattr(nano,name));assert type(value)is bool
                record['raw']={'stage':'getter'};raw=nano.rawNanoVDB();record['raw']['type']=type(raw).__name__
                if type(raw)is bytes:record['raw'].update(length=len(raw),sha256=hashlib.sha256(raw).hexdigest(),prefix_hex=raw[:16].hex())
                assert type(raw)is bytes and 0<len(raw)<=1024*1024;record['raw']['stage']='passed'
                return(storage,channels,leaves,resolution,voxel_size,raw)
            fixture['nano_before']={};nano_before=nano_state(fixture['nano_before'])
            try:
                for name in plan['target_methods']:
                    method=getattr(nano,name);assert method.__func__ is vars(hou.NanoVDB)[name];identity='hou.NanoVDB.'+name;expected=min(expected_values)if name=='computeMin'else max(expected_values)
                    for mode in('default','explicit_channel_zero'):
                        row={'historical_identity':identity,'fixture_kind':kind,'mode':mode,'expected_type':expected_type,'expected_value':expected,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
                        try:returned=method()if mode=='default'else method(channel=0)
                        except Exception as error:row.update(stage='refusal_captured',error_type=type(error).__name__)
                        else:row.update(stage='return_captured',returned=describe(returned))
            finally:
                checks=[]
                for key,getter in [('nano_after',nano_state),('vdb_after',vdb_state),('source_after',source_state)]:
                    fixture[key]={}
                    try:
                        state=getter(fixture[key]);expected={'nano_after':nano_before,'vdb_after':vdb_before,'source_after':source_before}[key];fixture[key+'_preserved']=state==expected;checks.append(fixture[key+'_preserved'])
                    except BaseException as error:fixture[key+'_error_type']=type(error).__name__;checks.append(False)
                for key,verb,request,initial in [('convert_configuration_after',convert,conversion,initial_convert),('layer_configuration_after',layer,layer_request,initial_layer)]:
                    fixture[key]={}
                    try:fixture[key+'_preserved']=config(verb,request,fixture[key])==initial;checks.append(fixture[key+'_preserved'])
                    except BaseException as error:fixture[key+'_error_type']=type(error).__name__;checks.append(False)
                assert len(checks)==5 and all(checks)
            fixture['stage']='passed'
        for row in events:
            if row['stage']=='return_captured'and row['returned']=={'type':row['expected_type'],'value':row['expected_value']}:row['stage']='passed'
        for owner in owners.values():owner['gate_passed']=len(owner['calls'])==4 and all(events[i]['stage']=='passed'for i in owner['calls'])
        assert len(events)==8 and len(owners)==2 and all(owner['gate_passed']for owner in owners.values())
        assert not result['forbidden_process_attempts'];result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['handles']=[]
        for index,handle in enumerate(owned):
            row={'index':index,'type':type(handle).__name__,'stage':'close_attempt'};result['cleanup']['handles'].append(row)
            try:
                cls=type(handle)
                if cls in(hou.DetachedAttrib,hou.ImageLayer,hou.NanoVDB):
                    assert handle.close.__func__ is vars(cls)['close'];returned=handle.close()
                elif cls is hou.Geometry:
                    assert handle.clear.__func__ is vars(hou.Geometry)['clear'];returned=handle.clear();row['remaining_points']=len(handle.points());row['remaining_primitives']=len(handle.prims());assert row['remaining_points']==row['remaining_primitives']==0
                else:raise TypeError('Cannot close unsupported producer output type')
                row['returned']=describe(returned);assert returned is None;row['stage']='passed'
            except BaseException as error:row['error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_scene is not None:
            try:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_handles=len(owned),owned_close_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('NanoVDB extrema fixture failed: '+str(primary))
main()
