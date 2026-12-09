"""Observe two public binary archive readers with finite owned in-memory fixtures."""
from pathlib import Path
import ast,hashlib,json,math,os,resource,signal,struct,sys,traceback,types
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'historical_native_link_delta':0,'historical_installed_link_delta':0,'target_calls_expected':6,'target_owners_expected':2,'observations':[]}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_dirty=before_environment=None;primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Binary archive reader diagnostic exceeded deadline')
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
            name=row['method'];class_name=row['class']
            if row.get('binding_kind')=='final_builtin':
                actual=vars(hou)[name];native=getattr(_hou,name)
                startup=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='__finishImport')
                registration=any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets) and isinstance(n.value,ast.Attribute) and isinstance(n.value.value,ast.Name) and n.value.value.id=='_hou' and n.value.attr==name for n in ast.walk(startup))
                checks={'exact_final_builtin_identity':actual is native,'builtin_type':type(actual)is types.BuiltinFunctionType,'extension_module':actual.__module__=='_hou','registered_name':actual.__name__==name,'primary_startup_registration':registration}
            else:
                if class_name is None:
                    expected=class_codes[name];actual=vars(hou)[name];native_name=name
                else:
                    cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name)
                    namespace=getattr(hou,class_name)
                    if row.get('singleton'):
                        bound=getattr(namespace,name);actual=vars(type(namespace))[name]
                        assert type(bound)is types.MethodType and bound.__self__ is namespace and bound.__func__ is actual
                    else:actual=vars(namespace)[name]
                    native_name=row.get('native_target',class_name+'_'+name)
                native=getattr(_hou,native_name)
                checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None and (actual.__defaults__ is None or all(type(a)is type(b) for a,b in zip(actual.__defaults__,row['expected_defaults']))),'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name}
            result['source_bindings'][(class_name+'.'if class_name else '')+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()));before_dirty=hou.hipFile.hasUnsavedChanges();before_environment=dict(os.environ);result['hip_dirty_before']=before_dirty
        def builtin_snapshot(value,depth=0):
            for cls,label in [(type(None),'NoneType'),(bool,'bool'),(int,'int'),(float,'float'),(str,'str'),(bytes,'bytes'),(tuple,'tuple'),(list,'list'),(dict,'dict')]:
                if type(value)is cls:break
            else:return {'type':'unsupported_exact_builtin_type'}
            row={'type':label}
            if cls in (type(None),bool):row['value']=value
            elif cls is int:
                row['bit_length']=int.bit_length(value)
                if row['bit_length']<=64:row['value']=value
            elif cls is float:row['hex']=float.hex(value)
            elif cls is str:row.update(length=len(value),value=value[:4096],truncated=len(value)>4096)
            elif cls is bytes:row.update(length=len(value),hex=bytes.hex(value[:4096]),truncated=len(value)>4096)
            else:
                row.update(length=len(value),truncated=len(value)>16)
                if depth>=3:row['depth_limit']=True;return row
                if cls is dict:
                    row['entries']=[]
                    for i,(key,item)in enumerate(dict.items(value)):
                        if i==16:break
                        row['entries'].append({'key':builtin_snapshot(key,depth+1),'value':builtin_snapshot(item,depth+1)})
                else:row['entries']=[builtin_snapshot(item,depth+1)for item in value[:16]]
            return row
        cpio_records=[('entry',bytes((65,0,66))),('entry',bytes((255,90)))]
        index_records={'alpha':bytes((67,0,68)),'beta':bytes((255,89))}
        cpio_expected=tuple(cpio_records)
        index_expected=dict(index_records)
        result['setup_serializer_calls']=0
        result['target_calls']=0
        result['setup']={}
        fixtures={}
        for owner,records in [('hou.saveCPIODataToString',cpio_records),('hou.saveIndexDataToString',index_records)]:
            result['setup_serializer_calls']+=1
            data=getattr(hou,owner.split('.')[-1])(records)
            result['setup'][owner]={'original_return_snapshot':builtin_snapshot(data),'owner_credit':0}
            assert type(data)is bytes and 0<len(data)<=65536
            fixtures[owner]=data
            result['setup'][owner].update({'exact_bytes':True,'length':len(data),'sha256':hashlib.sha256(data).hexdigest(),'hex':data.hex(),'owner_credit':0})
        result['independent_expected_records']={'CPIO':[{'name':n,'value_hex':v.hex()}for n,v in cpio_expected],'index':{k:v.hex()for k,v in index_expected.items()}}
        result['owner_results']=[]
        for owner,serializer,kind,expected in [('hou.loadCPIODataFromString','hou.saveCPIODataToString','tuple',cpio_expected),('hou.loadIndexDataFromString','hou.saveIndexDataToString','dict',index_expected)]:
            rows=[]
            for case,data in [('valid_binary_fixture',fixtures[serializer]),('malformed_empty_bytes',b''),('text_input','not an archive')]:
                before_data=data
                row={'owner':owner,'case':case,'input_type':type(data).__name__}
                result['observations'].append(row)
                rows.append(row)
                result['target_calls']+=1
                try:value=getattr(hou,owner.split('.')[-1])(data)
                except Exception as error:
                    row.update(observed_kind='exception',exception_type=type(error).__name__,exact_TypeError=type(error)is TypeError,exception_text=str(error))
                else:
                    row.update(observed_kind='return',return_type=type(value).__name__)
                    row['original_return_snapshot']=builtin_snapshot(value)
                    if kind=='tuple':
                        shape=type(value)is tuple and all(type(pair)is tuple and len(pair)==2 and type(pair[0])is str and type(pair[1])is bytes for pair in value)
                        row['exact_declared_shape']=shape
                        if shape:row['records']=[{'name':n,'value_hex':v.hex()}for n,v in value]
                    else:
                        shape=type(value)is dict and all(type(k)is str and type(v)is bytes for k,v in value.items())
                        row['exact_declared_shape']=shape
                        if shape:row['records']={k:v.hex()for k,v in value.items()}
                    row['equals_independent_expected']=bool(shape and value==expected)
                    row['exact_empty_container']=bool(shape and len(value)==0)
                row['input_preserved']=type(data)is type(before_data)and data==before_data
                row['owned_setup_records_preserved']=tuple(cpio_records)==cpio_expected and index_records==index_expected
                row['hip_dirty_preserved']=hou.hipFile.hasUnsavedChanges()==before_dirty
            valid,empty,text=rows
            valid_pass=valid['observed_kind']=='return'and valid.get('exact_declared_shape',False)and valid.get('equals_independent_expected',False)
            empty_pass=empty['observed_kind']=='return'and empty.get('exact_empty_container',False)
            text_refused=text['observed_kind']=='exception'and text.get('exact_TypeError',False)and bool(text.get('exception_text'))
            text_empty=text['observed_kind']=='return'and text.get('exact_empty_container',False)
            preserved=all(x['input_preserved']and x['owned_setup_records_preserved']and x['hip_dirty_preserved']for x in rows)
            result['owner_results'].append({'owner':owner,'valid_fixture_passed':valid_pass,'malformed_empty_bytes_passed':empty_pass,'text_exact_TypeError':text_refused,'text_accepted_as_empty':text_empty,'text_outcome_classified':text_refused or text_empty,'input_preserved':preserved,'diagnostic_conclusive':valid_pass and empty_pass and (text_refused or text_empty)and preserved})
        result['all_results_captured']=len(result['observations'])==result['target_calls']==6 and result['setup_serializer_calls']==2
        result['diagnostic_conclusive']=all(x['diagnostic_conclusive']for x in result['owner_results'])
        result['diagnostic_limit']='Two already annotated public binary archive readers, six finite observations and two uncredited in-memory setup serializers. Independently fixed expected duplicate-name order and NUL/binary values test only writer-produced-format compatibility; no independent wire-format compliance or universal parser/malformed-input claim. Original returns/errors captured before shape and support checks. Text is separately classified as exact TypeError or empty-container acceptance; no text refusal or annotation edit is presumed. If actual types conflict with current annotations, preserve the result for separate precision review. No files, assets, nodes, UI, registry, loader or logging mutation. Zero newly typed/precision/inventory credit; full unique denominator remains unknown.'
        assert result['all_results_captured']and not result['forbidden_process_attempts']
        result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        if before_environment is not None:
            result['cleanup']['environment_unchanged']=dict(os.environ)==before_environment
            if not result['cleanup']['environment_unchanged']:errors.append('EnvironmentChanged')
        try:
            if before_dirty is not None:
                result['hip_dirty_after']=hou.hipFile.hasUnsavedChanges();result['hip_dirty_preserved']=result['hip_dirty_after']==before_dirty
                if not result['hip_dirty_preserved']:errors.append('HipDirtyChanged')
        except BaseException as error:errors.append(type(error).__name__)
        if before_scene is not None:
            try:result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:errors.append(type(error).__name__)
        if before_contexts is not None:
            try:result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:errors.append(type(error).__name__)
        try:
            signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        except BaseException as error:errors.append(type(error).__name__)
        result['input_preservation']={}
        for path,digest in plan['input_files'].items():
            item={'expected_sha256':digest,'passed':False};result['input_preservation'][path]=item
            try:item['observed_sha256']=sha(path);item['passed']=item['observed_sha256']==digest
            except BaseException as error:item['error_type']=type(error).__name__
        for label,path,digest in [('exercise',Path(__file__),result['exercise_sha256']),('plan',planfile,result['plan_sha256'])]:
            try:result[label+'_unchanged']=sha(path)==digest
            except BaseException as error:result[label+'_unchanged']=False;result[label+'_custody_error_type']=type(error).__name__
        result['cleanup']['errors']=errors
        result['complete']=bool(result['complete']and not errors and all(x['passed']for x in result['input_preservation'].values())and result.get('exercise_unchanged')and result.get('plan_unchanged')and all(result['cleanup'].get(k,False)for k in ('environment_unchanged','scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored')))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Binary archive reader diagnostic failed: '+str(primary))
main()
