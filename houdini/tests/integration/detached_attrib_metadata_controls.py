"""Exercise the actual bounded metadata helpers and metadata-only dispatch without SDK."""
from pathlib import Path
import ast
import hashlib
import json
import math
import types

P = Path(__file__).parent
child = P/'detached_attrib_metadata_native.py'
tree = ast.parse(child.read_text())
helpers = [x for x in tree.body if isinstance(x, ast.FunctionDef)
           and x.name in ('metadata_value', 'bounded_strings')]
namespace = {'math': math}
exec(compile(ast.Module(body=helpers, type_ignores=[]), str(child), 'exec'), namespace)
value = namespace['metadata_value']
strings = namespace['bounded_strings']
results = []

def record(name, check):
    assert check
    results.append({'name': name, 'passed': True})

class Opaque:
    def __repr__(self): raise AssertionError('Opaque repr invoked')
    def __bool__(self): raise AssertionError('Opaque truth invoked')
    def __eq__(self, other): raise AssertionError('Opaque equality invoked')
    def __iter__(self): raise AssertionError('Opaque iteration invoked')

record('finite_float', value(2.5) == 2.5)
record('integer_bool_none', [value(x) for x in (1, True, None)] == [1, True, None])
record('nonfinite_type_marker', value(float('nan')) == {'type_module': 'builtins', 'type_name': 'float'})
long = value('x'*10000)
record('bounded_string', long['count'] == 10000 and len(long['prefix']) == 256 and long['truncated'])
large = value(tuple(range(10000)))
record('bounded_tuple', large['count'] == 10000 and len(large['prefix']) == 16 and large['truncated'])
record('nested_depth_limit', value((((1,),),))['prefix'][0]['prefix'][0] == {'type_module': 'builtins', 'type_name': 'tuple'})
record('opaque_no_protocol', value(Opaque()) == {'type_module': '__main__', 'type_name': 'Opaque'})
record('wrong_string_sequence_type', strings(Opaque(), 64) == {'type': 'Opaque'})
seq = strings(tuple('m'+str(i) for i in range(100)), 64)
record('bounded_menu_sequence', seq['count'] == 100 and len(seq['prefix']) == 64 and seq['truncated'])
json.dumps([long, large, value(float('inf')), seq], allow_nan=False)
record('strict_json', True)

main = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'main')
try_node = next(x for x in main.body if isinstance(x, ast.Try))
start = next(i for i, x in enumerate(try_node.body) if isinstance(x, ast.Assign)
             and isinstance(x.targets[0], ast.Name) and x.targets[0].id == 'm')
segment = try_node.body[start:]
assert isinstance(segment[-1], ast.Assign) and ast.unparse(segment[-1]) == "result['complete'] = True"
forbidden = {'setParms', 'execute', 'freeze', 'setFromRawDetachedAttrib'}
record('actual_dispatch_has_no_configuration_or_execution_or_setter', not any(
    isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in forbidden
    for node in segment for x in ast.walk(node)))
compiled = compile(ast.Module(body=segment, type_ignores=[]), str(child), 'exec')

class BaseTemplate:
    def __init__(self, name, fail_label=False): self.key=name; self.fail_label=fail_label
    def name(self): return self.key
    def label(self):
        if self.fail_label: raise KeyboardInterrupt('fatal label fixture')
        return self.key.title()
    def numComponents(self): return 1
    def defaultValue(self): return (0.0,)
    def menuItems(self): return ('set', 'add')
    def menuLabels(self): return ('Set', 'Add')
class FloatParmTemplate(BaseTemplate): pass
class IntParmTemplate(BaseTemplate): pass
class StringParmTemplate(BaseTemplate): pass
class MenuParmTemplate(BaseTemplate): pass
class ParmTemplateGroup:
    def __init__(self, entries): self.items=entries
    def entriesWithoutFolders(self): return self.items
class OpNodeType:
    def __init__(self, group): self.group=group
    def parmTemplateGroup(self): return self.group
class CopVerb:
    def __init__(self, defaults): self.defaults=defaults
    def minNumInputs(self): return 0
    def parms(self): return self.defaults
    def execute(self, *args): raise AssertionError('Forbidden execution')
    def setParms(self, *args): raise AssertionError('Forbidden configuration')
class OpNodeTypeCategory:
    def __init__(self, verb, node_type): self.v=verb; self.t=node_type
    def name(self): return 'Cop'
    def nodeVerb(self, key): assert key=='attribute'; return self.v
    def nodeTypes(self): return {'attribute': self.t}

def run(verb='normal', node='normal', category='normal', entries=None, defaults=None):
    if entries is None:
        entries=(MenuParmTemplate('signature'), MenuParmTemplate('sizemethod'),
                 IntParmTemplate('size'), FloatParmTemplate('f1'))
    if defaults is None: defaults={'signature':'f1', 'sizemethod':0, 'size':1, 'f1':0.0}
    v=CopVerb(defaults) if verb=='normal' else (None if verb=='absent' else Opaque())
    n=OpNodeType(ParmTemplateGroup(entries)) if node=='normal' else None
    c=OpNodeTypeCategory(v,n) if category=='normal' else Opaque()
    hou=types.SimpleNamespace(OpNodeTypeCategory=OpNodeTypeCategory,CopVerb=CopVerb,
        OpNodeType=OpNodeType,ParmTemplateGroup=ParmTemplateGroup,
        FloatParmTemplate=FloatParmTemplate,IntParmTemplate=IntParmTemplate,
        StringParmTemplate=StringParmTemplate,MenuParmTemplate=MenuParmTemplate,
        copNodeTypeCategory=lambda:c)
    result={'metadata':{},'complete':False,'target_setter_calls':0,'verb_execution_calls':0}
    ns={**namespace,'hou':hou,'result':result}
    try: exec(compiled, ns)
    except BaseException as error: result['control_error_type']=type(error).__name__
    json.dumps(result,allow_nan=False)
    return result

normal=run()
record('normal_metadata_then_unconditional_stop', normal['complete'] and normal['metadata']['stage']=='metadata_only_stop_before_configuration_and_execution' and len(normal['metadata']['selected_templates'])==4 and normal['target_setter_calls']==normal['verb_execution_calls']==0)
missing=run(verb='absent')
record('absent_verb_retained_no_execution', missing['complete'] and 'prerequisite_unavailable' in missing['metadata'] and 'minimum_inputs' not in missing['metadata'])
wrong=run(verb='wrong')
record('wrong_verb_no_opaque_protocol', wrong['complete'] and wrong['metadata']['verb_type']=='Opaque' and 'minimum_inputs' not in wrong['metadata'])
missing_type=run(node='absent')
record('absent_node_type_retained', missing_type['complete'] and 'prerequisite_unavailable' in missing_type['metadata'] and 'group_type' not in missing_type['metadata'])
wrong_category=run(category='wrong')
record('wrong_category_stops_before_verb', not wrong_category['complete'] and wrong_category['control_error_type']=='AssertionError' and 'verb_type' not in wrong_category['metadata'])
wrong_defaults=run(defaults=())
record('wrong_defaults_stops_before_node_type', not wrong_defaults['complete'] and wrong_defaults['control_error_type']=='AssertionError' and 'node_type_type' not in wrong_defaults['metadata'])
truncated=run(entries=tuple(FloatParmTemplate('unused')for _ in range(513)))
record('template_scan_bound512', truncated['complete'] and truncated['metadata']['entries_count']==513 and truncated['metadata']['templates_truncated'] and truncated['metadata']['selected_templates']==[])
fatal=run(entries=(FloatParmTemplate('f1',True),))
record('fatal_partial_template_retained_no_execution', not fatal['complete'] and fatal['control_error_type']=='KeyboardInterrupt' and len(fatal['metadata']['selected_templates'])==1 and fatal['metadata']['selected_templates'][0]['name']=='f1' and fatal['metadata']['selected_templates'][0]['stage']=='label' and fatal['metadata']['selected_templates'][0]['error_type']=='KeyboardInterrupt')
bad_name=run(entries=(FloatParmTemplate(7),))
scan=bad_name['metadata']['template_scan']
record('wrong_name_retained_before_assertion', not bad_name['complete'] and len(scan)==1 and scan[0]['name_observation']==7 and scan[0]['name_type']=='int' and scan[0]['stage']=='name' and scan[0]['error_type']=='AssertionError')
long_name=run(entries=(FloatParmTemplate('n'*10000),))
scan=long_name['metadata']['template_scan']
record('oversized_name_bounded_before_assertion', not long_name['complete'] and len(scan)==1 and scan[0]['name_observation']['count']==10000 and len(scan[0]['name_observation']['prefix'])==256 and 'name' not in scan[0] and scan[0]['error_type']=='AssertionError')
class OrdinaryNameFailure(BaseTemplate):
    def name(self): raise ValueError('ordinary name fixture')
class FatalNameFailure(BaseTemplate):
    def name(self): raise KeyboardInterrupt('fatal name fixture')
for cls, expected, control in [(OrdinaryNameFailure,'ValueError','ordinary'),(FatalNameFailure,'KeyboardInterrupt','fatal')]:
    outcome=run(entries=(FloatParmTemplate('f1'), cls('unused')))
    scan=outcome['metadata']['template_scan']
    record(control+'_name_failure_retains_attempt_and_prior_prefix', not outcome['complete'] and len(scan)==2 and scan[0]['stage']=='completed' and scan[1]['stage']=='name' and scan[1]['error_type']==expected and 'name_observation' not in scan[1] and len(outcome['metadata']['selected_templates'])==1)
assert len(results)==23
report={'passed':True,'SDK_imported':False,'child_sha256':hashlib.sha256(child.read_bytes()).hexdigest(),
        'controls':results,'completed':'23/23','native_usage_credit':0,'target_setter_calls':0,
        'limits':['SDK-free fake metadata validates only actual Python helper/dispatch bounds and unconditional stop; no native availability or setter acceptance claim.']}
(P/'detached-attrib-metadata-controls-20261208.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'completed':report['completed'],'SDK_imported':False}))
