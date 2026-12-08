"""Forty direct public parameter-menu metadata storage contracts."""
from pathlib import Path
import math, ast, hashlib, json, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':56,'target_owners_expected':40}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=before_time=before_fps=None;templates=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned menu-template deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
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
                initializer_name=class_name+'_swiginit';initializer=getattr(_hou,initializer_name);valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==initializer_name;result['source_bindings'][initializer_name]={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0,path='$',budget=None):
            if budget is None:budget={'remaining':2048}
            item={'type':type(value).__name__,'path':path,'capture_complete':True}
            if budget['remaining']<=0:
                item.update(capture_complete=False,limit='observation_node_budget');return item
            budget['remaining']-=1
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:
                item.update(value=value[:128],length=len(value))
                if len(value)>128:item.update(capture_complete=False,limit='string_length',truncated=True)
            elif type(value)in (tuple,list,dict):
                item.update(length=len(value),items=[])
                if depth>=4:
                    item.update(capture_complete=False,limit='nested_depth',truncated=True);return item
                if len(value)>256:item.update(capture_complete=False,limit='container_length',truncated=True)
                for index,entry in enumerate(islice(value.items()if type(value)is dict else value,256)):
                    if budget['remaining']<=0:
                        item.update(capture_complete=False,node_budget_exhausted=True,truncated=True);break
                    if type(value)is dict:
                        key,val=entry;parts={'key':describe(key,depth+1,path+'['+str(index)+'].key',budget),'value':describe(val,depth+1,path+'['+str(index)+'].value',budget)};item['items'].append(parts)
                        if not all(x['capture_complete']for x in parts.values()):item['capture_complete']=False
                    else:
                        child=describe(entry,depth+1,path+'['+str(index)+']',budget);item['items'].append(child)
                        if not child['capture_complete']:item['capture_complete']=False
            return item
        def capture(record,key,getter):
            record['stage']=key;value=getter();observation=describe(value);record[key]=observation
            assert observation['capture_complete'],'Incomplete bounded observation; retained result identifies exceeded limit'
            return value
        before_time=capture(setup,'initial_time',hou.time);before_fps=capture(setup,'initial_fps',hou.fps);assert type(before_time)is float and type(before_fps)is float and math.isfinite(before_fps)and before_fps>0.0
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events;cases=[];result['cases']=cases
        def invoke(template,owner,method,label,*args):
            identity='hou.'+owner+'.'+method;row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index']);bound=getattr(template,method)
            checks={'method_type':type(bound)is types.MethodType,'owner_function':bound.__func__ is vars(getattr(hou,owner))[method],'same_receiver':bound.__self__ is template};row['receiver_binding']=checks;assert all(checks.values())
            try:value=bound(*args)
            except BaseException as error:
                row['exception']={'type':type(error).__name__,'module':type(error).__module__};row['outcome']='unexpected_exception';raise
            row['target_return']=describe(value);row['outcome']='return';assert row['target_return']['capture_complete'];return value
        def require(template,owner,method,label,expected,*args):
            value=invoke(template,owner,method,label,*args)
            valid=type(value)is type(expected)and value==expected
            if type(expected)is tuple:valid=valid and all(type(a)is type(b) for a,b in zip(value,expected))
            events[-1]['matches_literal_expected']=valid;assert valid;return value
        for owner in ('IntParmTemplate','MenuParmTemplate','StringParmTemplate'):
            row={'case':owner};cases.append(row);constructor=getattr(hou,owner)
            template=capture(row,'constructor',lambda:constructor('bounded_menu','Bounded menu',('initial',))if owner=='MenuParmTemplate'else constructor('bounded_menu','Bounded menu',1));templates.append(template);assert type(template)is constructor
            for setter,getter,literal in [('setMenuItems','menuItems',('a','b')),('setMenuLabels','menuLabels',('Alpha','Beta')),('setIconNames','iconNames',('MISC_python','MISC_python'))]:
                require(template,owner,setter,'store_'+getter,None,literal);require(template,owner,getter,'literal_'+getter,literal)
            menu_types=(hou.menuType.StringReplace,hou.menuType.StringToggle)if owner=='StringParmTemplate'else(hou.menuType.Normal,hou.menuType.Mini)
            for index,menu_type in enumerate(menu_types):
                require(template,owner,'setMenuType','set_type_'+str(index),None,menu_type);require(template,owner,'menuType','type_readback_'+str(index),menu_type)
            if owner!='StringParmTemplate':
                for flag in (True,False):
                    require(template,owner,'setMenuUseToken','set_token_'+str(flag),None,flag);require(template,owner,'menuUseToken','token_readback_'+str(flag),flag)
            script="return ['a', 'Alpha', 'b', 'Beta']"
            require(template,owner,'setItemGeneratorScript','store_literal_script_only',None,script);require(template,owner,'itemGeneratorScript','literal_script_readback',script)
            for index,language in enumerate((hou.scriptLanguage.Python,hou.scriptLanguage.Hscript)):
                require(template,owner,'setItemGeneratorScriptLanguage','store_language_'+str(index),None,language);require(template,owner,'itemGeneratorScriptLanguage','language_readback_'+str(index),language)
            row['gate_passed']=True
        assert len(cases)==3 and len(events)==56 and len(owners)==40 and all(owner['calls']for owner in owners.values())and all(row['outcome']=='return'for row in events)
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
        result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['owned_unattached_templates']=len(templates)
        result['cleanup']['disposal_boundary']='Owned local objects discarded when isolated child exits; no allocation reclamation proof.'
        for name,before,getter in [('time',before_time,lambda:hou.time()),('fps',before_fps,lambda:hou.fps())]:
            if before is not None:
                try:
                    value=getter();result['cleanup'][name+'_observed']={'type':type(value).__name__,'value':value if type(value)is float else None};result['cleanup'][name+'_preserved']=type(value)is float and value==before
                except BaseException as error:result['cleanup'][name+'_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_object_cleanup_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','time_preserved','fps_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite parameter-menu storage failed: '+str(primary))
main()
