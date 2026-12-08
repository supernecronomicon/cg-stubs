"""Focused collection support after demonstrated public PDG plain-string mismatch."""
from pathlib import Path
from collections import UserList
from collections.abc import Sequence
import gc,hashlib,json,math,resource,signal,sys,traceback,uuid,zipfile
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def scalar_observation(value,row,limit=4096):
    kind=type(value);row.update(type=kind.__module__+'.'+kind.__qualname__,capture_complete=False)
    if kind is str:
        row.update(value=value[:limit],length=len(value));row['capture_complete']=len(value)<=limit
        if not row['capture_complete']:row.update(truncated=True,limit='string_length')
    elif kind in (int,bool,type(None)):row.update(value=value,capture_complete=True)
    elif kind is float:
        row['finite']=math.isfinite(value)
        if row['finite']:row.update(value=value,capture_complete=True)
    else:row['limit']='unsupported_scalar_type'

def describe(value,row):
    kind=type(value);row.update(type=kind.__module__+'.'+kind.__qualname__,capture_complete=False)
    if kind is not list:scalar_observation(value,row);return
    row.update(length=len(value),items=[])
    if len(value)>128:row.update(truncated=True,limit='container_length')
    for item in value[:128]:
        itemrow={'type':type(item).__module__+'.'+type(item).__qualname__,'fields':{},'capture_complete':False};row['items'].append(itemrow)
        for name,wanted,limit in (('path',str,4096),('tag',str,128),('hash',int,4096),('owned',bool,4096)):
            field={'capture_complete':False};itemrow['fields'][name]=field
            try:
                actual=getattr(item,name);scalar_observation(actual,field,limit)
            except BaseException as error:
                field['capture_error']={'type':type(error).__name__,'module':type(error).__module__};raise
            field['expected_type']=wanted.__name__;field['matches_expected_type']=type(actual)is wanted
        itemrow['capture_complete']=all(field['capture_complete']and field['matches_expected_type']for field in itemrow['fields'].values())
    row['capture_complete']=len(value)<=128 and all(item['capture_complete']for item in row['items'])

def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'methods':[],'target_invocations':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':12,'target_owners_expected':3}
    primary=None;network=top=wrapper=namespace=processor=holder=target=control=expected_probe=actual_probe=receiver=context=committed=None;items=[];before_scene=before_contexts=before_libraries=before_time=before_fps=None;hou=pdg=None
    previous=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Owned PDG output-file metadata deadline exceeded')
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
            for index in range(4):items.append(holder.addWorkItem(name='typing_outputs_'+str(index),index=index))
        holder=None;target,control,expected_probe,actual_probe=items;committed=list(processor.workItems);assert len(committed)==4 and sorted(i.id for i in committed)==sorted(i.id for i in items);committed=None
        assert len({item.id for item in items})==4;result['independent_items']=True
        result['committed_items']=4;context=network.getPDGGraphContext();assert context is not None and not context.cooking;result['context_cooking_before']=False
        owners={identity:{'historical_identity':identity,'gate_passed':False,'calls':[]}for identity in plan['target_identities']};result['methods']=list(owners.values());events=result['target_invocations']
        def invoke(receiver,method,label,*args,allow_type_error=False,**kwargs):
            identity='_pdg.WorkItem.'+method;row={'historical_identity':identity,'label':label,'invocation_index':len(events)};events.append(row);owners[identity]['calls'].append(row['invocation_index'])
            owner=next(cls for cls in type.__getattribute__(type(receiver),'__mro__')if method in vars(cls));bound=getattr(receiver,method)
            checks={'defining_owner_is_WorkItem':owner is pdg.WorkItem,'compiled_descriptor_unchanged':vars(owner)[method]is descriptors[method],'bound_receiver':getattr(bound,'__self__',None)is receiver,'bound_method_name':getattr(bound,'__name__',None)==method};row['receiver_binding']=checks;assert all(checks.values())
            try:value=bound(*args,**kwargs)
            except BaseException as error:
                row.update(outcome='classified_TypeError'if allow_type_error and type(error)is TypeError else 'unexpected_exception',exception={'type':type(error).__name__,'module':type(error).__module__})
                if allow_type_error and type(error)is TypeError:return False,None
                raise
            row.update(outcome='return',target_return={})
            try:describe(value,row['target_return'])
            except BaseException as error:
                row['capture_error']={'type':type(error).__name__,'module':type(error).__module__};raise
            assert row['target_return']['capture_complete']
            return (True,value)if allow_type_error else value
        def query(receiver,tag,label,include_expected=False):
            value=invoke(receiver,'outputFilesForTag',label,tag,include_expected=include_expected)
            assert type(value)is list and all(isinstance(item,pdg.File)for item in value)
            return [{name:field['value']for name,field in item['fields'].items()}for item in events[-1]['target_return']['items']]
        def require_records(actual,expected):
            actual=sorted(actual,key=lambda r:r['path']);expected=sorted(expected,key=lambda r:r['path']);assert len(actual)==len(expected)
            for row,want in zip(actual,expected):
                assert row['path']==want['path']and row['tag']==want['tag']and row['owned']is False
                if 'hash'in want:assert row['hash']==want['hash']
        class PathSequence(Sequence[str]):
            def __init__(self,values):self.values=tuple(values)
            def __len__(self):return len(self.values)
            def __getitem__(self,index):return self.values[index]
        cases=[('userlist','addExpectedOutputFiles'),('sequence','addExpectedOutputFiles'),('userlist','addOutputFiles'),('sequence','addOutputFiles')]
        result['collection_cases']=[]
        for receiver,(shape,method)in zip(items,cases):
            row={'shape':shape,'method':method,'complete':False};result['collection_cases'].append(row)
            paths=[str(root/'missing-support-paths'/(shape+'_'+method+'_'+str(i)))for i in range(2)]
            assert all(not Path(path).exists()for path in paths)
            supplied=UserList(paths)if shape=='userlist'else PathSequence(paths);row['supplied_type']=type(supplied).__module__+'.'+type(supplied).__qualname__;row['supplied_values']=list(supplied)
            assert list(supplied)==paths
            with receiver.lockAttributes(read=False):
                before=query(receiver,'typing_support','before_'+shape+'_'+method,True);row['before']=before;assert before==[]
                returned,value=invoke(receiver,method,'support_'+shape+'_'+method,supplied,tag='typing_support',own=False,allow_type_error=True);row.update(returned_none=returned,refused_TypeError=not returned)
                if returned:assert value is None
                after=query(receiver,'typing_support','after_'+shape+'_'+method,True);row['after']=after
                if returned:
                    require_records(after,[{'path':path,'tag':'typing_support'}for path in paths]);row['literal_metadata_matches']=True
                else:row['diagnostic_query_unchanged']=after==before;assert row['diagnostic_query_unchanged']
            row['caller_collection_unchanged']=list(supplied)==paths;assert row['caller_collection_unchanged'];assert all(not Path(path).exists()for path in paths);row['complete']=True
        assert len(events)==12 and len(owners)==3 and all(row['calls']for row in owners.values())
        result['selected_attempts']=12;result['selected_returns']=sum(row['outcome']=='return'for row in events);result['classified_TypeErrors']=sum(row['outcome']=='classified_TypeError'for row in events);assert result['selected_returns']+result['classified_TypeErrors']==12
        assert all(row['complete']for row in result['collection_cases'])
        for row in owners.values():row['gate_passed']=True
        assert not context.cooking;result['context_cooking_after']=False;result['contract_completed']=True
    except BaseException as error:
        primary=error;result.update(error_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);cleanup=result['cleanup'];cleanup['errors']=[]
        try:
            target=control=expected_probe=actual_probe=receiver=holder=processor=context=top=wrapper=namespace=committed=None;items.clear();gc.collect();cleanup['owned_item_references_released']=True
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
