"""Read-only exact public dense-volume node-type storage metadata prerequisite."""
from pathlib import Path
import ast, hashlib, json, math, os, resource, signal, struct, sys, traceback, types
from itertools import islice
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    root,planfile=map(Path,sys.argv[1:3]);plan=json.loads(planfile.read_text())
    result={'actor':'root','role':'pilot','complete':False,'exercise_sha256':sha(__file__),'plan_sha256':sha(planfile),'actual_providers':{},'source_bindings':{},'methods':[],'cleanup':{},'newly_typed_delta':0,'existing_signature_improvements':0,'public_owner_discoveries':0,'target_calls_expected':0,'target_owners_expected':0}
    previous=signal.getsignal(signal.SIGALRM);before_scene=before_contexts=None;geometries=[];primary=None;errors=[]
    def expired(signum,frame):raise TimeoutError('Owned dense volume storage metadata deadline exceeded')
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
                initializer=getattr(_hou,class_name+'_swiginit');valid=type(initializer)is types.BuiltinFunctionType and initializer.__module__=='_hou'and initializer.__name__==class_name+'_swiginit';result['source_bindings'][class_name+'_swiginit']={'builtin_target':valid};assert valid
        before_scene=tuple(hou.node('/obj').children());before_contexts=tuple(sorted(pdg.GraphContext.names()))
        setup={};result['setup']=setup
        def describe(value,depth=0):
            item={'type':type(value).__name__}
            if type(value)in (int,float,bool,type(None)):item['value']=value
            elif type(value)is str:item.update(length=len(value),value=value[:1024],truncated=len(value)>1024)
            elif type(value)is tuple:
                item['length']=len(value)
                if depth<2:item['items']=[describe(x,depth+1)for x in value[:256]]
            return item
        def capture(record,key,getter):
            record['stage']=key;record[key]={'observation_started':True};value=getter();record[key]=describe(value);return value
        module_expected=next(c for c in reference.co_consts if type(c)is types.CodeType and c.co_name=='sopNodeTypeCategory');module_actual=hou.sopNodeTypeCategory;module_native=_hou.sopNodeTypeCategory
        module_checks={'exact_function':type(module_actual)is types.FunctionType,'globals_are_hou':module_actual.__globals__ is vars(hou),'extension_binding':module_actual.__globals__.get('_hou')is _hou,'defaults':module_actual.__defaults__ is None and module_actual.__kwdefaults__ is None,'no_closure':module_actual.__closure__ is None,'source_code':snapshot(module_actual.__code__)==snapshot(module_expected),'builtin_target':type(module_native)is types.BuiltinFunctionType and module_native.__module__=='_hou'and module_native.__name__=='sopNodeTypeCategory'};result['source_bindings']['hou.sopNodeTypeCategory']=module_checks;assert all(module_checks.values())
        category=capture(setup,'category',hou.sopNodeTypeCategory);assert isinstance(category,hou.NodeTypeCategory)and category.nodeType.__func__ is vars(hou.NodeTypeCategory)['nodeType']
        result['inspected_node_types']=[];total=0
        def text(value,limit=1024):
            assert type(value)is str and len(value)<=limit;return value
        def defaults(value):
            if type(value)is int:return value
            assert type(value)is tuple and len(value)<=16
            assert all(type(x)in (int,float,str)for x in value)
            assert all(not isinstance(x,float)or math.isfinite(x)for x in value)
            for x in value:
                if type(x)is str:text(x)
            return value
        def measured(record,key,getter,script_metadata=False):
            record['stage']=key;observed=record.setdefault('observed',{});observed[key]={'observation_started':True};value=getter()
            if script_metadata:
                observed[key]={'type':type(value).__name__}
                if type(value)is str:observed[key].update(length=len(value),sha256=hashlib.sha256(value.encode()).hexdigest(),present=bool(value))
            else:observed[key]=describe(value)
            return value
        def walk(templates,output,depth):
            nonlocal total
            assert type(templates)is tuple and len(templates)<=512 and depth<=8
            for template in templates:
                total+=1;assert total<=512
                row={'ordinal':total,'depth':depth,'class':type(template).__name__,'stage':'name'};output.append(row)
                assert isinstance(template,hou.ParmTemplate)
                row['name']=text(measured(row,'name',template.name),256);row['label']=text(measured(row,'label',template.label),512)
                if isinstance(template,hou.FolderParmTemplate):
                    folder_type=measured(row,'folder_type',template.folderType);assert isinstance(folder_type,hou.EnumValue)and folder_type.name.__func__ is vars(hou.EnumValue)['name'];row['folder_type']=text(measured(row,'folder_type_name',folder_type.name),128);row['default']=defaults(measured(row,'default',template.defaultValue));row['children']=[];children=measured(row,'children',template.parmTemplates);walk(children,row['children'],depth+1)
                elif isinstance(template,(hou.IntParmTemplate,hou.MenuParmTemplate,hou.StringParmTemplate,hou.FloatParmTemplate)):
                    row['default']=defaults(measured(row,'default',template.defaultValue))
                    if isinstance(template,(hou.IntParmTemplate,hou.MenuParmTemplate,hou.StringParmTemplate)):
                        script=measured(row,'menu_generator_metadata',template.itemGeneratorScript,script_metadata=True);assert type(script)is str and len(script)<=65536;row['menu_generator']={'present':bool(script),'length':len(script),'sha256':hashlib.sha256(script.encode()).hexdigest()}
                        if script:row['menu_status']='dynamic_generator_not_executed'
                        else:
                            items=measured(row,'static_menu_items',template.menuItems);labels=measured(row,'static_menu_labels',template.menuLabels);assert type(items)is tuple and type(labels)is tuple and len(items)==len(labels)<=256
                            row['menu_items']=[text(x)for x in items];row['menu_labels']=[text(x)for x in labels];row['menu_status']='static_template_values'
                row['stage']='passed'
        for name in ('volume','convertvolume'):
            entry={'requested_name':name,'stage':'lookup'};result['inspected_node_types'].append(entry)
            node_type=measured(entry,'lookup',lambda:category.nodeType(name));entry['available']=node_type is not None
            if node_type is None:entry['stage']='unavailable';continue
            assert isinstance(node_type,hou.NodeType);entry['actual_class']=type(node_type).__name__;entry['actual_name']=text(measured(entry,'actual_name',node_type.name),256);entry['stage']='parameter_template_group'
            group=measured(entry,'parameter_template_group',node_type.parmTemplateGroup);assert isinstance(group,hou.ParmTemplateGroup)and group.entries.__func__ is vars(hou.ParmTemplateGroup)['entries'];entry['templates']=[];entries=measured(entry,'template_entries',group.entries);walk(entries,entry['templates'],0);entry['stage']='passed'
        result['templates_captured']=total;result['node_types_found']=sum(r['available']for r in result['inspected_node_types']);result['no_nodes_created']=True;result['no_cook_invoked']=True;result['integer_producer_established']=False;result['annotation_defect_proved']=False
        assert not result['forbidden_process_attempts'];result['complete']=True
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
    if not result['complete']:raise RuntimeError('Dense volume metadata prerequisite failed: '+str(primary))
main()
