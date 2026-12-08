"""Integer and Float detached attribute extrema on two finite public fixtures."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':8,'target_owners_expected':2}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;owned=[];owned_ids=set();primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned detached attribute extrema deadline exceeded')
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
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='copNodeTypeCategory');module_actual=hou.copNodeTypeCategory;module_native=_hou.copNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='copNodeTypeCategory'};result['source_bindings']['hou.copNodeTypeCategory']=module_checks;assert all(module_checks.values())

        category=capture(setup,'category',hou.copNodeTypeCategory);assert type(category)is hou.OpNodeTypeCategory and category.nodeVerb.__func__ is vars(hou.OpNodeTypeCategory)['nodeVerb']
        result.update(producer_executions=0,owned_handles=[],fixtures=[],target_invocations=[])
        def register(value,alias):
            if id(value)not in owned_ids:
                owned_ids.add(id(value));owned.append(value);result['owned_handles'].append({'index':len(owned)-1,'type':type(value).__name__,'first_alias':alias})
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=result['target_invocations']
        numeric_widths={'Int8':('=b',1),'UInt8':('=B',1),'Int16':('=h',2),'Int32':('=i',4),'Int64':('=q',8),'Float32':('=f',4)}
        def enum_name(record,key,value):
            assert type(value)is hou.EnumValue and value.name.__func__ is vars(hou.EnumValue)['name'];name=capture(record,key+'_name',value.name);assert type(name)is str and len(name)<=64;return name
        for signature,value,expected_kind in [('f1',3.5,'float'),('i',3,'int')]:
            fixture={'signature':signature,'expected_type':expected_kind,'expected_value':value,'stage':'verb'};result['fixtures'].append(fixture)
            verb=capture(fixture,'verb',lambda:category.nodeVerb('attribute'));assert type(verb)is hou.CopVerb and verb.execute.__func__ is vars(hou.CopVerb)['execute']and verb.setParms.__func__ is vars(hou.OpVerb)['setParms']and verb.parms.__func__ is vars(hou.OpVerb)['parms']
            minimum=capture(fixture,'minimum_inputs',verb.minNumInputs);assert type(minimum)is int and minimum==1;fixture['prior_empty_input_discrepancy_retained']=True
            request={'signature':signature,'sizemethod':0,'size':1,signature:value};fixture['request']=request
            assert capture(fixture,'set_return',lambda:verb.setParms(request))is None
            def config(key):
                actual=verb.parms();assert type(actual)is dict;record={};fixture[key]=record
                for name,expected in request.items():
                    found=actual.get(name);record[name]=describe(found);assert type(found)is type(expected)and found==expected
                return record
            initial_config=config('configuration_before');fixture['stage']='producer';result['producer_executions']+=1
            outputs=verb.execute({});fixture['outputs_type']=type(outputs).__name__;assert type(outputs)is dict
            fixture['outputs_count']=len(outputs);fixture['output_aliases']=[]
            for index,(key,output)in enumerate(outputs.items()):
                register(output,signature+':'+str(index));
                if index<8:fixture['output_aliases'].append({'index':index,'key':key if type(key)is str and len(key)<=64 else None,'type':type(output).__name__,'owned_index':next(i for i,x in enumerate(owned)if x is output)})
            assert len(outputs)==2 and set(outputs)=={'attrib','0'}and all(type(output)is hou.DetachedAttrib for output in outputs.values());attribute=outputs['attrib'];fixture['stage']='state_before'
            def state(record):
                for key,getter in [('length',attribute.length),('tuple_size',attribute.tupleSize),('channels',attribute.channelCount)]:
                    observed=capture(record,key,getter);assert type(observed)is int and observed==1
                data=capture(record,'data_type',attribute.dataType);data_name=enum_name(record,'data_type',data);expected_data=hou.attribData.Float if expected_kind=='float'else hou.attribData.Int
                assert data==expected_data and expected_data==(getattr(_hou.cvar,'attribData_Float')if expected_kind=='float'else getattr(_hou.cvar,'attribData_Int'));record['public_data_binding']=True
                numeric=capture(record,'numeric_type',attribute.numericDataType);numeric_name=enum_name(record,'numeric_type',numeric);assert numeric_name in numeric_widths and numeric==getattr(hou.numericData,numeric_name)and numeric==getattr(_hou.cvar,'numericData_'+numeric_name)
                assert numeric_name=='Float32'if expected_kind=='float'else numeric_name!='Float32'
                record['residency']={}
                for name,getter in [('onCPU',attribute.onCPU),('onGPU',attribute.onGPU)]:observed=capture(record['residency'],name,getter);assert type(observed)is bool
                raw=attribute.rawDetachedAttrib();record['raw_type']=type(raw).__name__
                if type(raw)is bytes:record.update(raw_length=len(raw),raw_hex=raw[:8].hex(),raw_sha256=hashlib.sha256(raw).hexdigest(),raw_truncated=len(raw)>8)
                assert type(raw)is bytes;fmt,width=numeric_widths[numeric_name];assert len(raw)==width and width<=8
                decoded=struct.unpack(fmt,raw);record['decoded']=describe(decoded);assert len(decoded)==1 and type(decoded[0]).__name__==expected_kind and decoded[0]==value;record['stage']='passed'
                return (data_name,numeric_name,raw)
            fixture['before']={};before_state=state(fixture['before'])
            try:
                for name in plan['target_methods']:
                    method=getattr(attribute,name);assert method.__func__ is vars(hou.DetachedAttrib)[name];identity='hou.DetachedAttrib.'+name
                    for mode in('default','explicit_channel_zero'):
                        row={'historical_identity':identity,'fixture_signature':signature,'mode':mode,'expected_type':expected_kind,'expected_value':value,'stage':'invocation_attempt'};owners[identity]['calls'].append(len(events));events.append(row)
                        try:returned=method()if mode=='default'else method(channel=0)
                        except Exception as error:row.update(stage='refusal_captured',error_type=type(error).__name__)
                        else:row.update(stage='return_captured',returned=describe(returned))
            finally:
                fixture['after']={};after_errors=[]
                try:
                    after_state=state(fixture['after']);fixture['logical_raw_data_preserved']=before_state==after_state
                except BaseException as error:fixture['after_state_error_type']=type(error).__name__;after_errors.append(error)
                try:fixture['configuration_preserved']=config('configuration_after')==initial_config
                except BaseException as error:fixture['after_configuration_error_type']=type(error).__name__;after_errors.append(error)
                if after_errors:raise after_errors[0]
                assert fixture['logical_raw_data_preserved']and fixture['configuration_preserved']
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
                    assert handle.clear.__func__ is vars(hou.Geometry)['clear'];returned=handle.clear()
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
    if not result['complete']:raise RuntimeError('Detached attribute extrema fixture failed: '+str(primary))
main()
