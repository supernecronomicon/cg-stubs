"""SDK-free controls for finite traversal, identity and failure evidence."""
from pathlib import Path
import hashlib,importlib.util,json,pkgutil,types
P=Path(__file__).parent
path=P/'qt_remaining_wrapper_segment.py'
spec=importlib.util.spec_from_file_location('segment_controls',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
results=[]

def case(name,mode):
 finder=object();modules={};persisted=[];imports=[];guard_calls=[]
 names=['QtBluetooth','QtWebView','QtWidgets','QtXml']
 pins=[dict(name=n,path='/sdk/'+n,sha256=n) for n in names]
 info=lambda n,p=False:pkgutil.ModuleInfo(finder,n,p)
 first=info(names[0]);tail=[info(n) for n in names[1:]]+[info('scripts',True)]
 if mode=='wrong_order':tail[0]=info('unexpected')
 if mode=='wrong_finder':first=pkgutil.ModuleInfo(object(),names[0],False)
 if mode=='wrong_package':first=info(names[0],True)
 if mode in ('wrong_fence','nonpackage_fence'):tail[-1]=info('scripts',False)
 prior=types.ModuleType('PySide6.QtBluetooth')
 if mode in ('preexisting','replaced'):modules[prior.__name__]=prior
 class OwnedIterator:
  count=0
  def __iter__(self):return self
  def __next__(self):
   self.count+=1
   assert self.count<=len(tail),'Advanced past fence'
   return tail[self.count-1]
 iterator=OwnedIterator()
 def resolve(i,q,r):
  row=pins[names.index(i.name)];return dict(path=row['path'],sha256='bad' if mode=='wrong_provider' else row['sha256'])
 def load(q):
  imports.append(q)
  if mode=='failure' and q.endswith('QtWidgets'):
   modules['partial_child']=types.ModuleType('partial_child')
   raise ImportError('owned diagnostic failure')
  if mode=='transitive' and q.endswith('QtBluetooth'):modules['PySide6.QtWidgets']=types.ModuleType('PySide6.QtWidgets')
  module=types.ModuleType(q) if mode=='replaced' else modules.get(q,types.ModuleType(q))
  modules[q]=module
  return module
 def verify(q,p,module):return p,mode!='verify_failure'
 def guard():guard_calls.append(True)
 result={};caught=None
 try:m.observe_segment(first,iterator,pins,'scripts',finder,modules,resolve,load,verify,guard,result,lambda:persisted.append(True),fence_is_package=mode!='nonpackage_fence')
 except (AssertionError,ImportError) as error:caught=error
 stage=result['remaining_extension_segment']
 if mode in ('normal','preexisting','transitive','nonpackage_fence'):
  assert caught is None and stage['complete']
  assert stage['explicit_import_returns']==3 and stage['deferred_skips']==1 and iterator.count==4
  assert imports==['PySide6.'+n for n in names if n!='QtWebView']
  assert stage['fence']['name']=='scripts' and not stage['fence']['resumed_after_fence']
  if mode=='preexisting':assert modules[prior.__name__] is prior and stage['entries'][0]['group_start_present']
  if mode=='transitive':
   row=stage['entries'][2];assert not row['group_start_present'] and row['present_immediately_before_import']
 else:
  assert caught is not None and not stage['complete']
  if mode=='failure':
   assert type(caught) is ImportError and str(caught)=='owned diagnostic failure'
   assert 'partial_child' in stage['module_additions']['names']
   assert 'partial_child' in stage['entries'][2]['module_additions']['names']
   assert iterator.count==2 and stage['explicit_import_attempts']==2
  if mode in ('wrong_finder','wrong_package','wrong_provider'):assert not imports and iterator.count==0
  if mode=='replaced':assert not stage['entries'][0]['preexisting_identity_preserved']
 assert result.get('generator_resumptions_after_first_yield',0)==iterator.count
 assert persisted and stage['module_additions']['complete']
 results.append(dict(name=name,passed=True))
for mode in ('normal','preexisting','transitive','failure','wrong_order','wrong_finder','wrong_package','wrong_fence','wrong_provider','replaced','verify_failure','nonpackage_fence'):case(mode,mode)
report=dict(sdk_executed=False,helper_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),controls=results,passed=all(r['passed'] for r in results))
(P/'qt-remaining-wrapper-segment-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
