"""SDK-free controls for actual bounded NanoVDB dispatch, retention and cleanup."""
from pathlib import Path
import array,ast,builtins,hashlib,json,math,struct,sys,types
P=Path(__file__).parent;R=Path.cwd()
child=P/'nanovdb_buffer_native_v4.py';planfile=P/'nanovdb-buffer-v4-inputs-20261208.json';plan=json.loads(planfile.read_text()) if planfile.exists() else json.loads((P/'nanovdb-buffer-evidence.json').read_text())['control_fixture_plan']
tree=ast.parse(child.read_text());shared=R/'houdini/tests/integration/geometry_attribute_buffer_native.py'
if not shared.exists(): shared=Path(__file__).with_name('geometry_attribute_buffer_native.py')
ns=dict(array=array,hashlib=hashlib,math=math,struct=struct,memoryview=memoryview)
for source,names in [(ast.parse(shared.read_text()),{'payload_bytes','safe_value','clear_geometry'}),(tree,{'PrerequisiteUnavailable','configuration_value','check_configuration','validate_request','bounded_serialized','nano_fixture','close_owned','bounded_sop'})]:
 nodes=[n for n in source.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in names];assert len(nodes)==len(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(child),'exec'),ns)
results=[]
def record(name,passed):
 assert passed,name
 results.append({'name':name,'passed':True})
class Opaque:
 def __repr__(self):raise AssertionError('opaque repr')
 def __iter__(self):raise AssertionError('opaque iteration')
 def __eq__(self,other):raise AssertionError('opaque equality')
class Vector2(list):
 def __init__(self,items=(0.0,0.0)):super().__init__(float(x)for x in items)
class Vector3(Vector2):pass
class Vector4(Vector2):pass
class MenuParmTemplate:
 def __init__(self,tokens=()):self.tokens=tokens
 def menuItems(self):return self.tokens
class ToggleParmTemplate:
 def defaultValue(self):return False
class FolderParmTemplate:
 def parmTemplates(self):return ()
class PlainTemplate:pass
class FloatParmTemplate(PlainTemplate):pass
class IntParmTemplate(PlainTemplate):pass
class StringParmTemplate(PlainTemplate):pass
class EnumValue:
 def name(self):return 'Float'
 def __eq__(self,other):return type(other)is EnumValue
class ImageLayer:
 def close(self):return None
class DetachedAttrib(ImageLayer):pass
class NanoVDB:
 mode='normal';handles=[];setters=0
 def __init__(self,frozen=False):
  self.frozen=frozen;self.raw=b'\x00\xffSDK-free-fake\x80';self.close_calls=0;self.index=len(self.handles);self.handles.append(self)
 def close(self):
  self.close_calls+=1
  if self.mode=='fatal_cleanup'and self.index in(0,2):raise KeyboardInterrupt('close fixture')
 def freeze(self):
  if self.mode=='alias_source':return self
  if self.mode=='alias_prior_clone'and self.frozen is False and len(self.handles)>1:return self.handles[-1]
  return None if self.mode=='missing_clone'else NanoVDB(True)
 def onCPU(self):return True
 def onGPU(self):return False
 def isFrozen(self):return self.frozen
 def channelCount(self):return 1
 def leafCount(self):return 1 if self.mode=='nonempty_nano'else 0
 def resolution(self):return (0,0,0)
 def voxelSize(self):return Vector3((1,1,1))
 def vdbType(self):return EnumValue()
 def rawNanoVDB(self):
  if self.mode=='bad_raw'and not self.frozen:return b''
  return self.raw
 def setFromRawNanoVDB(self,value):
  type(self).setters+=1
  if self.setters==1 and self.mode=='ordinary_first':raise ValueError('setter fixture')
  if self.setters==1 and self.mode=='fatal_first':raise KeyboardInterrupt('setter fixture')
  self.raw=ns['payload_bytes'](value)
class VDB:
 def activeVoxelCount(self):return 1 if NanoVDB.mode=='nonempty_sop'or(NanoVDB.mode=='mutated_sop'and len(NanoVDB.handles)>0)else 0
 def indexToPos(self,index):assert index==(0,0,0);return Vector3((0,0,0))
 def resolution(self):return (0,0,0)
 def voxelSize(self):return Vector3((1,1,1))
 def vdbType(self):return EnumValue()
 def stringAttribValue(self,name):assert name=='name';return 'density'
class Geometry:
 instances=[]
 def __init__(self):self.values=();self.clears=0;self.instances.append(self)
 def prims(self):return self.values
 def points(self):return ()
 def pointAttribs(self):return ()
 def primAttribs(self):return ()
 def vertexAttribs(self):return ()
 def intrinsicNames(self):return ('memoryusage',)
 def intrinsicValue(self,name):assert name=='memoryusage';return 2*1024*1024 if NanoVDB.mode=='large_sop'else 1000
 def clear(self):self.clears+=1;self.values=()
class ParmTemplateGroup:
 def __init__(self,templates):self.templates=templates
 def entries(self):return tuple(self.templates)
class OpNodeType:
 def __init__(self,templates):self.templates=templates
 def parmTemplateGroup(self):return ParmTemplateGroup(self.templates)
class SopNodeType(OpNodeType):pass
prior=json.loads(Path(plan['metadata_result']['path']).read_text())['metadata'] if 'metadata_result' in plan else json.loads((P/'nanovdb-buffer-evidence.json').read_text())['metadata_measurement']['metadata']
def templates_for(index):
 templates=[]
 for row in prior[index]['templates']:
  cls=row['class'];name=row['name']
  if cls=='MenuParmTemplate':item=MenuParmTemplate(tuple(x['prefix']for x in row['menu_items']['prefix']))
  elif cls=='ToggleParmTemplate':item=ToggleParmTemplate()
  elif cls=='FolderParmTemplate':item=FolderParmTemplate()
  elif cls=='FloatParmTemplate':item=FloatParmTemplate()
  elif cls=='IntParmTemplate':item=IntParmTemplate()
  elif cls=='StringParmTemplate':item=StringParmTemplate()
  else:item=PlainTemplate()
  item.name=lambda name=name:name
  item.numComponents=lambda count=row['components']:count
  templates.append(item)
 return templates
class Verb:
 def __init__(self,index,mode):
  self.index=index;self.mode=mode;self.configures=0;self.executions=0;self.templates=templates_for(index)
  self.values={'ngrids':(),'source':0,'voxelsize':0.1,'size':Vector3((1,1,1)),'center':Vector3((0,0,0))}if index==0 else {'numprims':({'primitive#':'','outtype#':1,'optional#':0,'f1_def#':1.0,'f2_def#':Vector2((1,1)),'f3_def#':Vector3((1,1,1)),'f4_def#':Vector4((1,1,1,1)),'i_def#':0},),'densifyvdb':0,'precision':1,'setprecision':0}
  if mode=='opaque_defaults':self.values['unexpected']=Opaque()
 def minNumInputs(self):return 0
 def parms(self):return self.values
 def setParms(self,mapping):
  self.configures+=1;templates={t.name():t for t in self.templates}
  def convert(mapping):
   result={}
   for key,value in mapping.items():
    template=templates[key]
    if type(value)is list:value=tuple(convert(x)for x in value)
    elif type(value)is tuple:value=Vector3(value)
    elif type(template)is MenuParmTemplate:
     if type(value)is not int or not 0<=value<len(template.menuItems()):raise ValueError('Parameter '+key+' is not of type integer.')
    elif type(value)is bool:value=int(value)
    result[key]=value
   return result
  self.values.update(convert(mapping))
  if self.index==1 and self.mode=='wrong_config':self.values['densifyvdb']=1
 def execute(self,*args):
  self.executions+=1
  if self.mode=='execute_rejected':raise ValueError('producer fixture')
  if self.index==0:
   geo,inputs=args;assert type(geo)is Geometry and inputs==[];geo.values=(VDB(),);return None
  assert len(args)==1 and set(args[0])=={'geometry'}and type(args[0]['geometry'])is Geometry
  first=NanoVDB();second=NanoVDB()if self.mode in('distinct_aliases','wrong_alias')else first
  return {('density'if self.mode=='old_semantic_alias'else'layer'):first,('wrong'if self.mode=='wrong_alias'else'0'):second}
class SopVerb(Verb):pass
class CopVerb(Verb):pass
class OpNodeTypeCategory:
 def __init__(self,verb):self.verb=verb
 def nodeVerb(self,name):return None if self.verb.mode=='missing_verb'else self.verb
 def nodeTypes(self):return {plan['verbs'][self.verb.index]['name']:(SopNodeType if self.verb.index==0 else OpNodeType)(self.verb.templates)}
class FakeRoot:
 def __truediv__(self,name):return self
 def write_text(self,text):self.text=text
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');block=next(n for n in main.body if isinstance(n,ast.Try));start=next(i for i,n in enumerate(block.body)if isinstance(n,ast.Assert)and ast.unparse(n.test).startswith('builtins.memoryview'))
code=compile(ast.Module(body=block.body[start:],type_ignores=[]),str(child),'exec');cleanup=compile(ast.Module(body=block.finalbody,type_ignores=[]),str(child),'exec');register=next(n for n in main.body if isinstance(n,ast.FunctionDef)and n.name=='register')
def exercise(mode):
 NanoVDB.mode=mode;NanoVDB.handles=[];NanoVDB.setters=0;Geometry.instances=[]
 verbs=[SopVerb(0,mode),CopVerb(1,mode)]
 hou=types.SimpleNamespace(Vector2=Vector2,Vector3=Vector3,Vector4=Vector4,MenuParmTemplate=MenuParmTemplate,FloatParmTemplate=FloatParmTemplate,IntParmTemplate=IntParmTemplate,StringParmTemplate=StringParmTemplate,ToggleParmTemplate=ToggleParmTemplate,FolderParmTemplate=FolderParmTemplate,OpNodeTypeCategory=OpNodeTypeCategory,ParmTemplateGroup=ParmTemplateGroup,SopVerb=SopVerb,CopVerb=CopVerb,SopNodeType=SopNodeType,OpNodeType=OpNodeType,Geometry=Geometry,VDB=VDB,NanoVDB=NanoVDB,EnumValue=EnumValue,ImageLayer=ImageLayer,DetachedAttrib=DetachedAttrib,vdbType=types.SimpleNamespace(Float=EnumValue()),sopNodeTypeCategory=lambda:OpNodeTypeCategory(verbs[0]),copNodeTypeCategory=lambda:OpNodeTypeCategory(verbs[1]),node=lambda path:types.SimpleNamespace(children=lambda:()))
 counter=[0]
 def capture(entries,observed,*args):
  index=counter[0];counter[0]+=1;observed.update(json.loads(json.dumps(prior[index])))
  if mode=='changed_metadata':observed['templates'][0]['name']='changed'
 actual_plan=json.loads(json.dumps(plan))
 if mode=='wrong_second_menu':actual_plan['menu_choices'][1]['precision']='b16'
 result={'complete':False,'observations':[],'owned_handles':[],'unowned_none_results':[],'cleanup':{'attempts':[],'completed':False},'fixture_execution_attempts':0,'target_calls_attempted':0}
 local={**ns,'hou':hou,'result':result,'plan':actual_plan,'owned':[],'owned_ids':set(),'views':[],'cleanup_errors':[],'builtins':builtins,'sys':sys,'before_scene':(),'before_contexts':(),'pdg':types.SimpleNamespace(GraphContext=types.SimpleNamespace(names=lambda:())),'signal':types.SimpleNamespace(alarm=lambda n:None),'root':FakeRoot(),'json':json,'prior_metadata':prior,'capture_templates':capture,'m_namespace':{'metadata_value':None,'bounded_strings':None}}
 exec(compile(ast.Module(body=[register],type_ignores=[]),str(child),'exec'),local)
 try:exec(code,local)
 except BaseException as error:result['control_error_type']=type(error).__name__
 exec(cleanup,local);json.loads(local['root'].text)
 return result,verbs,NanoVDB.handles[:],Geometry.instances[:]
normal,verbs,handles,geometries=exercise('normal')
record('normal_four_forms_exact_serialization_input_and_original_preserved',normal['complete']and normal['target_calls_attempted']==4 and all(x['passed']and x['original_preserved']for x in normal['observations']))
record('one_sop_one_cop_and_both_configurations_verified',sum(v.executions for v in verbs)==2 and sum(v.configures for v in verbs)==2 and all(x['configuration_verified']for x in normal['setup']['verbs']))
record('alias_dedup_all_five_nano_handles_closed_geometry_cleared_view_released',len(handles)==5 and all(x.close_calls==1 for x in handles)and geometries[0].clears==1 and len(normal['cleanup']['attempts'])==7)
for mode in ('missing_verb','changed_metadata','opaque_defaults','wrong_config','wrong_second_menu'):
 result,verbs,handles,geometries=exercise(mode)
 record(mode+'_before_any_execution_or_target',not result['complete']and result['target_calls_attempted']==0 and all(v.executions==0 for v in verbs)and handles==[]and geometries==[])
 if mode!='wrong_config':record(mode+'_before_any_configuration',all(v.configures==0 for v in verbs))
for mode in ('nonempty_sop','large_sop'):
 result,verbs,handles,geometries=exercise(mode)
 record(mode+'_retained_after_one_sop_before_cop_or_target_and_clear',not result['complete']and verbs[0].executions==1 and verbs[1].executions==0 and result['target_calls_attempted']==0 and geometries[0].clears==1)
for mode in ('wrong_alias','old_semantic_alias','nonempty_nano','bad_raw','mutated_sop','alias_source'):
 result,verbs,handles,geometries=exercise(mode)
 record(mode+'_retained_before_target_all_outputs_closed',not result['complete']and result['target_calls_attempted']==0 and all(x.close_calls==1 for x in handles)and geometries[0].clears==1)
alias_prior,verbs,handles,geometries=exercise('alias_prior_clone')
record('prior_clone_alias_cannot_gain_additional_calls',not alias_prior['complete']and alias_prior['target_calls_attempted']==1 and len(handles)==2 and all(x.close_calls==1 for x in handles))
ordinary,verbs,handles,geometries=exercise('ordinary_first')
record('ordinary_target_failure_continues_other_fresh_cases',not ordinary['complete']and len(ordinary['observations'])==4 and sum(x['passed']for x in ordinary['observations'])==3 and ordinary['target_calls_attempted']==4 and all(x.close_calls==1 for x in handles))
fatal,verbs,handles,geometries=exercise('fatal_first')
record('fatal_target_stops_and_cleans_all',not fatal['complete']and fatal['control_error_type']=='KeyboardInterrupt'and fatal['target_calls_attempted']==1 and all(x.close_calls==1 for x in handles)and geometries[0].clears==1)
aliases,verbs,handles,geometries=exercise('distinct_aliases')
record('distinct_alias_wrappers_closed_once',aliases['complete']and len(handles)==6 and all(x.close_calls==1 for x in handles))
cleanup_result,verbs,handles,geometries=exercise('fatal_cleanup')
record('multiple_fatal_cleanup_does_not_skip_later_owned_cleanup',not cleanup_result['complete']and len(cleanup_result['cleanup_error_types'])==2 and all(x.close_calls==1 for x in handles)and geometries[0].clears==1)
for label,value,valid in [('bytes',b'fake',True),('empty',b'',False),('large',b'x'*(1024*1024+1),False),('opaque',Opaque(),False)]:
 row={};actual=True
 try:ns['bounded_serialized'](types.SimpleNamespace(rawNanoVDB=lambda:value),row)
 except BaseException:actual=False
 record('raw_'+label+'_type_size_and_bounded_prefix',actual is valid and row['type']==type(value).__name__ and len(row.get('prefix_hex',''))<=32)
 json.dumps(row,allow_nan=False)
vector_hou=types.SimpleNamespace(Vector2=Vector2,Vector3=Vector3,Vector4=Vector4)
original_tree=ast.parse((P/'nanovdb_buffer_native.py').read_text())
original_function=next(n for n in original_tree.body if isinstance(n,ast.FunctionDef)and n.name=='configuration_value')
old_ns=dict(ns)
exec(compile(ast.Module(body=[original_function],type_ignores=[]),str(P/'nanovdb_buffer_native.py'),'exec'),old_ns)
same_synthetic_defaults=CopVerb(1,'normal').values
old_observed={};old_rejected=False
try:old_ns['configuration_value'](same_synthetic_defaults,old_observed,vector_hou,ns['safe_value'])
except AssertionError:old_rejected=True
record('old_observer_rejects_same_complete_synthetic_vector4_default',old_rejected and old_observed['type']=='dict')
correct_observed={};ns['configuration_value'](same_synthetic_defaults,correct_observed,vector_hou,ns['safe_value'])
record('corrected_observer_accepts_same_complete_synthetic_default_fixture',correct_observed['type']=='dict'and len(correct_observed['items'])==len(same_synthetic_defaults))
for label,value in [('nonfinite',Vector4((1,float('nan'),1,1))),('opaque',Opaque())]:
 observed={};rejected=False
 try:ns['configuration_value'](value,observed,vector_hou,ns['safe_value'])
 except AssertionError:rejected=True
 json.dumps(observed,allow_nan=False)
 record('corrected_observer_still_refuses_'+label,rejected and observed['type']==type(value).__name__)
record('actual_nested_four_component_default_retained',any(x.get('name')=='f4_def#' and x.get('type')=='Vector4' and x.get('components')==[1.0]*4 for x in next(x for x in normal['setup']['verbs'][1]['defaults']['items'] if x['name']=='numprims')['items'][0]['items']))
domain_hou=types.SimpleNamespace(MenuParmTemplate=MenuParmTemplate,FloatParmTemplate=FloatParmTemplate,StringParmTemplate=StringParmTemplate,ToggleParmTemplate=ToggleParmTemplate,FolderParmTemplate=FolderParmTemplate)
menu_cases=[(0,'class#',2,'fog volume'),(0,'type#',0,'float'),(0,'precision#',0,'single'),(1,'outtype#',6,'floatvdb'),(1,'precision',2,'b32')]
for index,name,value,token in menu_cases:
 verb=(SopVerb if index==0 else CopVerb)(index,'normal');templates={t.name():t for t in verb.templates}
 for label,request,valid in [('string',token,False),('index',value,True),('bool',True,False),('out_of_range',1000,False)]:
  actual=True;observed={}
  try:ns['validate_request']({name:request},templates,{name:token},domain_hou,observed)
  except(AssertionError,TypeError):actual=False
  record(name+'_'+label+'_domain_'+str(valid),actual is valid)
 old_rejected=False
 try:verb.setParms({name:token})
 except ValueError:old_rejected=True
 record(name+'_fake_refuses_old_string_without_coercion',old_rejected)
 verb.setParms({name:value})
 record(name+'_fake_preserves_exact_integer_wire_value',type(verb.parms()[name])is int and verb.parms()[name]==value)
 # Configuration readback must not accept strings or bool as integer menu values.
 for label,actual in [('token',token),('bool',True)]:
  rejected=False
  try:ns['check_configuration']({name:actual},{name:value},templates,domain_hou)
  except AssertionError:rejected=True
  record(name+'_readback_refuses_'+label,rejected)
verb=SopVerb(0,'normal');templates={t.name():t for t in verb.templates}
for label,requested in [('unknown_key',{'unknown':1}),('wrong_float',{'voxelsize':1}),('wrong_arity',{'size':(1.0,1.0)}),('wrong_toggle',{'enable#':1}),('wrong_string',{'name#':2}),('wrong_folder',{'ngrids':{}}),('wrong_source',{'source':1})]:
 observed={};rejected=False
 try:ns['validate_request'](requested,templates,plan['menu_choices'][0],domain_hou,observed)
 except(AssertionError,TypeError):rejected=True
 record(label+'_request_refused_before_mutation',rejected)
template=templates['voxelsize'];template.numComponents=lambda:Opaque()
observed={};rejected=False
try:ns['validate_request']({'voxelsize':1.0},templates,{},domain_hou,observed)
except AssertionError:rejected=True
json.dumps(observed,allow_nan=False)
record('opaque_template_component_count_refused_with_serializable_type_retained',rejected and observed['leaves'][0]['components_type']=='Opaque'and 'components'not in observed['leaves'][0])
report={'passed':True,'SDK_imported':False,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),'shared_helper_sha256':hashlib.sha256(shared.read_bytes()).hexdigest(),'completed':f'{len(results)}/{len(results)}','controls':results,'native_usage_credit':0,'limits':['Fake bytes used only in SDK-free Python controls; never native payloads. Actual dispatch/configuration/size/ownership/cleanup paths are exercised, not native availability. Pinned metadata traversal reused with its separate 23/23 controls; these dispatch fixtures inject retained template metadata.']}
(P/'nanovdb-buffer-v4-controls-20261208.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'completed':report['completed'],'SDK_imported':False}))
