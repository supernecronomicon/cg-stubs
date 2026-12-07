"""Inspect bounded public VDB producer metadata; never configure or execute it."""
import ast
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

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture_templates(entries, observed, hou, metadata_value, bounded_strings):
    """Inspect folders and multiparm children with finite node/depth budgets."""
    observed['entries_type'] = type(entries).__name__
    observed['templates'] = []
    observed['limits'] = {'nodes': 512, 'depth': 8}
    assert type(entries) is tuple
    observed['entries_count'] = len(entries)
    def scan(values, path, depth):
        for index, template in enumerate(values):
            if len(observed['templates']) >= 512:
                observed['node_limit_reached'] = True
                return
            row = {'path': path + [index], 'depth': depth,
                   'class': type(template).__name__, 'stage': 'name'}
            observed['templates'].append(row)
            try:
                name = template.name()
                row['name_type'] = type(name).__name__
                row['name_observation'] = metadata_value(name)
                assert type(name) is str and len(name) <= 256
                row['name'] = name
                row['stage'] = 'label'
                row['label'] = metadata_value(template.label())
                row['stage'] = 'components'
                row['components'] = metadata_value(template.numComponents())
                if type(template) is hou.FolderParmTemplate:
                    row['stage'] = 'folder_type'
                    kind = template.folderType()
                    row['folder_type_class'] = type(kind).__name__
                    row['folder_type_value'] = metadata_value(kind)
                    assert type(kind) is hou.EnumValue
                    row['stage'] = 'folder_type_name'
                    kind_name = kind.name()
                    row['folder_type_name'] = metadata_value(kind_name)
                    assert type(kind_name) is str and len(kind_name) <= 256
                    row['stage'] = 'folder_default'
                    default = template.defaultValue()
                    row['folder_default_type'] = type(default).__name__
                    row['folder_default'] = metadata_value(default)
                    assert type(default) is int
                    row['stage'] = 'folder_children'
                    children = template.parmTemplates()
                    row['children_type'] = type(children).__name__
                    assert type(children) is tuple
                    row['children_count'] = len(children)
                    if depth >= 8:
                        row['depth_limit_reached'] = bool(children)
                    else:
                        scan(children, row['path'], depth + 1)
                else:
                    if type(template) in (hou.FloatParmTemplate, hou.IntParmTemplate,
                                          hou.StringParmTemplate, hou.MenuParmTemplate):
                        row['stage'] = 'default'
                        row['default'] = metadata_value(template.defaultValue())
                    if type(template) in (hou.IntParmTemplate, hou.StringParmTemplate, hou.MenuParmTemplate):
                        row['stage'] = 'menu_items'
                        row['menu_items'] = bounded_strings(template.menuItems(), 64)
                        row['stage'] = 'menu_labels'
                        row['menu_labels'] = bounded_strings(template.menuLabels(), 64)
                row['stage'] = 'completed'
            except BaseException as error:
                row['error_type'] = type(error).__name__
                raise
    scan(entries, [], 0)
    observed['captured_nodes'] = len(observed['templates'])
    observed['metadata_truncated'] = bool(observed.get('node_limit_reached')) or any(
        row.get('depth_limit_reached', False) for row in observed['templates'])


def main():
    root = Path(sys.argv[1])
    plan_path = Path(sys.argv[2])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'metadata_only': True, 'target_setter_calls': 0,
              'configuration_calls': 0, 'verb_execution_calls': 0, 'freeze_calls': 0,
              'payloads_prepared': 0, 'newly_typed_delta': 0,
              'existing_signature_improvements': 0, 'public_owner_discoveries': 0,
              'exercise_sha256': digest(__file__), 'plan_sha256': digest(plan_path),
              'actual_providers': {}, 'source_bindings': {}, 'metadata': {}}
    before_scene = before_contexts = None
    primary = None
    def expired(signum, frame):
        raise TimeoutError('NanoVDB metadata deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        metadata_helper = Path(plan['metadata_helper']['path'])
        assert digest(metadata_helper) == plan['metadata_helper']['sha256']
        helper_tree = ast.parse(metadata_helper.read_text())
        selected = [n for n in helper_tree.body if isinstance(n, ast.FunctionDef)
                    and n.name in ('metadata_value', 'bounded_strings')]
        assert len(selected) == 2
        helper_namespace = {'math': math}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(metadata_helper), 'exec'), helper_namespace)
        metadata_value = helper_namespace['metadata_value']
        bounded_strings = helper_namespace['bounded_strings']
        result['metadata_helper_sha256'] = digest(metadata_helper)
        import hou
        import _hou
        import pdg
        import _pdg
        for name, module in [('hou', hou), ('_hou', _hou), ('_pdg', _pdg)]:
            path = Path(module.__file__).resolve()
            observed = {'path': str(path), 'sha256': digest(path)}
            result['actual_providers'][name] = observed
            assert observed == plan['providers'][name], name
        assert hou.applicationVersion() == (22, 0, 508)
        result['runtime_version'] = hou.applicationVersionString()
        before_scene = tuple(hou.node('/obj').children())
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        helper = Path(plan['code_helper']['path'])
        assert digest(helper) == plan['code_helper']['sha256']
        tree = ast.parse(helper.read_text())
        namespace = {'types': types, 'json': json, 'struct': struct,
                     'CODE_FIELDS': ast.literal_eval(next(x.value for x in tree.body
                         if isinstance(x, ast.Assign) and any(isinstance(t, ast.Name)
                         and t.id == 'CODE_FIELDS' for t in x.targets)))}
        functions = [x for x in tree.body if isinstance(x, ast.FunctionDef)
                     and x.name in ('code_value', 'code_snapshot')]
        assert len(functions) == 2
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(helper), 'exec'), namespace)
        snapshot = namespace['code_snapshot']
        source = Path(plan['providers']['hou']['path'])
        reference = compile(source.read_text(), str(source), 'exec', flags=0,
                            dont_inherit=True, optimize=sys.flags.optimize)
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
            native = getattr(_hou, target_name)
            checks = {'exact_function': type(actual) is types.FunctionType,
                      'globals_are_hou': actual.__globals__ is vars(hou),
                      'extension_binding': actual.__globals__.get('_hou') is _hou,
                      'defaults': actual.__defaults__ is None and actual.__kwdefaults__ is None,
                      'no_closure': actual.__closure__ is None,
                      'source_code': snapshot(actual.__code__) == snapshot(expected),
                      'builtin_target': type(native) is types.BuiltinFunctionType
                          and native.__module__ == '_hou' and native.__name__ == target_name}
            result['source_bindings'][(owner + '.' if owner else '') + name] = checks
            assert all(checks.values()), (owner, name, checks)
        result['metadata'] = []
        for selection in plan['verbs']:
            m = {'selection': selection, 'stage': 'category'}
            result['metadata'].append(m)
            category = getattr(hou, selection['category_function'])()
            m['category_type'] = type(category).__name__
            assert type(category) is hou.OpNodeTypeCategory
            category_name = category.name()
            m['category_name'] = metadata_value(category_name)
            assert type(category_name) is str and len(category_name) <= 256
            m['stage'] = 'verb'
            verb = category.nodeVerb(selection['name'])
            m['verb_type'] = type(verb).__name__
            if type(verb) is not getattr(hou, selection['verb_class']):
                m['prerequisite_unavailable'] = 'Exact public verb absent or wrong type'
                continue
            required = verb.minNumInputs()
            m['minimum_inputs_type'] = type(required).__name__
            m['minimum_inputs'] = metadata_value(required)
            assert type(required) is int and 0 <= required <= 16
            defaults = verb.parms()
            m['defaults_type'] = type(defaults).__name__
            assert type(defaults) is dict
            m['defaults_count'] = len(defaults)
            m['defaults_truncated'] = len(defaults) > 512
            m['defaults'] = []
            for index, (name, value) in enumerate(defaults.items()):
                if index >= 512: break
                row = {'index': index, 'name_type': type(name).__name__,
                       'name': metadata_value(name), 'value': metadata_value(value)}
                m['defaults'].append(row)
                assert type(name) is str and len(name) <= 256
            m['stage'] = 'node_type'
            node_types = category.nodeTypes()
            m['node_types_type'] = type(node_types).__name__
            assert type(node_types) is dict
            m['node_types_count'] = len(node_types)
            node_type = node_types.get(selection['name'])
            m['node_type_type'] = type(node_type).__name__
            if type(node_type) is not getattr(hou, selection['node_type_class']):
                m['prerequisite_unavailable'] = 'Exact public node type absent or wrong type'
                continue
            group = node_type.parmTemplateGroup()
            m['group_type'] = type(group).__name__
            assert type(group) is hou.ParmTemplateGroup
            m['stage'] = 'all_entries_including_multiparms'
            capture_templates(group.entries(), m, hou, metadata_value, bounded_strings)
            m['stage'] = 'metadata_only_stop_before_configuration_and_execution'
        # No setParms, cook, execute, freeze, raw data or target setter operation.
        result['complete'] = True
    except BaseException as error:
        primary = error
        result['error_type'] = type(error).__name__
        result['traceback'] = traceback.format_exc()
    finally:
        try:
            result['scene_preserved'] = before_scene is not None and tuple(hou.node('/obj').children()) == before_scene
            result['contexts_preserved'] = before_contexts is not None and tuple(sorted(pdg.GraphContext.names())) == before_contexts
        except BaseException as error:
            result['preservation_error_type'] = type(error).__name__
            result['complete'] = False
            if primary is None:
                primary = error
        result['complete'] = result['complete'] and result.get('scene_preserved', False) and result.get('contexts_preserved', False)
        signal.alarm(0)
        (root/'native.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
