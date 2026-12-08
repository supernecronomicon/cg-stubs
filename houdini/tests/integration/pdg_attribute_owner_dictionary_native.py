"""Observe dictionary attribute inputs on fresh committed owned work items."""
from pathlib import Path
from collections import UserDict
from types import MappingProxyType
import gc,hashlib,json,resource,signal,sys,traceback,uuid,zipfile
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class DictSubclass(dict):
    pass
def observe(value, row, depth=0):
    row.update(type=type(value).__module__ + '.' + type(value).__qualname__, depth=depth)
    assert depth <= 4
    if type(value) is dict:
        row.update(count=len(value), entries=[])
        assert len(value) <= 2
        safe = {}
        for key, member in value.items():
            entry = {'key_type': type(key).__module__ + '.' + type(key).__qualname__, 'value': {}}
            row['entries'].append(entry)
            if type(key) is str:
                entry.update(key_prefix=key[:64], key_length=len(key))
            assert type(key) is str and len(key) <= 64
            safe[key] = observe(member, entry['value'], depth + 1)
        return safe
    if type(value) is list:
        row.update(count=len(value), entries=[])
        assert len(value) <= 2
        safe = []
        for member in value:
            entry = {};row['entries'].append(entry)
            safe.append(observe(member, entry, depth + 1))
        return safe
    if type(value) is int:
        row['bits'] = value.bit_length()
        if value.bit_length() <= 64:row['value'] = value
        assert value.bit_length() <= 64
        return value
    if type(value) is str:
        row.update(prefix=value[:64], length=len(value))
        assert len(value) <= 64
        return value
    raise AssertionError('Unsupported bounded readback type')

def state(owner, public_dict, attribute_type, row):
    row.update(complete=False,stage='attribNames_call')
    try:
        names=owner.attribNames()
        row.update(stage='attribNames_guard',names_type=type(names).__module__+'.'+type(names).__qualname__,names_count=len(names) if type(names) in (list,tuple) else None,names=[])
        assert type(names) is list and len(names)<=64
        for name in names:
            row['names'].append({'type':type(name).__name__,'prefix':name[:128] if type(name) is str else None,'length':len(name) if type(name) is str else None})
            assert type(name) is str and len(name)<=128
        row['stage']='intAttribValue_call';prior=owner.intAttribValue('typing_prior');row['prior']={}
        if prior is None:row['prior']['type']='builtins.NoneType';value=None
        else:value=observe(prior,row['prior'])
        row['stage']='attrib_call';attribute=owner.attrib('typing_payload')
        row['payload_attribute_type']=type(attribute).__module__+'.'+type(attribute).__qualname__
        row['stage']='dictAttribArray_call';values=owner.dictAttribArray('typing_payload')
        row.update(stage='dictAttribArray_guard',payload_values_type=type(values).__module__+'.'+type(values).__qualname__,payload_values_count=len(values) if type(values) in (list,tuple) else None)
        if attribute is None:
            assert values is None;payload=None
        else:
            assert isinstance(attribute,attribute_type)
            assert type(values) is list and len(values)<=2
            row['payload']=[];payload=[]
            for member in values:
                entry={'type':type(member).__module__+'.'+type(member).__qualname__};row['payload'].append(entry)
                assert type(member) is public_dict
                row['stage']='asDictionary_call';entry['value']={};raw=member.asDictionary()
                row['stage']='bounded_payload_observation';payload.append(observe(raw,entry['value']))
        row.update(complete=True,stage='complete')
        return {'names':sorted(names),'prior':value,'payload':payload}
    except BaseException as error:
        row.update(error_type=type(error).__name__,error_is_fatal=not isinstance(error,Exception));raise

def measure(public_dict, attribute_type, receiver, peer, case, array, row):
    backing=nested=supplied=returned=None
    row.update(case=case,array=array,complete=False,attempted=False,returned=False,refused=False)
    try:
        backing={'answer':42}
        nested=public_dict(backing) if case=='native' else {'dict':dict,'subclass':DictSubclass,'userdict':UserDict,'proxy':MappingProxyType}[case](backing)
        supplied=[nested] if array else nested
        # These items are committed and this is outside a callback: use the documented write lock.
        with receiver.lockAttributes():receiver.setIntAttrib('typing_prior',7)
        with peer.lockAttributes():peer.setIntAttrib('typing_prior',5)
        row['peer_before']={}
        with peer.lockAttributes(read=True):peer_before=state(peer,public_dict,attribute_type,row['peer_before'])
        row['before']={}
        with receiver.lockAttributes():
            before=state(receiver,public_dict,attribute_type,row['before'])
            assert before['prior']==7 and before['payload'] is None
            row['attempted']=True
            try:
                returned=receiver.setDictAttrib('typing_payload',supplied)
                row['returned']=True
            except (TypeError,KeyError) as error:
                row.update(refused=True,exception_type=type(error).__name__)
                if type(error) is KeyError:row['exception_key_is_zero']=error.args==(0,)
            assert row['returned'] != row['refused']
            row['after']={};after=state(receiver,public_dict,attribute_type,row['after'])
        if row['returned']:
            row['exact_none_result']=returned is None;assert row['exact_none_result']
            row['matches_dictionary_payload_interpretation']=after['payload']==[{'answer':42}]
            row['unrelated_prior_preserved']=after['prior']==7
            row['unrelated_names_preserved']=sorted(n for n in after['names'] if n!='typing_payload')==before['names']
            assert row['unrelated_prior_preserved'] and row['unrelated_names_preserved']
        else:row['refusal_preserved_receiver']=after==before
        if case in ('dict','subclass','native'):
            assert row['returned'] and row['matches_dictionary_payload_interpretation'],'Concrete/native dictionary control failed'
        row['caller_backing_unchanged']=backing=={'answer':42}
        if case=='native':
            row['caller_native']={};row['caller_mapping_unchanged']=observe(nested.asDictionary(),row['caller_native'])=={'answer':42}
        else:row['caller_mapping_unchanged']=dict(nested)=={'answer':42}
        row['caller_array_unchanged']=not array or (type(supplied) is list and len(supplied)==1 and supplied[0] is nested)
        assert all(row[k] for k in ('caller_backing_unchanged','caller_mapping_unchanged','caller_array_unchanged'))
        row['peer_after']={}
        with peer.lockAttributes(read=True):row['peer_preserved']=state(peer,public_dict,attribute_type,row['peer_after'])==peer_before
        assert row['peer_preserved'];row['complete']=True
    except BaseException as error:
        row.update(error_type=type(error).__name__,traceback=traceback.format_exc());raise
    finally:
        backing=nested=supplied=returned=None;gc.collect();row['owned_input_references_released']=True

def main():
    root,plan_path=map(Path,sys.argv[1:3]);plan=json.loads(plan_path.read_text())
    result={'complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(plan_path),'actual_providers':{},'observations':[],'cleanup':{'complete':False},'target_calls_expected':10,'newly_typed_delta':0,'public_owner_discoveries':0}
    primary=None;network=processor=holder=receiver=peer=context=top=wrapper=namespace=committed=None;items=[];before_scene=before_contexts=before_libraries=None;hou=pdg=None
    def expired(signum,frame):raise TimeoutError('AttributeOwner input observation deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(75)
    try:
        for path,expected in plan['input_files'].items():assert sha(path)==expected,path
        assert result['exercise_sha256']==plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as archive:assert hashlib.sha256(archive.read(pin['member'])).hexdigest()==pin['sha256']
        import hou,_hou,pdg,_pdg
        for name,expected in plan['providers'].items():
            path=Path(sys.modules[name].__file__).resolve();actual={'path':str(path),'sha256':sha(path)};result['actual_providers'][name]=actual;assert actual==expected,name
        assert hou.applicationVersion()==(22,0,508)
        assert vars(pdg)['AttributeOwner'] is vars(_pdg)['AttributeOwner']
        descriptor=vars(pdg.AttributeOwner)['setDictAttrib'];result['selected_binding']={'descriptor_class':type(descriptor).__module__+'.'+type(descriptor).__qualname__,'has_python_code':hasattr(descriptor,'__code__')}
        assert not result['selected_binding']['has_python_code'] and type(descriptor).__name__ in ('instancemethod','method_descriptor')
        before_scene={path:tuple(hou.node(path).children()) for path in ('/obj','/img')};before_contexts=tuple(sorted(pdg.GraphContext.names()));before_libraries=tuple(sorted(hou.hda.loadedFiles()))
        network=hou.node('/obj').createNode('topnet','typing_dict_attributes_'+uuid.uuid4().hex)
        top=network.createNode('pythonprocessor','owned_inputs');wrapper=top.getPDGNode()
        result['processor_public_type']=type(wrapper).__module__+'.'+type(wrapper).__qualname__
        if isinstance(wrapper,pdg.Processor):processor=wrapper;result['processor_representation']='compiled'
        else:
            assert isinstance(wrapper,pdg.PyProcessor)
            namespace=object.__getattribute__(wrapper,'__dict__');assert type(namespace) is dict
            processor=namespace.get('_cpp_object');result['processor_representation']='Python wrapper with existing compiled backing'
        result['processor_backing_type']=type(processor).__module__+'.'+type(processor).__qualname__;assert isinstance(processor,pdg.Processor)
        cases=[(case,array) for array in (False,True) for case in ('dict','subclass','userdict','proxy','native')]
        with processor.injectStaticItems() as holder:
            for index in range(20):items.append(holder.addWorkItem(name='typing_dictionary_'+str(index),index=index))
        holder=None
        committed=list(processor.workItems);assert len(committed)==20 and sorted(i.id for i in committed)==sorted(i.id for i in items);committed=None
        result['committed_items']=20;context=network.getPDGGraphContext();assert context is not None and not context.cooking;result['context_cooking_before']=False
        for index,(case,array) in enumerate(cases):
            receiver,peer=items[index*2:index*2+2]
            assert isinstance(receiver,pdg.AttributeOwner) and isinstance(peer,pdg.AttributeOwner)
            owner=next(cls for cls in type.__getattribute__(type(receiver),'__mro__') if 'setDictAttrib' in vars(cls));assert owner is pdg.AttributeOwner
            row={'resolved_owner':owner.__module__+'.'+owner.__qualname__,'receiver_type':type(receiver).__module__+'.'+type(receiver).__qualname__};result['observations'].append(row)
            measure(pdg.Dictionary,pdg.AttributeDictionary,receiver,peer,case,array,row)
        assert not context.cooking;result['context_cooking_after']=False;result['contract_completed']=True
    except BaseException as error:
        primary=error;result.update(error_type=type(error).__name__,traceback=traceback.format_exc())
    finally:
        signal.alarm(0);cleanup=result['cleanup']
        cleanup['errors']=[]
        try:
            receiver=peer=holder=processor=context=top=wrapper=namespace=committed=None;items.clear();gc.collect();cleanup['owned_item_references_released']=True
        except BaseException as error:
            cleanup.update(owned_item_references_released=False);cleanup['errors'].append({'stage':'reference_release','error_type':type(error).__name__,'fatal':not isinstance(error,Exception)})
        try:
            if network is not None:network.destroy();network=None
            cleanup['owned_network_destroyed']=network is None
        except BaseException as error:
            cleanup.update(owned_network_destroyed=False);cleanup['errors'].append({'stage':'owned_network_destroy','error_type':type(error).__name__,'fatal':not isinstance(error,Exception)})
        for name,prior in (('scene',before_scene),('contexts',before_contexts),('libraries',before_libraries)):
            try:
                if prior is None:cleanup[name+'_preserved']=False
                elif name=='scene':cleanup['scene_preserved']=all(tuple(hou.node(path).children())==children for path,children in prior.items())
                elif name=='contexts':cleanup['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==prior
                else:cleanup['libraries_preserved']=tuple(sorted(hou.hda.loadedFiles()))==prior
            except BaseException as error:
                cleanup[name+'_preserved']=False;cleanup['errors'].append({'stage':name+'_preservation','error_type':type(error).__name__,'fatal':not isinstance(error,Exception)})
        cleanup['complete']=not cleanup['errors'] and all(cleanup.get(k) is True for k in ('owned_item_references_released','owned_network_destroyed','scene_preserved','contexts_preserved','libraries_preserved'))
        result['target_calls_attempted']=sum(r.get('attempted') is True for r in result['observations']);result['target_calls_returned']=sum(r.get('returned') is True for r in result['observations']);result['target_calls_classified']=sum(r.get('complete') is True for r in result['observations'])
        result['complete']=primary is None and result.get('contract_completed') is True and cleanup['complete'] and result['target_calls_classified']==10
        (root/'native.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n');print(json.dumps({'complete':result['complete'],'target_calls_returned':result['target_calls_returned'],'error_type':result.get('error_type')}),flush=True)
    if primary is not None:raise primary
    assert result['complete']
if __name__=='__main__':main()
