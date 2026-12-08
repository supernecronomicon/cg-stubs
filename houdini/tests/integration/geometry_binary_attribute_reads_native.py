"""Six public binary numeric attribute reads on one owned geometry."""
from pathlib import Path
import ast, hashlib, json, os, resource, signal, struct, sys, traceback, types
from itertools import islice
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':12,'target_owners_expected':6}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned geometry binary reads deadline exceeded')
    signal.signal(signal.SIGALRM,expired);signal.alarm(90)
    try:
        for path,digest in plan['input_files'].items():assert sha(path)==digest,path
        assert sha(__file__)==plan['child_sha256']
        assert sorted(os.sched_getaffinity(0))==[2,3]
        result['forbidden_process_attempts']=[]
        def no_process(event,args):
            if event in {'subprocess.Popen','os.system','os.fork','os.forkpty','os.posix_spawn','os.exec'}:
                result['forbidden_process_attempts'].append(event);raise RuntimeError('Nested process forbidden')
        sys.addaudithook(no_process)
        import hou,_hou,pdg,_pdg
        for name,module in [('hou',hou),('_hou',_hou),('_pdg',_pdg)]:
            path=Path(module.__file__).resolve();actual={'path':str(path),'sha256':sha(path)};result['actual_providers'][name]=actual;assert actual==plan['providers'][name]
        assert hou.applicationVersion()==(22,0,508);result['runtime_version']=hou.applicationVersionString()
        helper=Path(plan['code_helper']['path']);assert sha(helper)==plan['code_helper']['sha256'];tree=ast.parse(helper.read_text());namespace={'types':types,'struct':struct,'json':json}
        namespace['CODE_FIELDS']=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='CODE_FIELDS'for t in n.targets)))
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('code_value','code_snapshot')];assert len(functions)==2;exec(compile(ast.Module(body=functions,type_ignores=[]),str(helper),'exec'),namespace);snapshot=namespace['code_snapshot']
        source=Path(plan['providers']['hou']['path']);reference=compile(source.read_text(),str(source),'exec',flags=0,dont_inherit=True,optimize=sys.flags.optimize);class_codes={x.co_name:x for x in reference.co_consts if type(x)is types.CodeType}
        for row in plan['binding_methods']:
            name=row['method'];class_name=row['class'];cls=class_codes[class_name];expected=next(x for x in cls.co_consts if type(x)is types.CodeType and x.co_name==name);actual=vars(getattr(hou,class_name))[name];native_name=row.get('native_target',class_name+'_'+name);native=getattr(_hou,native_name)
            checks={'exact_function':type(actual)is types.FunctionType,'globals_are_hou':actual.__globals__ is vars(hou),'extension_binding':actual.__globals__.get('_hou')is _hou,'defaults':actual.__defaults__==(tuple(row['expected_defaults'])if 'expected_defaults'in row else None)and actual.__kwdefaults__ is None,'no_closure':actual.__closure__ is None,'source_code':snapshot(actual.__code__)==snapshot(expected),'builtin_target':type(native)is types.BuiltinFunctionType and native.__module__=='_hou'and native.__name__==native_name};result['source_bindings'][class_name+'.'+name]=checks;assert all(checks.values()),name
            if name=='__init__':
                initializer=getattr(_hou,'Geometry_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__=='Geometry_swiginit';result['source_bindings']['Geometry_swiginit']={'builtin_target':valid};assert valid
        header=Path(plan['header_defaults']['path']);assert sha(header)==plan['header_defaults']['sha256'];header_text=header.read_text();result['header_default_contracts']={}
        for name,member in plan['header_defaults']['members'].items():
            declaration=' '.join(header_text[header_text.index('virtual HOM_BinaryString '+name+'('):].split(';',1)[0].split());result['header_default_contracts'][name]=declaration;assert 'HOM_numericData::'+member in declaration
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(value=value[:128],length=len(value))
            elif type(value)is bytes:item.update(length=len(value),sha256=hashlib.sha256(value).hexdigest(),hex=value.hex()if len(value)<=128 else None)
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:16]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        geometry=capture(setup,'geometry_constructor',hou.Geometry);geometries.append(geometry);assert isinstance(geometry,hou.Geometry)
        assert capture(setup,'mutable',geometry.isReadOnly)is False
        points=capture(setup,'create_points',lambda:geometry.createPoints(((0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.))));assert type(points)is tuple and len(points)==4
        setup['polygons']=[];polygons=[]
        for indices in ((0,1,2),(0,2,3)):
            item={'indices':indices,'vertices':[]};setup['polygons'].append(item);poly=capture(item,'create_polygon',geometry.createPolygon);assert isinstance(poly,hou.Polygon);polygons.append(poly)
            for index in indices:
                row={};item['vertices'].append(row);vertex=capture(row,'add_vertex',lambda:poly.addVertex(points[index]));assert isinstance(vertex,hou.Vertex)
        primitives=capture(setup,'primitive_collection',geometry.prims);assert type(primitives)is tuple and len(primitives)==2 and all(a==b for a,b in zip(primitives,polygons))
        assert sys.byteorder=='little';result['byte_order']=sys.byteorder
        result['binary_widths']={fmt:struct.calcsize('='+fmt)for fmt in ['f','d','i','q']};assert result['binary_widths']=={'f':4,'d':8,'i':4,'q':8}
        literals={
            'Point':{'Float':(.25,-.5,1.25,-1.5,2.25,-2.5,3.25,-3.5),'Int':(1,-2,3,-4,5,-6,7,-8)},
            'Prim':{'Float':(10.25,-10.5,11.25,-11.5),'Int':(11,-12,13,-14)},
            'Vertex':{'Float':(20.25,-20.5,21.25,-21.5,22.25,-22.5,23.25,-23.5,24.25,-24.5,25.25,-25.5),'Int':(21,-22,23,-24,25,-26,27,-28,29,-30,31,-32)}}
        result['literal_attribute_values']=literals;setup['attributes']=[]
        for scope,families in literals.items():
            for family,values in families.items():
                row={'scope':scope,'family':family};setup['attributes'].append(row);name='audit_'+scope.lower()+'_'+family.lower();row['name']=name
                attr=capture(row,'create_attribute',lambda:geometry.addAttrib(getattr(hou.attribType,scope),name,(0.,0.)if family=='Float'else(0,0)));assert isinstance(attr,hou.Attrib)
                assert capture(row,'set_values',lambda:getattr(geometry,'set'+scope+family+'AttribValues')(name,values))is None
        vertex_refs=[];setup['vertex_reference_materialization']=[]
        for index,prim in enumerate(polygons):
            row={'primitive':index};setup['vertex_reference_materialization'].append(row);vertices=capture(row,'vertices',lambda:tuple(islice(prim.vertices(),4)));assert type(vertices)is tuple and len(vertices)==3;vertex_refs.extend(vertices)
        element_refs={'Point':points,'Prim':polygons,'Vertex':vertex_refs}
        def state(key):
            observed={'positions':[],'topology':[],'attributes':[],'per_element_attributes':{}};result[key]=observed;actual={'positions':[],'topology':[],'attributes':{},'per_element_attributes':{}}
            for point in geometry.points():
                row={};observed['positions'].append(row);actual['positions'].append(list(capture(row,'position',lambda:tuple(point.position()))))
            for prim in geometry.prims():
                row={'vertices':[]};observed['topology'].append(row);numbers=[]
                for vertex in prim.vertices():
                    item={};row['vertices'].append(item);point=capture(item,'point',vertex.point);numbers.append(capture(item,'number',point.number))
                actual['topology'].append(numbers)
            for scope,families in literals.items():
                actual['attributes'][scope]={}
                for family,expected in families.items():
                    row={'scope':scope,'family':family};observed['attributes'].append(row);name='audit_'+scope.lower()+'_'+family.lower()
                    value=capture(row,'flat_values',lambda:getattr(geometry,scope.lower()+family+'AttribValues')(name));assert type(value)is tuple and len(value)==len(expected);assert value==expected
                    assert all(type(x)is(float if family=='Float'else int)for x in value);actual['attributes'][scope][family]=value
            for scope,elements in element_refs.items():
                observations=[];observed['per_element_attributes'][scope]=observations;actual['per_element_attributes'][scope]=[]
                for index,element in enumerate(elements):
                    row={'fixture_reference_index':index,'attributes':{}};observations.append(row)
                    if scope=='Vertex':
                        prim=capture(row,'primitive',element.prim);pn=capture(row,'primitive_number',prim.number);vn=capture(row,'local_number',element.number);assert [pn,vn]==[index//3,index%3]
                    else:assert capture(row,'element_number',element.number)==index
                    values={};actual['per_element_attributes'][scope].append(values)
                    for family in ['Float','Int']:
                        detail={};row['attributes'][family]=detail;name='audit_'+scope.lower()+'_'+family.lower();value=capture(detail,'value',lambda:element.attribValue(name));expected=literals[scope][family][2*index:2*index+2]
                        assert type(value)is tuple and len(value)==2 and all(type(x)is(float if family=='Float'else int)for x in value);assert value==expected;values[family]=value
            observed['literal_state']=actual;return actual
        before_state=state('fixture_before');assert before_state['positions']==[[0.,0.,0.],[1.,0.,0.],[1.,1.,0.],[0.,1.,0.]]and before_state['topology']==[[0,1,2],[0,2,3]]and before_state['attributes']==literals
        owners={i:{'historical_identity':i,'gate_passed':False,'calls':[]}for i in plan['target_identities']};result['methods']=list(owners.values());events=[];result['target_invocations']=events
        for scope,families in literals.items():
            for family,expected in families.items():
                name='audit_'+scope.lower()+'_'+family.lower();method=scope.lower()+family+'AttribValuesAsString';owner='hou.Geometry.'+method;lengths=[]
                for mode,fmt,member in [('default','f'if family=='Float'else'i',None),('explicit_64bit','d'if family=='Float'else'q','Float64'if family=='Float'else'Int64')]:
                    row={'historical_identity':owner,'mode':mode,'format':'='+fmt,'expected_values':expected,'stage':'invocation_attempt','invocation_index':len(events)};events.append(row);owners[owner]['calls'].append(row['invocation_index'])
                    if member is None:value=getattr(geometry,method)(name)
                    else:
                        enum=getattr(hou.numericData,member);row['enum']={'member':member,'name':capture(row,'enum_name',enum.name)}
                        value=getattr(geometry,method)(name,**({'float_type':enum}if family=='Float'else{'int_type':enum}))
                    row['return']=describe(value);row['stage']='return_captured';wanted=len(expected)*struct.calcsize('='+fmt);row['expected_bytes']=wanted
                    assert type(value)is bytes and len(value)==wanted;lengths.append(len(value))
                    row['stage']='decode_attempt';decoded=struct.unpack('='+fmt*len(expected),value);row['decoded_values']=decoded;assert decoded==expected
                    reference=struct.pack('='+fmt*len(expected),*expected);row['reference_bytes_hex']=reference.hex();assert value==reference;row['stage']='passed'
                assert lengths[1]==2*lengths[0]
        after_state=state('fixture_after');assert after_state==before_state
        assert len(events)==12 and len(owners)==6 and all(owner['calls']for owner in owners.values())
        for owner in owners.values():owner.update(gate_passed=True,stage='passed')
        assert not result['forbidden_process_attempts']
        result['complete']=True
    except BaseException as error:
        primary=type(error).__name__;result['fatal_type']=primary;traceback.print_exc()
    finally:
        result['cleanup']['geometries']=[]
        for index,geometry in enumerate(geometries):
            clear={'index':index,'stage':'clear_attempt'};result['cleanup']['geometries'].append(clear)
            try:
                geometry.clear();clear['stage']='post_clear_readback';counts={};clear['observed_counts']=counts
                for key,getter in [('points',geometry.pointCount),('primitives',geometry.primCount),('vertices',geometry.vertexCount)]:
                    clear['stage']='post_clear_'+key;count=getter();counts[key]={'type':type(count).__name__,'value':count if type(count)is int else None};assert type(count)is int and count==0
                clear['stage']='passed'
            except BaseException as error:clear['error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_scene is not None:
            try:
                result['cleanup']['scene_preserved']=tuple(hou.node('/obj').children())==before_scene
            except BaseException as error:result['cleanup']['scene_error_type']=type(error).__name__;errors.append(type(error).__name__)
        if before_contexts is not None:
            try:
                result['cleanup']['contexts_preserved']=tuple(sorted(pdg.GraphContext.names()))==before_contexts
            except BaseException as error:result['cleanup']['contexts_error_type']=type(error).__name__;errors.append(type(error).__name__)
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);result['cleanup'].update(owned_geometries=len(geometries),owned_geometry_clear_errors=errors,alarm_cancelled=signal.alarm(0)==0,alarm_handler_restored=signal.getsignal(signal.SIGALRM)==previous)
        result['input_preservation']={path:sha(path)==digest for path,digest in plan['input_files'].items()};result['exercise_unchanged']=sha(__file__)==result['exercise_sha256'];result['plan_unchanged']=sha(planfile)==result['plan_sha256']
        result['complete']=result['complete']and not errors and all(result['input_preservation'].values())and result['exercise_unchanged']and result['plan_unchanged']and all(result['cleanup'].get(k,False)for k in ('scene_preserved','contexts_preserved','alarm_cancelled','alarm_handler_restored'))
        (root/'native.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['complete']:raise RuntimeError('Finite geometry binary reads failed: '+str(primary))
main()
