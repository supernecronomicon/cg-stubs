"""SDK-free controls for one resolution and unconditional stop."""
from pathlib import Path
import importlib.util,json,types
P=Path(__file__).parent;spec=importlib.util.spec_from_file_location('resolution_packet',P/'qt_unqualified_resolution_native.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[]
def test(name,run):run();rows.append(dict(name=name,passed=True))
def exercise(find,guard=None,capture=None):
 r={};m.observe_resolution(find,guard or (lambda:dict(passed=True)),r,lambda:None,capture or (lambda:dict(complete=True,count=0,names=[])));return r

def present():
 calls=[]
 def find(name):calls.append(name);return types.SimpleNamespace(loader=object(),origin='observed',submodule_search_locations=['observed'])
 r=exercise(find)['unqualified_resolution'];assert calls==['QtAsyncio'] and r['lookup_returned'] and r['spec_present'] and not r['resumption_attempted'] and not r['target_import_attempted']
test('present_spec_one_lookup_no_execution',present)
def absent():
 calls=[]
 def find(name):calls.append(name);return None
 r=exercise(find)['unqualified_resolution'];assert calls==['QtAsyncio'] and r['lookup_returned'] and not r['spec_present'] and r['outcome']=='absent_spec_stopped' and not r['resumption_attempted']
test('absent_spec_unconditional_stop',absent)
def failed(capture_error=False):
 r={};error=ValueError('lookup');captures=[]
 def find(name):raise error
 def capture():
  captures.append(True)
  if capture_error:raise RuntimeError('capture')
  return dict(complete=True,count=1,names=['partial'])
 try:m.observe_resolution(find,lambda:dict(passed=True),r,lambda:None,capture)
 except ValueError as actual:assert actual is error
 else:raise AssertionError('lookup error suppressed')
 stage=r['unqualified_resolution'];assert stage['lookup_attempted'] and not stage['lookup_returned'] and stage['exception_type']=='ValueError' and captures==[True]
 if capture_error:assert stage['original_error_preserved']
 else:assert stage['module_additions']['names']==['partial']
test('lookup_exception_partial_effects',failed)
test('capture_failure_preserves_lookup_error',lambda:failed(True))
def incomplete():
 try:exercise(lambda name:None,capture=lambda:dict(complete=False))
 except AssertionError:pass
 else:raise AssertionError('incomplete capture accepted')
test('incomplete_capture_rejects_success',incomplete)
def guard():
 r={}
 def never(name):raise RuntimeError('lookup forbidden')
 try:m.observe_resolution(never,lambda:dict(passed=False),r,lambda:None,lambda:dict(complete=True))
 except AssertionError:pass
 else:raise AssertionError('guard ignored')
 assert not r['unqualified_resolution']['lookup_attempted']
test('guard_failure_before_lookup',guard)
def custom_cached_importer():
 class Custom:
  def find_spec(self,*args):raise RuntimeError('must never be invoked')
 r=dict(unqualified_resolution={})
 try:m.guard_resolution_paths(['/owned'],{'/owned':Custom()},'/cwd',[],type(None),r,lambda:None)
 except AssertionError:pass
 else:raise AssertionError('custom cache importer accepted')
 row=r['unqualified_resolution']['applicable_path_cache'][0]
 assert row['cache_present'] and row['cache_value_kind']=='Custom'
test('custom_cached_importer_refused_without_call',custom_cached_importer)
def cache_mutation():
 r=dict(unqualified_resolution={});entries=['','/missing'];cache={'/cwd':None}
 recheck=m.guard_resolution_paths(entries,cache,'/cwd',[],type(None),r,lambda:None)
 rows=r['unqualified_resolution']['applicable_path_cache'];assert rows[0]['effective_key']=='/cwd' and rows[0]['cache_value_kind']=='none' and rows[1]['cache_value_kind']=='absent'
 cache['/missing']=None
 try:recheck()
 except AssertionError:pass
 else:raise AssertionError('cache mutation accepted')
test('cached_none_distinguished_and_mutation_refused',cache_mutation)
report=dict(complete=True,passed=len(rows),controls=rows,limit='SDK-free only;no SDK import/runtime resolution acceptance.')
(P/'qt-unqualified-resolution-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
