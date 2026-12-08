"""Finite deprecated public PDG work-item environment metadata, without cooking."""
from pathlib import Path
import gc,hashlib,json,math,resource,signal,sys,traceback,uuid,zipfile
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def describe(value):
    kind=type(value)
    row={'type':kind.__module__+'.'+kind.__qualname__,'capture_complete':kind in (int,float,str,bool,type(None))}
    if row['capture_complete']:
        if kind is str:
            row.update(value=value[:128],length=len(value));row['capture_complete']=len(value)<=128
        elif kind is float:
            row['capture_complete']=math.isfinite(value)
            if row['capture_complete']:row['value']=value
        else:row['value']=value
    return row

def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'methods':[],'target_invocations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':20,'target_owners_expected':4}
    primary=None;network=top=wrapper=namespace=processor=holder=target=control=context=committed=None;items=[];before_scene=before_contexts=before_libraries=before_time=before_fps=None;hou=pdg=None
    previous=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Owned PDG environment metadata deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive'])as archive:assert hashlib.sha256(archive.read(pin['member'])).hexdigest()==pin['sha256']
        import hou,_hou,pdg,_pdg
        for name in ('hou','_hou','pdg','_pdg'):
            path=Path(sys.modules[name].__file__).resolve();actual={'path':str(path),'sha256':sha(path)};result['actual_providers'][name]=actual;assert actual==plan['providers'][name]
        assert hou.applicationVersion()==(22,0,508);result['runtime_version']=hou.applicationVersionString();assert vars(pdg)['WorkItem'] is vars(_pdg)['WorkItem']
        descriptors={};result['selected_bindings']={}
        for method in plan['methods']:
            descriptor=vars(pdg.WorkItem)[method];checks={'descriptor_type':type(descriptor).__module__+'.'+type(descriptor).__qualname__,'compiled_descriptor':type(descriptor).__name__ in ('instancemethod','method_descriptor'),'has_python_code':hasattr(descriptor,'__code__')};result['selected_bindings'][method]=checks;assert checks['compiled_descriptor']and not checks['has_python_code'];descriptors[method]=descriptor
        before_scene={p:tuple(hou.node(p).children())for p in ('/obj','/img')};before_contexts=tuple(sorted(pdg.GraphContext.names()));before_libraries=tuple(sorted(hou.hda.loadedFiles()));before_time=hou.time();before_fps=hou.fps()
        assert type(before_time)is float and type(before_fps)is float and math.isfinite(before_time)and math.isfinite(before_fps)and before_fps>0
        network=hou.node('/obj').createNode('topnet','typing_env_metadata_'+uuid.uuid4().hex);top=network.createNode('pythonprocessor','owned_metadata');wrapper=top.getPDGNode()
        if isinstance(wrapper,pdg.Processor):processor=wrapper;result['processor_representation']='compiled'
        else:
            assert isinstance(wrapper,pdg.PyProcessor);namespace=object.__getattribute__(wrapper,'__dict__');assert type(namespace)is dict;processor=namespace.get('_cpp_object');result['processor_representation']='Python wrapper with compiled backing'
        assert isinstance(processor,pdg.Processor)
        with processor.injectStaticItems()as holder:
            for index in range(2):items.append(holder.addWorkItem(name='typing_environment_'+str(index),index=index))
        holder=None;target,control=items;committed=list(processor.workItems);assert len(committed)==2 and sorted(i.id for i in committed)==sorted(i.id for i in items);committed=None
        assert target is not control and target.id!=control.id;result['independent_items']=True
        result['committed_items']=2;context=network.getPDGGraphContext();assert context is not None and not context.cooking;result['context_cooking_before']=False
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=result['target_invocations']
        def invoke(receiver,method,label,*args):
            identity='_pdg.WorkItem.'+method;row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index'])
            owner=next(cls for cls in type.__getattribute__(type(receiver),'__mro__')if method in vars(cls));bound=getattr(receiver,method)
            checks={'defining_owner_is_WorkItem':owner is pdg.WorkItem,'compiled_descriptor_unchanged':vars(owner)[method]is descriptors[method],'bound_receiver':getattr(bound,'__self__',None)is receiver,'bound_method_name':getattr(bound,'__name__',None)==method};row['receiver_binding']=checks;assert all(checks.values())
            try:value=bound(*args)
            except BaseException as error:
                row.update(outcome='unexpected_exception',exception={'type':type(error).__name__,'module':type(error).__module__});raise
            row.update(outcome='return',target_return=describe(value));assert row['target_return']['capture_complete'];return value
        def exact(value,expected):return type(value)is type(expected)and value==expected
        with target.lockAttributes(read=False):
            value=invoke(target,'clearEnvironment','fresh_target_clear');assert value is None
            key='TYPING_ENV_INTEGER';present=invoke(target,'hasEnvironmentVar','initial_missing',key);missing=invoke(target,'envLookup','initial_missing',key);assert exact(present,False)and missing is None
            triples=[(key,7),('TYPING_ENV_FLOAT',1.25),('TYPING_ENV_STRING','checked')]
            result['literal_cases']=[]
            for name,expected in triples:
                returned=invoke(target,'addEnvironmentVar','add_'+name,name,expected);present=invoke(target,'hasEnvironmentVar','present_'+name,name);value=invoke(target,'envLookup','read_'+name,name)
                checks={'setter_none':returned is None,'present_true':exact(present,True),'literal_value':exact(value,expected)};result['literal_cases'].append({'key':name,'expected':describe(expected),'checks':checks});assert all(checks.values())
            returned=invoke(target,'addEnvironmentVar','replace_integer',key,11);present=invoke(target,'hasEnvironmentVar','replacement_present',key);value=invoke(target,'envLookup','replacement_read',key);assert returned is None and exact(present,True)and exact(value,11)
            with control.lockAttributes(read=True):
                present=invoke(control,'hasEnvironmentVar','control_missing',key);value=invoke(control,'envLookup','control_missing',key);result['control_preserved']=exact(present,False)and value is None;assert result['control_preserved']
            final=[invoke(target,'envLookup','final_'+name,name)for name,_ in triples];expected_final=[11,1.25,'checked'];result['final_literals_preserved']=all(exact(a,b)for a,b in zip(final,expected_final));assert result['final_literals_preserved']
        assert len(events)==20 and len(owners)==4 and all(row['calls']for row in owners.values())and all(row['outcome']=='return'for row in events)
        for row in owners.values():row['gate_passed']=True
        assert not context.cooking;result['context_cooking_after']=False;result['contract_completed']=True
    except BaseException as error:
        primary=error;result.update(error_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);cleanup=result['cleanup'];cleanup['errors']=[]
        try:
            target=control=holder=processor=context=top=wrapper=namespace=committed=None;items.clear();gc.collect();cleanup['owned_item_references_released']=True
        except BaseException as error:cleanup['errors'].append({'stage':'reference_release','type':type(error).__name__})
        try:
            if network is not None:network.destroy();network=None
            cleanup['owned_network_destroyed']=network is None
        except BaseException as error:cleanup['errors'].append({'stage':'owned_network_destroy','type':type(error).__name__})
        for name,prior in (('scene',before_scene),('contexts',before_contexts),('libraries',before_libraries),('time',before_time),('fps',before_fps)):
            try:
                if prior is None:valid=False
                elif name=='scene':valid=all(tuple(hou.node(p).children())==children for p,children in prior.items())
                elif name=='contexts':valid=tuple(sorted(pdg.GraphContext.names()))==prior
                elif name=='libraries':valid=tuple(sorted(hou.hda.loadedFiles()))==prior
                elif name=='time':valid=hou.time()==prior
                else:valid=hou.fps()==prior
                cleanup[name+'_preserved']=valid
            except BaseException as error:cleanup[name+'_preserved']=False;cleanup['errors'].append({'stage':name+'_preservation','type':type(error).__name__})
        cleanup['alarm_cancelled']=signal.alarm(0)==0;signal.signal(signal.SIGALRM,previous);cleanup['alarm_handler_restored']=signal.getsignal(signal.SIGALRM)==previous
        cleanup['complete']=not cleanup['errors']and all(cleanup.get(k)is True for k in ('owned_item_references_released','owned_network_destroyed','scene_preserved','contexts_preserved','libraries_preserved','time_preserved','fps_preserved','alarm_cancelled','alarm_handler_restored'))
        result['complete']=primary is None and result.get('contract_completed')is True and cleanup['complete']
        (root/'native.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps({'complete':result['complete'],'calls':len(result['target_invocations']),'error_type':result.get('error_type')}),flush=True)
    if primary is not None:raise primary
    assert result['complete']
if __name__=='__main__':main()
