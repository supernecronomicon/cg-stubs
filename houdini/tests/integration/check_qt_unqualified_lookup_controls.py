"""SDK-free branch and exception controls; no native acceptance claims."""
from pathlib import Path
import importlib.util,json,pkgutil,types
P=Path(__file__).parent
child=P/'qt_first_unqualified_lookup_native.py'
spec=importlib.util.spec_from_file_location('lookup_packet',child);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[]
def case(name,run):
 run();rows.append(dict(name=name,passed=True))
def fixture():
 result=dict(unqualified_lookup=dict(lookup_attempted=False,resumption_attempted=False,handled_errors=[]),generator_resumptions_after_first_yield=6,first_package_yield={},qualified_package={})
 return result,lambda:None,object()
def exercise(result,persist,finder,iterator,spec=None,capture=None,guard=None):
 m.observe_lookup(iterator,lambda name:spec,guard or (lambda:dict(passed=True)),finder,result,persist,capture or (lambda:dict(complete=True,count=0,names=[])))
def present():
 r,p,f=fixture()
 class Never:
  def __next__(self):raise AssertionError('forbidden resumption')
 exercise(r,p,f,Never(),types.SimpleNamespace(loader=None,origin='observed',submodule_search_locations=None))
 assert not r['unqualified_lookup']['resumption_attempted'] and r['generator_resumptions_after_first_yield']==6
 assert r['unqualified_lookup']['spec']['origin']=='observed'
case('present_spec_fences_execution',present)
def continuation():
 r,p,f=fixture();callback=m.diagnostic_callback(r,p)
 def it():
  try:raise ModuleNotFoundError('miss',name='QtAsyncio')
  except ImportError:callback('QtAsyncio')
  yield pkgutil.ModuleInfo(f,'QtBluetooth',False)
  raise AssertionError('forbidden second resumption')
 exercise(r,p,f,it())
 assert r['generator_resumptions_after_first_yield']==7 and len(r['unqualified_lookup']['handled_errors'])==1
 assert r['unqualified_lookup']['next_yield']['name']=='QtBluetooth'
case('none_spec_expected_error_one_yield',continuation)
def callback_rejection(error,name,identity=False):
 r,p,f=fixture();r['unqualified_lookup']['resumption_attempted']=True
 try:
  try:raise error
  except BaseException:m.diagnostic_callback(r,p)(name)
 except BaseException as caught:
  assert caught is error if identity else type(caught) is AssertionError
 else:raise AssertionError('unexpected continuation')
 assert r['unqualified_lookup']['handled_errors'][0]['exception_type']==type(error).__name__
case('non_import_error_identity_preserved',lambda:callback_rejection(RuntimeError('original'),'QtAsyncio',True))
case('other_import_error_rejected_after_capture',lambda:callback_rejection(ImportError('other',name='QtAsyncio'),'QtAsyncio'))
case('unexpected_error_name_rejected',lambda:callback_rejection(ModuleNotFoundError('other',name='nested'),'QtAsyncio'))
case('unexpected_callback_package_rejected',lambda:callback_rejection(ModuleNotFoundError('miss',name='QtAsyncio'),'other'))
def failed_next(capture_failure=False):
 r,p,f=fixture();error=StopIteration('exhausted')
 class Interrupted:
  def __next__(self):raise error
 def capture():
  if capture_failure:raise RuntimeError('capture')
  return dict(complete=True,count=1,names=['partial'])
 try:exercise(r,p,f,Interrupted(),capture=capture)
 except StopIteration as caught:assert caught is error
 else:raise AssertionError('failure suppressed')
 assert r['generator_resumptions_after_first_yield']==7 and r['first_package_yield']['generator_resumed_after_package']
 stage=r['unqualified_lookup'];assert stage['exception_type']=='StopIteration'
 if capture_failure:assert stage['original_error_preserved']
 else:assert stage['module_additions']['names']==['partial']
case('early_exhaustion_partial_effects_retained',failed_next)
case('capture_failure_preserves_original',lambda:failed_next(True))
def incomplete():
 r,p,f=fixture()
 try:exercise(r,p,f,iter(()),types.SimpleNamespace(loader=None,origin=None,submodule_search_locations=None),capture=lambda:dict(complete=False))
 except AssertionError:pass
 else:raise AssertionError('incomplete capture accepted')
 assert r['unqualified_lookup']['module_additions']['complete'] is False
case('incomplete_effect_capture_rejects_success',incomplete)
def guard_refusal():
 r,p,f=fixture()
 try:exercise(r,p,f,iter(()),guard=lambda:dict(passed=False))
 except AssertionError:pass
 else:raise AssertionError('guard ignored')
 assert not r['unqualified_lookup']['lookup_attempted']
case('guard_failure_before_lookup',guard_refusal)
report=dict(complete=True,controls=rows,passed=len(rows),limit='SDK-free controls only;not native lookup or Qt behavior.')
(P/'qt-first-unqualified-lookup-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
