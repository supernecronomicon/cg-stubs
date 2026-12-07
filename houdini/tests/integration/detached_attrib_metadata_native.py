"""Inspect one public Copernicus verb prerequisite; never configure or execute it."""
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


def metadata_value(value, depth=0):
    """Bound primitive parameter metadata without invoking opaque protocols."""
    kind = type(value)
    if kind in (type(None), bool, int):
        return value
    if kind is float and math.isfinite(value):
        return value
    if kind is str:
        return {'type': 'str', 'count': len(value), 'prefix': value[:256], 'truncated': len(value) > 256}
    if kind in (tuple, list) and depth < 2:
        return {'type': kind.__name__, 'count': len(value),
                'prefix': [metadata_value(x, depth + 1) for x in value[:16]],
                'truncated': len(value) > 16}
    return {'type_module': kind.__module__, 'type_name': kind.__name__}


def bounded_strings(value, limit):
    observed = {'type': type(value).__name__}
    if type(value) not in (tuple, list):
        return observed
    observed.update(count=len(value), prefix=[metadata_value(x) for x in value[:limit]],
                    truncated=len(value) > limit)
    return observed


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
        raise TimeoutError('Detached attribute metadata deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    try:
        for path, expected in plan['input_files'].items():
            assert digest(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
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
        m = result['metadata']
        m['stage'] = 'category'
        category = hou.copNodeTypeCategory()
        m['category_type'] = type(category).__name__
        assert type(category) is hou.OpNodeTypeCategory
        category_name = category.name()
        m['category_name'] = metadata_value(category_name)
        assert type(category_name) is str and len(category_name) <= 256
        m['stage'] = 'verb'
        verb = category.nodeVerb('attribute')
        m['verb_type'] = type(verb).__name__
        if type(verb) is not hou.CopVerb:
            m['prerequisite_unavailable'] = 'Public attribute CopVerb absent or wrong type'
        else:
            required = verb.minNumInputs()
            m['minimum_inputs'] = metadata_value(required)
            assert type(required) is int and 0 <= required <= 16
            defaults = verb.parms()
            m['defaults_type'] = type(defaults).__name__
            assert type(defaults) is dict
            m['defaults_count'] = len(defaults)
            selected = ('signature', 'sizemethod', 'size', 'f1', 'f2', 'f3', 'f4', 'i', 'class', 'typeinfo')
            m['selected_defaults'] = {name: {'present': name in defaults,
                'value': metadata_value(defaults[name]) if name in defaults else None}
                for name in selected}
            m['stage'] = 'node_type'
            node_types = category.nodeTypes()
            m['node_types_type'] = type(node_types).__name__
            assert type(node_types) is dict
            m['node_types_count'] = len(node_types)
            node_type = node_types.get('attribute')
            m['node_type_type'] = type(node_type).__name__
            if type(node_type) is not hou.OpNodeType:
                m['prerequisite_unavailable'] = 'Exact public attribute node type absent or wrong type'
            else:
                group = node_type.parmTemplateGroup()
                m['group_type'] = type(group).__name__
                assert type(group) is hou.ParmTemplateGroup
                entries = group.entriesWithoutFolders()
                m['entries_type'] = type(entries).__name__
                assert type(entries) is tuple
                m['entries_count'] = len(entries)
                m['templates_truncated'] = len(entries) > 512
                m['selected_templates'] = []
                m['template_scan'] = []
                for index, template in enumerate(entries[:512]):
                    entry = {'index': index, 'class': type(template).__name__, 'stage': 'name'}
                    m['template_scan'].append(entry)
                    try:
                        name = template.name()
                        entry['name_type'] = type(name).__name__
                        entry['name_observation'] = metadata_value(name)
                        assert type(name) is str and len(name) <= 256
                        entry['name'] = name
                        if name not in selected:
                            entry['stage'] = 'unselected_name'
                            continue
                        m['selected_templates'].append(entry)
                        entry['stage'] = 'label'
                        entry['label'] = metadata_value(template.label())
                        entry['stage'] = 'components'
                        entry['components'] = metadata_value(template.numComponents())
                        if type(template) in (hou.FloatParmTemplate, hou.IntParmTemplate,
                                              hou.StringParmTemplate, hou.MenuParmTemplate):
                            entry['stage'] = 'default'
                            entry['default'] = metadata_value(template.defaultValue())
                        if type(template) in (hou.IntParmTemplate, hou.StringParmTemplate, hou.MenuParmTemplate):
                            entry['stage'] = 'menu_items'
                            entry['menu_items'] = bounded_strings(template.menuItems(), 64)
                            entry['stage'] = 'menu_labels'
                            entry['menu_labels'] = bounded_strings(template.menuLabels(), 64)
                        entry['stage'] = 'completed'
                    except BaseException as error:
                        entry['error_type'] = type(error).__name__
                        raise
                m['source_supported_selection_pending'] = True
        # Deliberate unconditional end: no setParms, execute, freeze or payload operation.
        m['stage'] = 'metadata_only_stop_before_configuration_and_execution'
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
