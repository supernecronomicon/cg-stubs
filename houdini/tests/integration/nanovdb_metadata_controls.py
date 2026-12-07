"""Exercise actual bounded NanoVDB metadata traversal and dispatch without SDK."""
from pathlib import Path
import ast,hashlib,json,math,types
P=Path(__file__).parent;child=P/'nanovdb_metadata_native.py'
helper=Path.cwd()/'houdini/tests/integration/detached_attrib_metadata_native.py'
if not helper.exists():helper=Path(__file__).with_name('detached_attrib_metadata_native.py')
ns={'math':math};tree=ast.parse(child.read_text())
for source,names in [(ast.parse(helper.read_text()),{'metadata_value','bounded_strings'}),(tree,{'capture_templates'})]:
 nodes=[n for n in source.body if isinstance(n,ast.FunctionDef)and n.name in names];assert len(nodes)==len(names)
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(child),'exec'),ns)
results=[]
def record(name,passed):
 assert passed,name
 results.append({'name':name,'passed':True})
class Opaque:
 def __repr__(self):raise AssertionError('opaque repr')
 def __bool__(self):raise AssertionError('opaque bool')
 def __eq__(self,other):raise AssertionError('opaque equality')
 def __iter__(self):raise AssertionError('opaque iteration')
class Fatal(BaseException):pass
class EnumValue:
 def __init__(self,value='MultiparmBlock'):self.value=value
 def name(self):return self.value
class ParmTemplate:
 def __init__(self,name='plain',failure=None):self.value=name;self.failure=failure
 def name(self):return self.value
 def label(self):
  if self.failure=='ordinary':raise ValueError('label fixture')
  if self.failure=='fatal':raise Fatal('fatal label fixture')
  return 'A parameter'
 def numComponents(self):return 1
class MenuParmTemplate(ParmTemplate):
 def defaultValue(self):return 0
 def menuItems(self):return ('vdb_float','vdb_vector')
 def menuLabels(self):return ('Float VDB','Vector VDB')
class FloatParmTemplate(ParmTemplate):
 def defaultValue(self):return (1.0,1.0,1.0)
class IntParmTemplate(MenuParmTemplate):pass
class StringParmTemplate(MenuParmTemplate):pass
class FolderParmTemplate(ParmTemplate):
 def __init__(self,children=(),name='numprims',default=1,kind=None):
  super().__init__(name);self.children=children;self.default=default;self.kind=EnumValue()if kind is None else kind
 def folderType(self):return self.kind
 def defaultValue(self):return self.default
 def parmTemplates(self):return self.children
hou=types.SimpleNamespace(FolderParmTemplate=FolderParmTemplate,EnumValue=EnumValue,
 FloatParmTemplate=FloatParmTemplate,IntParmTemplate=IntParmTemplate,
 StringParmTemplate=StringParmTemplate,MenuParmTemplate=MenuParmTemplate)
def capture(entries):
 observed={};error=None
 try:ns['capture_templates'](entries,observed,hou,ns['metadata_value'],ns['bounded_strings'])
 except BaseException as exc:error=type(exc).__name__
 json.dumps(observed,allow_nan=False)
 return observed,error
m,error=capture((FolderParmTemplate((MenuParmTemplate('signature#'),FloatParmTemplate('size#'))),))
record('multiparm_children_retained_with_path_count_type_and_default',error is None and [r['path']for r in m['templates']]==[[0],[0,0],[0,1]]and m['templates'][0]['folder_default']==1 and m['templates'][0]['folder_type_name']['prefix']=='MultiparmBlock'and m['templates'][1]['menu_items']['prefix'][0]['prefix']=='vdb_float'and not m['metadata_truncated'])
for label,value in [('wrong',7),('large','x'*10000),('opaque',Opaque())]:
 m,error=capture((ParmTemplate(value),))
 record('actual_name_'+label+'_retained_before_rejection',error=='AssertionError'and m['templates'][0]['name_type']==type(value).__name__ and m['templates'][0]['stage']=='name')
 if type(value)is str:record('large_name_prefix_bounded',len(m['templates'][0]['name_observation']['prefix'])==256 and m['templates'][0]['name_observation']['count']==10000)
for label in ('ordinary','fatal'):
 m,error=capture((ParmTemplate('first'),ParmTemplate('second',label)))
 record('prior_prefix_and_'+label+'_label_failure_retained',error==('ValueError'if label=='ordinary'else'Fatal')and len(m['templates'])==2 and m['templates'][0]['stage']=='completed'and m['templates'][1]['stage']=='label'and m['templates'][1]['error_type']==error)
for label,folder,field in [('wrong_kind',FolderParmTemplate(kind=Opaque()),'folder_type_class'),('wrong_kind_name',FolderParmTemplate(kind=EnumValue(7)),'folder_type_name'),('wrong_default',FolderParmTemplate(default=Opaque()),'folder_default_type'),('wrong_children',FolderParmTemplate(children=Opaque()),'children_type')]:
 m,error=capture((folder,));record('actual_'+label+'_retained_before_assertion',error=='AssertionError'and field in m['templates'][0])
cycle=FolderParmTemplate();cycle.children=(cycle,);m,error=capture((cycle,))
record('cycle_stops_at_depth8_and_retains_limit',error is None and len(m['templates'])==9 and m['templates'][-1]['depth']==8 and m['templates'][-1]['depth_limit_reached']and m['metadata_truncated'])
m,error=capture(tuple(ParmTemplate('value'+str(i))for i in range(10000)))
record('wide_scan_stops_at512_and_retains_total_count',error is None and m['entries_count']==10000 and len(m['templates'])==512 and m['node_limit_reached']and m['metadata_truncated'])
m,error=capture(Opaque());record('opaque_entries_no_protocol_and_type_retained',error=='AssertionError'and m['entries_type']=='Opaque')
# Compile the actual metadata-only dispatch; fake mutation methods fail if reached.
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');block=next(n for n in main.body if isinstance(n,ast.Try));start=next(i for i,n in enumerate(block.body)if isinstance(n,ast.Assign)and ast.unparse(n.targets[0])=="result['metadata']")
code=compile(ast.Module(body=block.body[start:],type_ignores=[]),str(child),'exec')
class ParmTemplateGroup:
 def entries(self):return (FolderParmTemplate((MenuParmTemplate('signature#'),)),)
 def entriesWithoutFolders(self):raise AssertionError('flattened query must not hide multiparm children')
class OpNodeType:
 def parmTemplateGroup(self):return ParmTemplateGroup()
class SopNodeType(OpNodeType):pass
class OpVerb:
 def minNumInputs(self):return 1
 def parms(self):return {'numprims':1,'signature1':'vdb_float'}
 def setParms(self,*a):raise AssertionError('configuration prohibited')
 def execute(self,*a):raise AssertionError('execution prohibited')
class CopVerb(OpVerb):pass
class SopVerb(OpVerb):pass
class OpNodeTypeCategory:
 def __init__(self,selection,mode):self.selection=selection;self.mode=mode
 def name(self):return self.selection['name']
 def nodeVerb(self,name):
  assert name==self.selection['name']
  if self.mode=='missing_verb':return None
  return (SopVerb if name=='vdb'else CopVerb)()
 def nodeTypes(self):
  if self.mode=='missing_node':return {}
  return {self.selection['name']:(SopNodeType if self.selection['name']=='vdb'else OpNodeType)()}
selections=[{'category_function':'sopNodeTypeCategory','name':'vdb','verb_class':'SopVerb','node_type_class':'SopNodeType'}, {'category_function':'copNodeTypeCategory','name':'geotolayer::2.0','verb_class':'CopVerb','node_type_class':'OpNodeType'}]
for mode in ('normal','missing_verb','missing_node'):
 actual_hou=types.SimpleNamespace(**vars(hou),OpNodeTypeCategory=OpNodeTypeCategory,OpNodeType=OpNodeType,SopNodeType=SopNodeType,CopVerb=CopVerb,SopVerb=SopVerb,ParmTemplateGroup=ParmTemplateGroup)
 actual_hou.sopNodeTypeCategory=lambda:OpNodeTypeCategory(selections[0],mode)
 actual_hou.copNodeTypeCategory=lambda:OpNodeTypeCategory(selections[1],mode)
 result={'metadata':{},'complete':False};local={**ns,'hou':actual_hou,'plan':{'verbs':selections},'result':result}
 exec(code,local);json.dumps(result,allow_nan=False)
 record('actual_two_verb_dispatch_'+mode+'_never_configures_or_executes',result['complete']and len(result['metadata'])==2 and all(('prerequisite_unavailable'in row)if mode!='normal'else row['captured_nodes']==2 for row in result['metadata']))
for forbidden in ('setParms','execute','cook','freeze','rawNanoVDB','setFromRawNanoVDB'):
 record('metadata_child_has_no_'+forbidden+'_call',not any(isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr==forbidden for n in ast.walk(tree)))
r={'passed':True,'SDK_imported':False,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),'metadata_helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),'completed':str(len(results))+'/'+str(len(results)),'controls':results,'native_usage_credit':0,'limits':['SDK-free controls exercise actual local traversal/dispatch bounds and retention,not native availability, valid producer parameters, memory bounds or target acceptance.']}
(P/'nanovdb-metadata-controls-20261208.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'passed':True,'completed':r['completed'],'SDK_imported':False}))
