"""SDK-free controls of the exact finite observer; no SDK initialization/native proof."""
import ast,hashlib,importlib.util,json,pkgutil,sys,types
from pathlib import Path
P=Path(__file__).parent
spec=importlib.util.spec_from_file_location('finite_observer',P/'qt_lazy_resumption_observer.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
plan=json.loads((P/'qt-lazy-observed-resumption-inputs-20261210.json').read_text())
rows=[]
def selected_function(path,name,namespace):
 code=next(c for c in compile(path.read_bytes(),str(path),'exec').co_consts if isinstance(c,types.CodeType) and c.co_name==name)
 node=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name==name)
 defaults=tuple(ast.literal_eval(value) for value in node.args.defaults)
 namespace[name]=types.FunctionType(code,namespace,argdefs=defaults)
 return namespace[name]
for function_name in ('observe_resumption','make_entry_observer','make_import_error_callback'):
 selected_function(P/'qt_final_package_yields_native.py',function_name,vars(m))
def scenario(mode='direct',expected=None):
 assert sys.getprofile() is None
 feature=types.ModuleType('control_feature');fg=vars(feature);fg.update(sys=sys,pyside_feature_dict={})
 target=selected_function(P/'external-evidence/qt-feature-import-feature.py-20261210.txt','feature_import',fg)
 lg={'__name__':'control_loader','feature':feature}
 wrapper=selected_function(P/'external-evidence/qt-feature-import-loader.py-20261210.txt','feature_import',lg)
 assert m.code_digest(target.__code__)==plan['callback_codes']['feature']
 assert m.code_digest(wrapper.__code__)==plan['callback_codes']['loader']
 stage={};result={'resumption':stage,'generator_resumptions_after_first_yield':0,'first_package_yield':{},'qualified_package':{}}
 box={};snapshots=[];body=[];finder=object();error=RuntimeError('distinct control error')
 persist=lambda:snapshots.append(json.loads(json.dumps(stage)))
 onerror=m.make_import_error_callback(stage,box,(lg,fg),persist)
 callback=wrapper if mode in ('wrapper','wrapper_prebound') else target
 if mode=='wrapper_prebound':lg['feature_import']=target
 name='wrong' if mode=='wrong_name' else 'QtAsyncio'
 if mode in ('wrong_code','wrong_return','unexpected_callback'):
  ns={'body':body,'__name__':'control_feature'}
  exec('def '+('feature_imported' if mode=='unexpected_callback' else 'feature_import')+'(name,*args,**kw):\n body.append("entered")\n return 9\n',ns)
  callback=ns['feature_imported' if mode=='unexpected_callback' else 'feature_import']
  if mode=='wrong_return':
   fg=ns;fg.update(sys=sys,pyside_feature_dict={})
 if mode=='wrong_globals':callback=types.FunctionType(target.__code__,dict(fg))
 def walker():
  if mode=='non_import_error':
   try:raise error
   except BaseException:onerror('QtAsyncio')
  else:
   callback(name,None,None,())
   try:raise ModuleNotFoundError('control miss',name='QtAsyncio')
   except ImportError:onerror('QtAsyncio')
  yield pkgutil.ModuleInfo(finder,'QtBluetooth',False)
 pins=dict(plan['callback_codes'])
 if mode=='wrong_return':pins['feature']=m.code_digest(callback.__code__)
 observer=m.make_entry_observer(stage,lg,fg,pins,{onerror.__code__},walker.__code__,persist,limit=1 if mode=='event_limit' else 4096)
 box['observer']=observer
 def capture():
  if mode=='effects_failure':raise LookupError('capture failure')
  return {'complete':True,'count':0,'names':[]}
 guard_calls=[]
 def guard():guard_calls.append(True)
 caught=None
 try:returned=m.observe_resumption(walker(),finder,observer,onerror,guard,result,persist,capture)
 except BaseException as exc:caught=exc
 assert sys.getprofile() is None
 if expected is None:
  assert caught is None and stage['outcome']=='observed_python_fallback_and_one_next_yield',(mode,str(caught),stage)
  assert type(returned) is pkgutil.ModuleInfo and returned.name=='QtBluetooth' and returned.module_finder is finder
  assert len(stage['python_entries'])==(2 if mode in ('wrapper','wrapper_prebound') else 1)
  assert stage['profile_restored'] and stage['handled_errors'][0]['no_feature_python_error_frames']
 else:
  assert isinstance(caught,expected),(mode,type(caught).__name__,str(caught))
  assert 'outcome' not in stage or mode=='effects_failure'
 if mode in ('wrong_code','unexpected_callback'):assert body==[]
 if mode=='wrong_return':assert body==['entered']
 if mode=='non_import_error':assert caught is error
 assert len(guard_calls)==2 and snapshots
 rows.append({'case':mode,'passed':True,'exception_type':type(caught).__name__ if caught else None,'profile_restored':sys.getprofile() is None})
for mode,expected in [('direct',None),('wrapper',None),('wrapper_prebound',None),('wrong_name',AssertionError),('wrong_code',AssertionError),('wrong_globals',AssertionError),('wrong_return',AssertionError),('unexpected_callback',AssertionError),('non_import_error',RuntimeError),('event_limit',AssertionError),('effects_failure',LookupError)]:scenario(mode,expected)
# Refuse a pre-existing profile without overwriting its identity.
def existing(*args):pass
stage={};result={'resumption':stage};observer=lambda *a:None
sys.setprofile(existing)
try:
 try:m.observe_resumption(iter(()),None,observer,None,lambda:None,result,lambda:None,lambda:{'complete':True})
 except AssertionError:pass
 else:raise AssertionError('existing observer accepted')
 assert sys.getprofile() is existing and not stage.get('resumption_attempted')
finally:sys.setprofile(None)
rows.append({'case':'existing_profile_preserved','passed':True})
# A finalization problem must not replace an original non-ImportError object.
error=ValueError('original identity')
def broken():raise error;yield
stage={};result={'resumption':stage,'generator_resumptions_after_first_yield':0,'first_package_yield':{},'qualified_package':{}}
def capture_failure():raise LookupError('secondary')
try:m.observe_resumption(broken(),None,lambda *a:None,None,lambda:None,result,lambda:None,capture_failure)
except ValueError as caught:assert caught is error
else:raise AssertionError('original lost')
assert stage['original_error_preserved'] and sys.getprofile() is None
rows.append({'case':'finalization_preserves_original_error','passed':True})
# The context capture module must remain distinct from the temporary profile callback.
child=(P/'qt_final_package_yields_native.py').read_text();tree=ast.parse(child)
assert 'context_observer, helpers = prefix.load_packet_helpers(plan)' in child
assert 'context_observer.capture(' in child and 'observer.capture(' not in child.replace('context_observer.capture(', '')
rows.append({'case':'context_helper_not_shadowed','passed':True})
# Exercise the same single walker callback with a phase box and exact expected names.
spec=importlib.util.spec_from_file_location('tail_profile_controls',P/'qt_package_tail_observer.py')
tail=importlib.util.module_from_spec(spec);spec.loader.exec_module(tail)
for mode,name,wanted in [('scripts_next','scripts','support'),('support_end','support',None),('non_import_StopIteration','support',None),('unobserved_exhaustion','support',None)]:
 feature=types.ModuleType('tail_control_feature');fg=vars(feature);fg.update(sys=sys,pyside_feature_dict={})
 target=selected_function(P/'external-evidence/qt-feature-import-feature.py-20261210.txt','feature_import',fg)
 lg={'__name__':'tail_control_loader','feature':feature}
 stage={};phase_box=dict(stage=stage,name=name);box={};snapshots=[];finder=object();original=StopIteration('owned source StopIteration')
 persist=lambda:snapshots.append(json.loads(json.dumps(stage)))
 onerror=m.make_import_error_callback({},box,(lg,fg),persist,phase_box=phase_box)
 def walker():
  if mode=='unobserved_exhaustion':return
  if mode=='non_import_StopIteration':
   try:raise original
   except Exception:onerror(name)
  else:
   target(name,None,None,())
   try:raise ModuleNotFoundError('owned miss',name=name)
   except ImportError:onerror(name)
  if wanted is not None:yield pkgutil.ModuleInfo(finder,wanted,True)
 observer=m.make_entry_observer(stage,lg,fg,plan['callback_codes'],{onerror.__code__},walker.__code__,persist,expected_name=name)
 box['observer']=observer
 result={'generator_resumptions_after_first_yield':0};caught=None
 try:returned=tail.resume_profiled(walker(),wanted,finder,observer,lambda:None,result,persist,stage,lambda:{'complete':True,'names':[]})
 except BaseException as exc:caught=exc
 assert sys.getprofile() is None and stage['profile_restored']
 if mode in ('scripts_next','support_end'):
  assert caught is None and len(stage['handled_errors'])==1 and stage['handled_errors'][0]['exception_name']==name
  assert len(stage['python_entries'])==len(stage['python_returns'])==1
  assert (returned is None)==(wanted is None)
 elif mode=='unobserved_exhaustion':assert isinstance(caught,AssertionError)
 else:
  assert isinstance(caught,RuntimeError) and caught.__cause__ is original
  assert stage['handled_errors'][0]['exception_type']=='StopIteration'
 rows.append(dict(case=mode,passed=True,profile_restored=True))
paths=[Path(__file__),P/'qt_lazy_resumption_observer.py',P/'qt_final_package_yields_native.py',P/'qt_package_tail_observer.py',P/'external-evidence/qt-feature-import-feature.py-20261210.txt',P/'external-evidence/qt-feature-import-loader.py-20261210.txt']
report=dict(actor='root',role='pilot',complete=True,interpreter=sys.executable,version=sys.version,cases=rows,input_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},limit='Project CPython SDK-free synthetic walker and extracted selected function bodies only. No SDK module initialization,native callback acceptance,hook identity or runtime credit.')
(P/'qt-final-package-profile-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'complete':True,'cases':len(rows),'profile_restored':sys.getprofile() is None}))
