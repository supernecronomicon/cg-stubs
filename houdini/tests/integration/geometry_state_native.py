"""Finite state roundtrips on seven initialized owned values; no pickle loading."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou

def expired(signum, frame):
    raise TimeoutError('Geometry state roundtrips exceeded90seconds')

def numeric_state(value):
    assert type(value) in (tuple,list), type(value).__name__
    assert all(type(item) in (int,float) for item in value)
    return {'container':type(value).__name__,'items':list(value),'element_kinds':[type(item).__name__ for item in value]}

signal.signal(signal.SIGALRM,expired)
signal.alarm(90)
output=Path(sys.argv[1])
result={'complete':False,'runtime_version':hou.applicationVersionString(),'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'methods':[],'classes':[],'newly_typed':0}
before=tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion()==(22,0,508)
    factories=[('AttribDataId',lambda:hou.AttribDataId()),('Matrix2',lambda:hou.Matrix2(1)),('Matrix3',lambda:hou.Matrix3(1)),('Matrix4',lambda:hou.Matrix4(1)),('Vector2',lambda:hou.Vector2((1.25,2.5))),('Vector3',lambda:hou.Vector3((1.25,2.5,3.75))),('Vector4',lambda:hou.Vector4((1.25,2.5,3.75,4.5)))]
    for name,factory in factories:
        group={'class':'hou.'+name,'owned_initialized':False,'restored':False};result['classes'].append(group)
        try:
            value=factory();group['owned_initialized']=True
            independent_before=value.isValid() if name=='AttribDataId' else value.asTuple()
            group['independent_before']=independent_before
            state=value.__getstate__();record=numeric_state(state);group['original_state']=record
            result['methods'].append({'historical_identity':'hou.'+name+'.__getstate__','gate_passed':True,'observed':record})
            try:
                returned=value.__setstate__(state)
                group['roundtrip_state_preserved']=numeric_state(value.__getstate__())==record
                group['roundtrip_components_preserved']=(value.isValid() if name=='AttribDataId' else value.asTuple())==independent_before
                try:
                    alternate_return=value.__setstate__(list(state))
                    group['list_input']={'accepted':True,'return_kind':type(alternate_return).__name__,
                        'state_preserved':numeric_state(value.__getstate__())==record,
                        'components_preserved':(value.isValid() if name=='AttribDataId' else value.asTuple())==independent_before}
                except TimeoutError:
                    raise
                except Exception as error:
                    group['list_input']={'accepted':False,'error_type':type(error).__name__}
            finally:
                value.__setstate__(state)
                group['cleanup_state_preserved']=numeric_state(value.__getstate__())==record
            group['setter_return_kind']=type(returned).__name__
            after=numeric_state(value.__getstate__());group['independent_after']=value.isValid() if name=='AttribDataId' else value.asTuple()
            group['independent_preserved']=group['independent_after']==independent_before
            group['restored']=after==record and group['independent_preserved'] and group['cleanup_state_preserved'] and group['roundtrip_state_preserved'] and group['roundtrip_components_preserved']
            result['methods'].append({'historical_identity':'hou.'+name+'.__setstate__','gate_passed':returned is None and group['restored'],'same_initialized_instance':True,'observed_return':type(returned).__name__,'state_preserved':group['restored']})
        except TimeoutError:
            raise
        except Exception as error:
            group['error_type']=type(error).__name__;traceback.print_exc()
    result['target_invocation_gates_passed']=sum(row['gate_passed'] for row in result['methods'])
    result['target_invocation_gates_total']=14
    result['complete']=len(result['classes'])==7 and all(group.get('restored',False) for group in result['classes'])
except BaseException as error:
    result['fatal_type']=type(error).__name__;traceback.print_exc()
finally:
    signal.alarm(0)
    result['scene_preserved']=tuple(hou.node('/obj').children())==before
    result['complete']=result['complete'] and result['scene_preserved']
    (output/'native.json').write_text(json.dumps(result,indent=2)+'\n')
