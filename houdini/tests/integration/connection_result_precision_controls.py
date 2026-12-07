from pathlib import Path
import ast,hashlib,json,math,types
P=Path(__file__).resolve().parent;child=P/'connection_result_precision_native.py';tree=ast.parse(child.read_text());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ['snapshot','measure','cleanup_owned']];assert len(nodes)==3;ns={'math':math};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(child),'exec'),ns);snapshot,measure,cleanup=(ns[x]for x in ['snapshot','measure','cleanup_owned']);marker=object();controls=[]
def record(name,passed):assert passed,name;controls.append(name)
for name,value in [('tuple_instead_of_list',((marker,0,0),)),('empty_list',[]),('wrong_tuple_size',[(marker,0)]),('wrong_item_identity',[(object(),0,0)]),('boolean_index',[(marker,True,0)]),('float_index',[(marker,0.0,0)]),('wrong_index_value',[(marker,2,0)]),('wrong_name_type',[(marker,0,'input1')]),('wrong_name_value',[(marker,'bad','input1')]),('nonfinite',[(marker,float('nan'),0)]),('opaque_component',[(marker,object(),0)])]:
 row={};measure(row,lambda:value,marker,'name'in name,lambda:('output1','input1'));record(name,row['measurement_completed']and not row['passed']and row.get('returned_normally')and 'result_snapshot'in row)
row={};measure(row,lambda:[(marker,0,0)],marker,False,lambda:None);record('good_indices',row['passed'])
row={};measure(row,lambda:[(marker,'output1','input1')],marker,True,lambda:('output1','input1'));record('good_names',row['passed'])
def fail():raise ValueError('ordinary synthetic failure')
row={};measure(row,fail,marker,False,lambda:None);record('ordinary_failure',row['measurement_completed']and row['error_type']=='ValueError'and not row['passed'])
row={};measure(row,lambda:[(marker,'output1','input1')],marker,True,fail);record('name_lookup_failure',row['measurement_completed']and row['error_type']=='ValueError'and'result_snapshot'in row)
def fatal():raise TimeoutError('synthetic deadline')
row={}
try:measure(row,fatal,marker,False,lambda:None)
except TimeoutError:record('fatal_propagated',row['measurement_completed']and row['error_type']=='TimeoutError')
else:raise AssertionError('fatal swallowed')
row={};measure(row,lambda:[(marker,0,0)],marker,False,lambda:None,lambda a,b:{'matched':False,'actual_session_id':2,'expected_session_id':1});record('native_identity_mismatch_retained',not row['passed']and row['identity_observation']['actual_session_id']==2)
class Owned:
 def __init__(self,bad=False):self.destroyed=False;self.bad=bad
 def destroy(self):
  if self.bad:raise RuntimeError('synthetic cleanup failure')
  self.destroyed=True
parent=types.SimpleNamespace(children=lambda:());pdg=types.SimpleNamespace(GraphContext=types.SimpleNamespace(names=lambda:()))
o=Owned();r=cleanup(o,parent,(),(),pdg);record('cleanup_passes',r['passed']and o.destroyed)
r=cleanup(Owned(True),parent,(),(),pdg);record('cleanup_failure_retained',not r['passed']and r['error_type']=='RuntimeError')
r=cleanup(Owned(),parent,(marker,),(),pdg);record('scene_change_retained',not r['passed']and not r['immediate_obj_children_preserved'])
opaque=type('Opaque',(),{'__repr__':lambda self:(_ for _ in()).throw(RuntimeError('repr called'))})();r=snapshot([opaque]);record('opaque_repr_not_called',r['items'][0]['opaque'])
json.dumps(snapshot([float('nan'),float('inf'),float('-inf'),[0]*8]),allow_nan=False);record('nonfinite_JSON_safe',True)
r=snapshot([[[[0]]]]);record('depth_bounded',r['items'][0]['items'][0]['items'][0]['depth_limit'])
result={'passed':True,'control_count':len(controls),'controls':controls,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),'control_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'SDK_imports':0,'native_runs':0,'scope':'Exact snapshot/measure/cleanup functions extracted from child AST; synthetic Python values only. No fixture/provider/native behavior claim.'};print(json.dumps(result))
