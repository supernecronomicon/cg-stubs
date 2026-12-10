"""SDK-free partial-import and no-resumption controls for the qualified package step."""
from pathlib import Path
import hashlib,json,pkgutil,runpy,types
P=Path(__file__).parent;child=P/'qt_asyncio_qualified_native.py';fn=runpy.run_path(str(child))['observe_qualified_package'];rows=[]
def exercise(case,name='QtAsyncio',ispkg=True,fail=None,error=None,capture_failure=False,capture_complete=True):
 state={};saved=[];events=[];added=set();info=pkgutil.ModuleInfo(object(),name,ispkg)
 def persist():saved.append(json.loads(json.dumps(state)))
 def resolve(i,q,s):
  events.append('resolve')
  if fail=='resolve':raise ValueError('controlled provider mismatch')
  return dict(path=q,sha256='test')
 def load(q):
  events.append('import');added.add('PartialDependency')
  if fail=='import':raise ImportError('controlled import failure')
  if fail=='interrupt':raise KeyboardInterrupt('controlled interruption')
  return types.ModuleType(q)
 def verify(module):
  events.append('verify');added.add('RelativeProvider')
  if fail=='verify':raise AssertionError('controlled relative provider mismatch')
  return {'package':{'path':module.__name__,'sha256':'test'}}
 def capture():
  events.append('capture')
  if capture_failure:raise RuntimeError('controlled capture failure')
  return dict(count=len(added),names=sorted(added),complete=capture_complete)
 try:fn(info,resolve,load,verify,state,persist,capture)
 except BaseException as exc:
  assert error and type(exc).__name__==error,(case,type(exc).__name__);outcome=type(exc).__name__
 else:assert error is None;outcome='return'
 assert saved and state['qualified_package']['generator_resumed_after_package'] is False
 if fail=='resolve' or name!='QtAsyncio' or not ispkg:assert 'import' not in events
 if fail in ('import','interrupt'):
  assert state['qualified_package']['import_attempted'] and not state['qualified_package']['import_returned']
  assert state['qualified_package']['exception_type']==error
 if fail=='verify':assert state['qualified_package']['import_returned'] and 'providers_match' not in state['qualified_package']
 assert events[-1]=='capture'
 stage=state['qualified_package']
 if not capture_failure:
  assert stage['module_additions']['names']==sorted(added)
  assert stage['module_additions']['count']==len(added)
 if capture_failure and fail=='import':assert stage['original_error_preserved'] is True
 if not capture_complete:assert stage['module_additions']['complete'] is False
 rows.append(dict(case=case,passed=True,outcome=outcome,events=events,last_snapshot=saved[-1]))
exercise('qualified_package_return')
exercise('unexpected_package_name',name='Other',error='AssertionError')
exercise('nonpackage_refused',ispkg=False,error='AssertionError')
exercise('provider_refused_before_import',fail='resolve',error='ValueError')
exercise('import_failure_saved',fail='import',error='ImportError')
exercise('interruption_saved',fail='interrupt',error='KeyboardInterrupt')
exercise('relative_provider_failure_after_return',fail='verify',error='AssertionError')
exercise('added_modules_then_import_failure',fail='import',error='ImportError')
exercise('added_modules_then_verify_failure',fail='verify',error='AssertionError')
exercise('capture_failure_preserves_import_error',fail='import',capture_failure=True,error='ImportError')
exercise('incomplete_capture_rejects_success',capture_complete=False,error='AssertionError')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=dict(actor='root',role='pilot',passed=True,controlled_cases=len(rows),child_sha256=sha(child),controls_sha256=sha(__file__),rows=rows,limits='SDK-free injected qualified-import boundary only;no SDK/native imports or initializer safety/public-registration proof.')
(P/'qt-asyncio-qualified-controls-20261210.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(dict(passed=True,controlled_cases=len(rows))))
