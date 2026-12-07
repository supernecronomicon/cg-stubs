"""SDK-free checks for bounded primitive callback observation, not SDK behavior."""
from pathlib import Path
import ast, hashlib, importlib.util, json
P=Path(__file__).parent
child=P/'dirty_handler_callback_native.py'
ast.parse(child.read_text())
spec=importlib.util.spec_from_file_location('dirty_observer',child)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class Item:
    id=17
class File:
    path='/owned/file'
class BrokenItem(Item):
    @property
    def id(self):
        raise RuntimeError('controlled observation failure')
class Opaque:
    def __iter__(self):
        raise AssertionError('opaque iterable must not be consumed')
snapshots=[]
j=module.CallbackJournal(Item,File,['/owned/file'],lambda:snapshots.append(len(j.records)))
callback=j.callback('per_item')
assert callback(Item(),[File()]) is None
r=j.records[-1]
assert r['item_id']==17 and r['file_elements'][0]['is_owned_path'] and r['file_elements'][0]['is_file']
assert callback(None,()) is None and j.records[-1]['item_is_none'] and j.records[-1]['files_count']==0
assert callback(Item(),['/owned/file']) is None and j.records[-1]['file_elements'][0]['is_string']
assert callback(Item(),[object()]) is None and 'path' not in j.records[-1]['file_elements'][0]
assert callback(Item(),Opaque()) is None and 'files_count' not in j.records[-1]
assert callback(BrokenItem(),[]) is None and 'capture_error_type' in j.records[-1]
assert callback(Item(),[File()]*17) is None and 'capture_error_type' in j.records[-1]
assert callback(extra=True) is None and j.records[-1]['keyword_count']==1 and j.records[-1]['positional_count']==0
j.phase='cleanup';callback(Item(),None)
assert j.records[-1]['phase']=='cleanup' and j.records[-1]['files_is_none']
while len(j.records)<64:callback()
assert len(snapshots)==64
callback();assert j.overflow==1 and len(j.records)==64
# Failure-prefix controls use real private exclusive files, no SDK.
import tempfile
class Fatal(BaseException):
    pass
class BadID(Item):
    id='wrong id'
class BadPath(File):
    path=37
class FatalItem(Item):
    @property
    def id(self):
        raise Fatal()
# Use a fresh recorder so prior bound testing does not mask failure paths.
j=module.CallbackJournal(Item,File,['/owned/file'],lambda:None)
callback=j.callback('per_item')
callback(BadID(),[])
assert j.records[-1]['item_id_observation']['value']=='wrong id' and j.records[-1]['callback_returns_none']
callback(Item(),[BadPath()])
assert j.records[-1]['file_elements'][0]['path_observation']['value']==37
try:callback(FatalItem(),[])
except Fatal:pass
else:raise AssertionError('fatal capture must propagate')
assert j.records[-1]['capture_error_is_fatal'] and not j.records[-1]['callback_returns_none']
for failure in (RuntimeError, Fatal):
    operation={};prefix=[]
    def remaining():
        raise failure()
    try:module.retain_post_dirty(operation,None,remaining,[],lambda path:{},lambda:prefix.append(dict(operation)))
    except failure:pass
    assert operation['returned_none'] and 'remaining_owned_items' not in operation and prefix
    operation={};prefix=[]
    def snapshot(path):
        if path=='second':raise failure()
        return {'observed':True}
    try:module.retain_post_dirty(operation,None,lambda:0,['first','second'],snapshot,lambda:prefix.append(dict(operation)))
    except failure:pass
    assert operation['remaining_owned_items']==0 and operation['files_after']=={'first':{'observed':True}}
with tempfile.TemporaryDirectory(prefix='dirty-recorder-controls-',dir=P) as temporary:
    for kind in ('partial_write','snapshot_failure'):
        path=Path(temporary)/kind;handles={};seals={}
        if kind=='partial_write':
            class PartialWriter:
                def __init__(self, stream):self.stream=stream
                def write(self,payload):
                    self.stream.write(payload[:3]);self.stream.flush()
                    raise RuntimeError('controlled partial write')
                def __getattr__(self,name):return getattr(self.stream,name)
            class PartialPath:
                def open(self,mode):return PartialWriter(path.open(mode))
                def __getattr__(self,name):return getattr(path,name)
            proxy=PartialPath()
            try:module.create_owned_file(proxy,b'fixture',handles,seals,lambda path:{},lambda:None)
            except RuntimeError:pass
            else:raise AssertionError('write must fail')
            handles[path]=handles.pop(proxy)
        else:
            def failed_snapshot(path):raise RuntimeError('controlled snapshot failure')
            try:module.create_owned_file(path,b'fixture',handles,seals,failed_snapshot,lambda:None)
            except RuntimeError:pass
            else:raise AssertionError('snapshot must fail')
        assert path in handles and not seals and path.exists()
        assert module.release_owned_file(path,handles[path]) and handles[path].closed and not path.exists()
result={'complete':True,'scope':'SDK-free callback recorder controls only; no SDK dispatch, typing or native credit',
        'control_cases':20,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),
        'controls_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'actor':'root','role':'pilot'}
# Portable controls print results without changing tracked evidence.
print(json.dumps(result))
