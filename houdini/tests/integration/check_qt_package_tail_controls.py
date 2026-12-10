"""SDK-free finite tail controls, including refused resolution and partial effects."""
from pathlib import Path
import hashlib,importlib.util,json,pkgutil,types
P=Path(__file__).parent;path=P/'qt_package_tail_observer.py'
spec=importlib.util.spec_from_file_location('tail_controls',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[]
for mode in ('normal','unqualified_present','unexpected_spec','import_failure','wrong_next','missing_exhaustion','provider_mismatch'):
 finder=object();modules={};calls=[];resumptions=[];result={};persisted=[]
 pins=[dict(name=n,path='/sdk/'+n+'/__init__.py',sha256=n) for n in ('scripts','support')]
 info=lambda n:pkgutil.ModuleInfo(finder,n,True)
 if mode=='unqualified_present':modules['scripts']=types.ModuleType('scripts')
 error=ImportError('owned import failure')
 def resolve(i,q,row):
  pin=pins[0 if i.name=='scripts' else 1];return dict(path=pin['path'],sha256='wrong' if mode=='provider_mismatch' else pin['sha256'])
 def load(q):
  calls.append(q)
  if mode=='import_failure':modules['partial_import']=types.ModuleType('partial_import');raise error
  module=modules[q]=types.ModuleType(q);return module
 def verify(q,p,module,row):return p,True
 def find(name):return types.SimpleNamespace(loader=object(),origin='/unexpected') if mode=='unexpected_spec' else None
 def resume(iterator,name,wanted,row):
  resumptions.append(name)
  if mode=='wrong_next':return info('unexpected')
  if wanted is None:return info('extra') if mode=='missing_exhaustion' else None
  return info(wanted)
 caught=None
 try:m.observe_tail(info('scripts'),None,pins,finder,modules,resolve,load,verify,lambda:None,find,resume,result,lambda:persisted.append(True))
 except (AssertionError,ImportError) as exc:caught=exc
 stage=result['final_package_tail']
 if mode=='normal':
  assert caught is None and stage['complete'] and stage['iterator_exhausted']
  assert calls==['PySide6.scripts','PySide6.support'] and resumptions==['scripts','support']
 else:
  assert caught is not None and not stage['complete']
  if mode in ('unqualified_present','unexpected_spec'):assert resumptions==[]
  if mode=='import_failure':assert caught is error and 'partial_import' in stage['entries'][0]['module_additions']['names']
  if mode=='provider_mismatch':assert calls==[]
 assert persisted
 rows.append(dict(case=mode,passed=True))
# Retain the actual pre-import export; two equal replacements are insufficient.
for mode in ('retained_export','both_rebound','missing_export','wrong_provider'):
 source=types.ModuleType('shiboken6.Shiboken');support=types.ModuleType('PySide6.support');original=object()
 if mode!='missing_export':source.VoidPtr=original
 modules={'shiboken6.Shiboken':source};before={};after={};caught=None
 provider=lambda name,pin:(pin,mode!='wrong_provider')
 try:
  retained=m.retain_voidptr(modules,{'path':'/sdk/native','sha256':'pinned'},provider,vars,before,lambda:None)
  support.VoidPtr=original
  if mode=='both_rebound':source.VoidPtr=support.VoidPtr=object()
  passed=m.verify_voidptr(modules,support,retained,{'path':'/sdk/native','sha256':'pinned'},provider,vars,after,lambda:None)
 except AssertionError as exc:caught=exc
 if mode=='retained_export':assert caught is None and passed and before['captured_before_support_import']
 elif mode=='both_rebound':assert caught is None and not passed and not after['original_export_preserved'] and not after['support_export_is_retained']
 else:assert caught is not None
 rows.append(dict(case=mode,passed=True))
report=dict(passed=True,sdk_executed=False,cases=rows,helper_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
(P/'qt-package-tail-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
