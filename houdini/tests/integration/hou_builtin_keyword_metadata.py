"""Check builtin keyword metadata without calling the inspected targets."""
from pathlib import Path
import sys,types,json,hashlib,inspect,ctypes,_ctypes,sysconfig,importlib.abc,argparse,re
parser=argparse.ArgumentParser(description='Check the noncalling builtin keyword classifier in a managed environment.')
parser.add_argument('output',type=Path)
parser.add_argument('--generator-sha256',required=True)
options=parser.parse_args()
assert not options.output.exists()
R=Path(__file__).resolve().parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(R/'houdini/stubgen_houdini.py')==options.generator_sha256
class DenySDK(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0]in{'hou','_hou','_houshfs','pdg','_pdg','PySide6','shiboken6'}:raise AssertionError('SDK import forbidden')
sys.meta_path.insert(0,DenySDK());sys.path.insert(0,str(R/'houdini'));import stubgen_houdini as g
assert Path(g.__file__).resolve()==R/'houdini/stubgen_houdini.py';assert sys.prefix!=sys.base_prefix and '/uv/python/'in sys.base_prefix;cfg=Path(sys.prefix)/'pyvenv.cfg';assert 'include-system-site-packages = false'in cfg.read_text()
owned={};target=owned.update
try:inspect.signature(target)
except ValueError:pass
else:raise AssertionError('Expected unavailable signature')
assert g.rejects_keywords(target)is False and owned=={}
original_signature=inspect.signature;api=ctypes.pythonapi;original_getter=api.PyCFunction_GetFlags;original_argtypes=original_getter.argtypes;original_restype=original_getter.restype
getter=api["PyCFunction_GetFlags"];getter.argtypes=[ctypes.py_object];getter.restype=ctypes.c_int
rows=[];real_queries=[]
items=[('dict.update',target,False),('dict.pop',owned.pop,True),('list.append',[].append,True),('list.clear',[].clear,True),('len',len,True),('print',print,False),('max',max,False),('dict.fromkeys',dict.fromkeys,True)]
def unavailable(obj):raise ValueError('controlled unavailable signature')
try:
 for name,func,want in items:
  assert type(func)is types.BuiltinFunctionType
  flags=getter(func);real_queries.append({'target':name,'flags':flags})
  inspect.signature=unavailable
  got=g.rejects_keywords(func);assert got==want,(name,flags,got,want)
  rows.append({'case':'forced_signature_unavailable:'+name,'expected':want,'actual':got,'actual_flags':flags})
  inspect.signature=original_signature
  try:signature=original_signature(func)
  except(ValueError,TypeError):continue
  expected=all(p.kind is inspect.Parameter.POSITIONAL_ONLY for p in signature.parameters.values());assert g.rejects_keywords(func)==expected;rows.append({'case':'existing_signature:'+name,'expected':expected,'actual':expected})
 assert owned=={}
 class Trap:
  calls=0
  def __call__(self,*args,**kwargs):self.calls+=1;raise AssertionError('Target must not execute')
 trap=Trap();inspect.signature=unavailable;assert g.rejects_keywords(trap)is False and trap.calls==0;rows.append({'case':'nonbuiltin_target_trap','expected':False,'actual':False})
 class FakeFlags:
  def __init__(self,value=None,error=None):self.value=value;self.error=error;self.calls=0
  def __call__(self,func):
   assert func is target;self.calls+=1
   if self.error:raise self.error
   return self.value
 for name,value,error in [('unknown_bit',0x4000,None),('method_without_keywords',0x201,None),('method_fastcall_without_keywords',0x280,None),('method_valid_keywords_unsupported',0x282,None),('negative',-1,None),('no_convention',0,None),('combined_conventions',0xC,None),('wrong_type','unsupported',None),('api_error',None,SystemError('controlled metadata failure'))]:
  fake=FakeFlags(value,error)
  class FixedAPI:
   def __getitem__(self,name):
    assert name=='PyCFunction_GetFlags';return fake
  ctypes.pythonapi=FixedAPI();assert g.rejects_keywords(target)is False and fake.calls==1;assert fake.argtypes==[ctypes.py_object]and fake.restype is ctypes.c_int;rows.append({'case':name,'expected':False,'actual':False})
 class MissingAPI:
  def __getitem__(self,name):raise AttributeError('controlled unavailable API')
 ctypes.pythonapi=MissingAPI();assert g.rejects_keywords(target)is False;rows.append({'case':'missing_api','expected':False,'actual':False})
 assert owned=={} and trap.calls==0
finally:
 inspect.signature=original_signature;ctypes.pythonapi=api
assert inspect.signature is original_signature and ctypes.pythonapi is api and api.PyCFunction_GetFlags is original_getter
assert original_getter.argtypes==original_argtypes and original_getter.restype is original_restype
lib=Path(sysconfig.get_config_var('LIBDIR'))/sysconfig.get_config_var('LDLIBRARY');assert lib.is_file()
address=ctypes.cast(getter,ctypes.c_void_p).value
mapped=[]
for line in Path('/proc/self/maps').read_text().splitlines():
 fields=line.split(maxsplit=5);low,high=(int(x,16)for x in fields[0].split('-'))
 if address is not None and low<=address<high:
  assert len(fields)==6 and Path(fields[5]).is_file();mapped.append(Path(fields[5]))
assert len(mapped)==1
metadata_provider=mapped[0]
ctypes_origin=_ctypes.__spec__.origin
assert ctypes_origin=='built-in' or Path(ctypes_origin).is_file()
header=Path(sysconfig.get_path('include'))/'methodobject.h';header_text=header.read_text()
expected_constants={'METH_VARARGS':1,'METH_KEYWORDS':2,'METH_NOARGS':4,'METH_O':8,'METH_CLASS':0x10,'METH_STATIC':0x20,'METH_COEXIST':0x40,'METH_FASTCALL':0x80,'METH_METHOD':0x200}
for name,value in expected_constants.items():
 match=re.search(r'#\s*define\s+'+name+r'\s+(0x[0-9a-fA-F]+)\b',header_text);assert match and int(match.group(1),16)==value,name
providers={str(p):sha(p)for p in(Path(ctypes.__file__),lib,cfg,metadata_provider,Path(sys.executable),header)}
if ctypes_origin!='built-in':providers[ctypes_origin]=sha(ctypes_origin)

report={'passed':True,'generator_sha256':sha(R/'houdini/stubgen_houdini.py'),'exercise_sha256':sha(__file__),'interpreter':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'version':sys.version,'include_system_site_packages':False,'providers':providers,'ctypes_extension_origin':ctypes_origin,'metadata_getter_mapped_provider':str(metadata_provider),'actual_builtin_metadata':real_queries,'controls':rows,'owned_dictionary_changed':False,'nonbuiltin_target_calls':0,'global_identities_restored':True,'shared_getter_signature_unchanged':True,'method_flag_constants':expected_constants,'SDK_imports':0,'native_runs':0,'newly_typed':0,'existing_signature_improvements':0,'limits':['Actual metadata queries are managed CPython standard-library builtins, not SDK builtin flags or SDK usage evidence.','Signature-unavailable and error branches include controlled local overrides; actual metadata cases are recorded separately.','No SDK cleanup, frontend, wheel build, installation or installed checker is run.']};out=options.output;assert sha(R/'houdini/stubgen_houdini.py')==options.generator_sha256;out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'controls':len(rows),'actual_builtin_metadata_targets':len(real_queries),'owned_dictionary_changed':False}))
