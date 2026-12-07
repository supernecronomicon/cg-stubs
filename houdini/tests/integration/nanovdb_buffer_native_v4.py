"""Finite serialized sparse-volume buffer contract with conditional bounded public producers."""
import array
import ast
import builtins
import hashlib
import json
import math
from pathlib import Path
import resource
import signal
import struct
import sys
import traceback
import types
import zipfile

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class PrerequisiteUnavailable(RuntimeError):
    pass



def configuration_value(value, observed, hou, safe_value, depth=0):
    """Retain bounded exact built-in nested verb values; reject unknown shapes."""
    observed['type'] = type(value).__name__
    assert depth <= 4
    if type(value) is dict:
        observed['count'] = len(value)
        observed['items'] = []
        assert len(value) <= 64
        for name, item in value.items():
            row = {'name': safe_value(name), 'name_type': type(name).__name__}
            observed['items'].append(row)
            assert type(name) is str and len(name) <= 256
            configuration_value(item, row, hou, safe_value, depth+1)
    elif type(value) in (tuple, list):
        observed['count'] = len(value)
        observed['items'] = []
        assert len(value) <= 64
        for item in value:
            row = {}; observed['items'].append(row)
            configuration_value(item, row, hou, safe_value, depth+1)
    elif type(value) in (hou.Vector2, hou.Vector3, hou.Vector4):
        count = 2 if type(value) is hou.Vector2 else (3 if type(value) is hou.Vector3 else 4)
        observed['components'] = []
        for i in range(count):
            component = value[i]
            observed['components'].append(safe_value(component))
            assert type(component) is float and math.isfinite(component)
    else:
        observed['value'] = safe_value(value)
        assert type(value) in (int, bool, float, str, type(None))
        if type(value) is float: assert math.isfinite(value)
        if type(value) is str: assert len(value) <= 256


def validate_request(requested, templates, choices, hou, observed):
    """Validate this finite producer's wire domains before native mutation."""
    observed['leaves'] = []
    def scan(mapping):
        assert type(mapping) is dict and len(mapping)<=16
        for name, value in mapping.items():
            row={'name':name,'request_type':type(value).__name__,'stage':'template'}
            observed['leaves'].append(row)
            assert name in templates
            template=templates[name];row['template_class']=type(template).__name__
            components=template.numComponents();row['components_type']=type(components).__name__
            assert type(components) is int
            row['components']=components
            assert 1<=components<=4
            if type(template) is hou.MenuParmTemplate:
                row['stage']='integer_menu'
                assert type(value) is int
                tokens=template.menuItems()
                assert type(tokens) is tuple and 0<len(tokens)<=64 and all(type(x) is str and len(x)<=256 for x in tokens)
                row['index']=value
                assert 0<=value<len(tokens) and name in choices
                row['actual_token']=tokens[value];row['intended_token']=choices[name]
                assert tokens[value]==choices[name]
            elif type(template) is hou.ToggleParmTemplate:
                assert components==1 and type(value) is bool
            elif type(template) is hou.StringParmTemplate:
                assert components==1 and type(value) is str and len(value)<=256
            elif type(template) is hou.FloatParmTemplate:
                if components==1:assert type(value) is float and math.isfinite(value)
                else:assert type(value) is tuple and len(value)==components and all(type(x) is float and math.isfinite(x) for x in value)
            elif type(template) is hou.FolderParmTemplate:
                if name in ('ngrids','numprims'):
                    assert type(value) is list and len(value)==1 and type(value[0]) is dict
                    scan(value[0])
                else:
                    assert name=='source' and type(value) is int and value==0
            else:
                raise TypeError('Unreviewed request template kind')
            row['stage']='completed'
    scan(requested)
    observed['complete']=True


def check_configuration(actual, requested, templates, hou):
    assert type(actual) is dict
    for name, expected in requested.items():
        assert name in actual and name in templates
        value = actual[name]; template = templates[name]
        if type(expected) is list:
            assert type(value) is tuple and len(value) == len(expected) == 1
            check_configuration(value[0], expected[0], templates, hou)
        elif type(template) is hou.MenuParmTemplate:
            assert type(expected) is int and type(value) is int and value==expected
        elif type(expected) is bool:
            assert type(value) is int and value in (0,1) and value==int(expected)
        elif type(expected) is tuple:
            assert type(value) is hou.Vector3
            assert all(type(value[i]) is float and value[i] == expected[i] for i in range(3))
        else:
            assert type(value) is type(expected) and value == expected


def bounded_serialized(attribute, observed):
    observed['stage'] = 'raw_call'
    value = attribute.rawNanoVDB()
    observed['type'] = type(value).__name__
    if type(value) is bytes:
        observed.update(count=len(value),prefix_hex=value[:16].hex(),truncated=len(value)>16)
    assert type(value) is bytes and 0 < len(value) <= 1024*1024
    observed['sha256']=hashlib.sha256(value).hexdigest()
    observed['stage'] = 'completed'
    return value


def nano_fixture(value, observed, hou, safe_value, writable):
    observed['receiver_type'] = type(value).__name__
    assert type(value) is hou.NanoVDB
    for name in ('onCPU', 'onGPU', 'isFrozen', 'channelCount', 'leafCount', 'resolution', 'voxelSize', 'vdbType'):
        observed['stage'] = name
        actual = getattr(value, name)()
        row = {'type':type(actual).__name__}; observed[name] = row
        if name in ('onCPU', 'onGPU', 'isFrozen'):
            row['value'] = safe_value(actual); assert type(actual) is bool
            if name == 'isFrozen' and writable: assert actual is True
        elif name in ('channelCount', 'leafCount'):
            row['value'] = safe_value(actual); assert type(actual) is int
            assert actual == (1 if name == 'channelCount' else 0)
        elif name == 'resolution':
            row['value'] = [safe_value(x) for x in actual[:3]] if type(actual) is tuple else safe_value(actual)
            assert type(actual) is tuple and len(actual)==3 and all(type(x) is int and 0<=x<=16 for x in actual)
        elif name == 'voxelSize':
            configuration_value(actual,row,hou,safe_value)
            assert type(actual) is hou.Vector3 and all(actual[i] == 1.0 for i in range(3))
        else:
            row['value'] = safe_value(actual); assert type(actual) is hou.EnumValue
            row['name'] = safe_value(actual.name()); assert actual == hou.vdbType.Float
    observed['stage'] = 'completed'


def close_owned(value, entry, hou, safe_value, clear_geometry):
    entry['type'] = type(value).__name__
    if type(value) in (hou.DetachedAttrib, hou.ImageLayer, hou.NanoVDB):
        entry['stage'] = 'close'
        returned = value.close()
        entry['returned_type'] = type(returned).__name__
        entry['returned_value'] = safe_value(returned)
        assert returned is None
        entry['stage'] = 'completed'
        entry['completed'] = True
    elif type(value) is hou.Geometry:
        entry['stage']='clear'
        returned=value.clear();entry['returned_type']=type(returned).__name__;entry['returned_value']=safe_value(returned)
        assert returned is None
        for name in ('points','prims'):
            entry['stage']=name
            actual=getattr(value,name)();entry[name+'_type']=type(actual).__name__
            assert type(actual) is tuple
            entry[name+'_count']=len(actual);assert len(actual)==0
        entry['stage']='completed';entry['completed']=True
    else:
        entry['stage'] = 'unsupported_owned_type'
        raise TypeError('Cannot close unsupported producer output type')


def bounded_sop(geometry,grid,hou,safe_value):
    prims=geometry.prims();grid['primitive_container_type']=type(prims).__name__
    assert type(prims) is tuple
    grid['primitive_count']=len(prims)
    grid['primitive_types']=[type(x).__name__ for x in prims[:16]]
    assert type(prims) is tuple and len(prims)==1 and type(prims[0]) is hou.VDB
    prim=prims[0]
    for name in ('activeVoxelCount','resolution','voxelSize','vdbType'):
        value=getattr(prim,name)();item={'type':type(value).__name__};grid[name]=item
        if name=='activeVoxelCount':
            item['value']=safe_value(value);assert type(value) is int and value==0
        elif name=='resolution':
            configuration_value(value,item,hou,safe_value)
            assert type(value) is tuple and len(value)==3 and all(type(x) is int and 0<=x<=16 for x in value)
        elif name=='voxelSize':
            configuration_value(value,item,hou,safe_value)
            assert type(value) is hou.Vector3 and all(value[i]==1.0 for i in range(3))
        else:
            item['value']=safe_value(value);assert type(value) is hou.EnumValue
            item['name']=safe_value(value.name());assert value==hou.vdbType.Float
    name=prim.stringAttribValue('name');grid['name']=safe_value(name);assert type(name) is str and name=='density'
    position=prim.indexToPos((0,0,0));grid['origin']={}
    configuration_value(position,grid['origin'],hou,safe_value)
    assert type(position) is hou.Vector3
    names=geometry.intrinsicNames();grid['intrinsic_names_type']=type(names).__name__
    assert type(names) is tuple
    grid['intrinsic_names_count']=len(names)
    assert type(names) is tuple and len(names)<=512 and all(type(x) is str and len(x)<=256 for x in names)
    grid['intrinsic_names']=names;assert 'memoryusage' in names
    memory=geometry.intrinsicValue('memoryusage');grid['memoryusage_type']=type(memory).__name__;grid['memoryusage']=safe_value(memory)
    assert type(memory) is int and 0<memory<=1024*1024
    return (grid['primitive_count'],grid['name'],tuple(grid['resolution']['items'][i]['value'] for i in range(3)),tuple(grid['voxelSize']['components']),tuple(grid['origin']['components']),grid['vdbType']['name'])


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': digest(__file__),
              'plan_sha256': digest(plan_path), 'observations': [],
              'source_bindings': {}, 'actual_providers': {},
              'cleanup': {'attempts': [], 'completed': False},
              'target_calls_expected': 4, 'target_owners_expected': 1,
              'target_calls_attempted': 0, 'fixture_execution_attempts': 0,
              'newly_typed_delta': 0, 'existing_signature_improvements_claimed': 0,
              'owned_handles': [], 'unowned_none_results': []}
    owned = []
    owned_ids = set()
    views = []
    cleanup_errors = []
    primary = None
    before_scene = before_contexts = None
    def register(value, alias):
        if value is None:
            result['unowned_none_results'].append(alias)
            return value
        if id(value) not in owned_ids:
            owned_ids.add(id(value))
            owned.append(value)
            result['owned_handles'].append({'index': len(owned)-1,
                'type': type(value).__name__, 'first_alias': alias})
        return value
    def expired(signum, frame):
        raise TimeoutError('NanoVDB finite contract deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as archive:
                assert hashlib.sha256(archive.read(pin['member'])).hexdigest()==pin['sha256']
        helper = Path(plan['measurement_helper']['path'])
        assert digest(helper) == plan['measurement_helper']['sha256']
        tree = ast.parse(helper.read_text())
        names = {'payload_bytes', 'safe_value', 'clear_geometry'}
        selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        assert len(selected) == 3 and {n.name for n in selected} == names
        namespace = {'array': array, 'memoryview': memoryview, 'hashlib': hashlib, 'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(helper), 'exec'), namespace)
        payload_bytes = namespace['payload_bytes']
        safe_value = namespace['safe_value']
        clear_geometry = namespace['clear_geometry']
        result['measurement_helper_sha256'] = digest(helper)
        metadata_helper = Path(plan['metadata_helper']['path'])
        assert digest(metadata_helper) == plan['metadata_helper']['sha256']
        m_tree = ast.parse(metadata_helper.read_text())
        m_functions = [n for n in m_tree.body if isinstance(n,ast.FunctionDef) and n.name in ('metadata_value','bounded_strings')]
        assert len(m_functions)==2
        m_namespace={'math':math}
        exec(compile(ast.Module(body=m_functions,type_ignores=[]),str(metadata_helper),'exec'),m_namespace)
        producer_helper = Path(plan['template_helper']['path'])
        assert digest(producer_helper)==plan['template_helper']['sha256']
        capture_functions=[n for n in ast.parse(producer_helper.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='capture_templates']
        assert len(capture_functions)==1
        capture_namespace={}
        exec(compile(ast.Module(body=capture_functions,type_ignores=[]),str(producer_helper),'exec'),capture_namespace)
        capture_templates=capture_namespace['capture_templates']
        prior_metadata=json.loads(Path(plan['metadata_result']['path']).read_text())['metadata']
        import hou
        import _hou
        import pdg
        import _pdg
        import _struct
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg),
                             ('array', array), ('_struct', _struct)]:
            path = Path(module.__file__).resolve()
            actual = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = actual
            assert actual == plan['providers'][name], name
        result['runtime_version'] = hou.applicationVersionString()
        assert hou.applicationVersion() == (22, 0, 508)
        before_scene = tuple(hou.node('/obj').children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec',
                            flags=0, dont_inherit=True, optimize=sys.flags.optimize)
        code_helper = Path(plan['code_helper']['path'])
        assert digest(code_helper) == plan['code_helper']['sha256']
        helper_tree = ast.parse(code_helper.read_text())
        code_namespace = {'types': types, 'struct': struct, 'json': json}
        code_namespace['CODE_FIELDS'] = ast.literal_eval(next(
            n.value for n in helper_tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'CODE_FIELDS' for t in n.targets)))
        selected = [n for n in helper_tree.body
                    if isinstance(n, ast.FunctionDef) and n.name in ('code_value', 'code_snapshot')]
        assert len(selected) == 2
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(code_helper), 'exec'), code_namespace)
        snapshot = code_namespace['code_snapshot']
        for row in plan['binding_methods']:
            owner = row['class']
            name = row['method']
            if owner is None:
                actual = vars(hou)[name]
                expected = next(x for x in reference.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = name
            else:
                actual = vars(vars(hou)[owner])[name]
                cls = next(x for x in reference.co_consts
                           if type(x) is types.CodeType and x.co_name == owner)
                expected = next(x for x in cls.co_consts
                                if type(x) is types.CodeType and x.co_name == name)
                target_name = owner + '_' + name
            target_name=row.get('native_target',target_name)
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ == (tuple(row['expected_defaults']) if 'expected_defaults' in row else None) and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType
                          and native.__module__ == '_hou' and native.__name__ == target_name}
            if 'additional_native_targets' in row:
                for extra in row['additional_native_targets']:
                    target=getattr(_hou,extra)
                    checks['builtin_'+extra]=(type(target) is types.BuiltinFunctionType and target.__module__=='_hou' and target.__name__==extra)
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values()), (owner, name, checks)
        assert builtins.memoryview is memoryview and array.array('f').itemsize == 4
        result['numeric_storage'] = {'float_itemsize': 4, 'byteorder': sys.byteorder}
        setup = result['setup'] = {'stage':'metadata','verbs':[]}
        retained_verbs=[]
        configurations=[
            {'ngrids':[{'enable#':True,'name#':'density','class#':2,'type#':0,'precision#':0,'bgfloat#':0.0}],
             'source':0,'voxelsize':1.0,'size':(1.0,1.0,1.0),'center':(0.0,0.0,0.0)},
            {'numprims':[{'primitive#':'density','outtype#':6,'optional#':False}],
             'densifyvdb':False,'setprecision':True,'precision':2}]
        # Resolve BOTH exact producers and validate metadata before any configuration.
        for index, selection in enumerate(plan['verbs']):
            row={'selection':selection,'stage':'category'}; setup['verbs'].append(row)
            category=getattr(hou,selection['category_function'])()
            assert type(category) is hou.OpNodeTypeCategory
            verb=category.nodeVerb(selection['name'])
            row['verb_type']=type(verb).__name__
            if type(verb) is not getattr(hou,selection['verb_class']): raise PrerequisiteUnavailable('Exact producer unavailable')
            minimum=verb.minNumInputs();row['minimum_inputs']=safe_value(minimum)
            assert type(minimum) is int and minimum==0
            node_types=category.nodeTypes();assert type(node_types) is dict
            node_type=node_types.get(selection['name']);row['node_type']=type(node_type).__name__
            assert type(node_type) is getattr(hou,selection['node_type_class'])
            group=node_type.parmTemplateGroup();assert type(group) is hou.ParmTemplateGroup
            entries=group.entries()
            row['template_observations']={}
            capture_templates(entries,row['template_observations'],hou,m_namespace['metadata_value'],m_namespace['bounded_strings'])
            assert not row['template_observations']['metadata_truncated']
            assert row['template_observations']['templates']==prior_metadata[index]['templates']
            templates={}
            def collect(values,depth=0):
                assert type(values) is tuple and depth<=8
                for template in values:
                    assert len(templates)<512
                    name=template.name();assert name not in templates
                    templates[name]=template
                    if type(template) is hou.FolderParmTemplate: collect(template.parmTemplates(),depth+1)
            collect(entries)
            row['toggle_defaults']=[]
            for name,template in templates.items():
                if type(template) is hou.ToggleParmTemplate:
                    item={'name':name};row['toggle_defaults'].append(item)
                    actual=template.defaultValue();item.update(type=type(actual).__name__,value=safe_value(actual))
                    assert type(actual) is bool
            defaults=verb.parms();row['defaults']={}
            configuration_value(defaults,row['defaults'],hou,safe_value)
            requested=configurations[index]
            row['requested_configuration']=requested
            row['request_domain']={}
            validate_request(requested,templates,plan['menu_choices'][index],hou,row['request_domain'])
            retained_verbs.append((verb,templates,row))
        # Configure and read back both before ANY execution.
        for index,(verb,templates,row) in enumerate(retained_verbs):
            row['stage']='configure'
            returned=verb.setParms(configurations[index]);row['configure_return']=safe_value(returned)
            row['configure_return_type']=type(returned).__name__;assert returned is None
            actual=verb.parms();row['actual_configuration']={}
            configuration_value(actual,row['actual_configuration'],hou,safe_value)
            check_configuration(actual,configurations[index],templates,hou)
            row['configuration_verified']=True;row['stage']='configured'
        setup['stage']='owned_sop_geometry'
        geometry=hou.Geometry();register(geometry,'sop_output')
        setup['geometry_type']=type(geometry).__name__;assert type(geometry) is hou.Geometry
        setup['stage']='sop_execute';result['fixture_execution_attempts']+=1
        sop_return=retained_verbs[0][0].execute(geometry,[])
        setup['sop_return_type']=type(sop_return).__name__;setup['sop_return']=safe_value(sop_return)
        assert sop_return is None
        setup['stage']='sop_result_bounds'
        setup['sop_grid']={}
        sop_snapshot=bounded_sop(geometry,setup['sop_grid'],hou,safe_value)
        setup['stage']='cop_execute';result['fixture_execution_attempts']+=1
        outputs=retained_verbs[1][0].execute({'geometry':geometry})
        setup['outputs_type']=type(outputs).__name__
        if type(outputs) is not dict:
            register(outputs,'unexpected_output_container');raise PrerequisiteUnavailable('Producer did not return dictionary')
        setup['outputs_count']=len(outputs);setup['output_aliases']=[]
        setup['output_alias_metadata_truncated']=len(outputs)>16
        for index,(key,value) in enumerate(outputs.items()):
            register(value,'producer_output_'+str(index))
            if index<16: setup['output_aliases'].append({'index':index,'key_type':type(key).__name__,
                'key':key[:256] if type(key) is str else safe_value(key),
                'key_length':len(key) if type(key) is str else None,'value_type':type(value).__name__,
                'owned_index':next((i for i,item in enumerate(owned) if item is value),None)})
        # Exact output keys observed in retained v3, with explicit named layer selection.
        assert len(outputs)==2 and all(type(key) is str for key in outputs) and set(outputs)=={'layer','0'}
        setup['sop_after_cop']={}
        assert bounded_sop(geometry,setup['sop_after_cop'],hou,safe_value)==sop_snapshot
        source_attribute=outputs['layer'];setup['source']={}
        nano_fixture(source_attribute,setup['source'],hou,safe_value,writable=False)
        setup['source_raw']={};raw=bounded_serialized(source_attribute,setup['source_raw'])
        result['producer_prerequisite_passed']=True
        clone_ids=set()
        for form in ('bytes','array','memoryview','text'):
            observed={'identity':'hou.NanoVDB.setFromRawNanoVDB','form':form,'passed':False,'stage':'freeze'}
            result['observations'].append(observed)
            try:
                attribute=source_attribute.freeze();register(attribute,'frozen_'+form)
                observed['frozen_type']=type(attribute).__name__
                observed['distinct_from_source']=attribute is not source_attribute
                observed['distinct_from_prior_clones']=id(attribute) not in clone_ids
                assert type(attribute) is hou.NanoVDB and observed['distinct_from_source'] and observed['distinct_from_prior_clones']
                clone_ids.add(id(attribute))
                observed['fixture']={};nano_fixture(attribute,observed['fixture'],hou,safe_value,writable=True)
                setter=attribute.setFromRawNanoVDB
                assert setter.__func__ is vars(hou.NanoVDB)['setFromRawNanoVDB']
                if form=='bytes': value=raw
                elif form=='array': value=array.array('B',raw)
                elif form=='memoryview':
                    value=memoryview(raw);views.append(value)
                else: value=raw.decode('utf-8','surrogateescape')
                observed['input_type']=type(value).__name__;observed['byte_length']=len(raw)
                before=payload_bytes(value);observed['input_sha256']=hashlib.sha256(before).hexdigest()
                assert before==raw
                observed['stage']='setter';result['target_calls_attempted']+=1
                returned=setter(value);observed['returned_type']=type(returned).__name__;observed['returned_value']=safe_value(returned)
                observed['stage']='written_raw';observed['written_raw']={}
                readback=bounded_serialized(attribute,observed['written_raw'])
                observed['input_preserved']=payload_bytes(value)==before
                observed['written_fixture']={};nano_fixture(attribute,observed['written_fixture'],hou,safe_value,writable=True)
                observed['source_after_raw']={};source_after=bounded_serialized(source_attribute,observed['source_after_raw'])
                observed['original_preserved']=source_after==raw
                observed['sop_after_target']={}
                observed['sop_preserved']=bounded_sop(geometry,observed['sop_after_target'],hou,safe_value)==sop_snapshot
                observed['passed']=returned is None and readback==raw and observed['input_preserved'] and observed['original_preserved'] and observed['sop_preserved']
                observed['stage']='completed';assert observed['passed']
            except BaseException as error:
                observed.update(error_type=type(error).__name__,passed=False)
                if not isinstance(error,Exception) or isinstance(error,PrerequisiteUnavailable): raise
        result['finite_expected_contract_passed'] = len(result['observations']) == 4 and all(x['passed'] for x in result['observations'])
        assert result['finite_expected_contract_passed']
        result['complete'] = True
    except BaseException as error:
        primary = error
        result['error_type'] = type(error).__name__
        result['traceback'] = traceback.format_exc()
    finally:
        for index, view in reversed(list(enumerate(views))):
            entry = {'kind': 'memoryview_release', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                view.release()
                try: view.tobytes()
                except ValueError: entry['released_read_rejected'] = True
                else: raise AssertionError('Released view remained readable')
                entry['completed'] = True
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        for index, value in reversed(list(enumerate(owned))):
            entry = {'kind': 'owned_output_or_clone', 'index': index, 'completed': False}
            result['cleanup']['attempts'].append(entry)
            try:
                close_owned(value, entry, hou, safe_value, clear_geometry)
            except BaseException as error:
                entry['error_type'] = type(error).__name__
                cleanup_errors.append(error)
        result['producer_prerequisite_failed_before_target'] = not result.get('producer_prerequisite_passed', False)
        result['owned_handle_count'] = len(owned)
        result['memoryview_count'] = len(views)
        result['cleanup']['completed'] = not cleanup_errors and all(x['completed'] for x in result['cleanup']['attempts'])
        try:
            result['scene_preserved'] = before_scene is not None and tuple(hou.node('/obj').children()) == before_scene
            result['contexts_preserved'] = before_contexts is not None and tuple(sorted(pdg.GraphContext.names())) == before_contexts
        except BaseException as error:
            result['preservation_error_type'] = type(error).__name__
            cleanup_errors.append(error)
        result['cleanup_error_types'] = [type(x).__name__ for x in cleanup_errors]
        result['complete'] = result['complete'] and result['cleanup']['completed'] and result.get('scene_preserved', False) and result.get('contexts_preserved', False)
        signal.alarm(0)
        (root/'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    if primary is not None: raise primary
    if cleanup_errors: raise cleanup_errors[0]
    assert result['complete']


if __name__ == '__main__':
    main()
