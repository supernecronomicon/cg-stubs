"""Discriminate static inventory from dynamic discovery and foreign traversal."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from static_loaded_surface import InventoryLimit, collect


class StaticSurfaceTest(unittest.TestCase):
    def helpers(self):
        class Bindings:
            def __init__(self):
                self.values = {}
            def canonical(self, identity, value):
                found = self.values.setdefault(id(value), (value, identity))
                assert found[0] is value
                return found[1]
        return SimpleNamespace(BindingIndex=Bindings, MODULE_ALIASES={},
                               owned_provider=lambda provider, root: provider == root)

    def test_stored_dictionaries_bypass_discovery_and_descriptors(self):
        touched = []
        class Meta(type):
            def __getattribute__(self, name):
                touched.append(name)
                raise AssertionError('custom class metadata evaluated')
            def __dir__(self):
                raise AssertionError('class discovery evaluated')
        class Descriptor:
            def __getattribute__(self, name):
                if name == '__class__':
                    raise AssertionError('custom __class__ evaluated')
                return object.__getattribute__(self, name)
            def __get__(self, instance, owner):
                raise AssertionError('API descriptor evaluated')
            def __repr__(self):
                raise AssertionError('representation evaluated')
        class Owned(metaclass=Meta):
            __module__ = 'hou'
            field = Descriptor()
            @property
            def value(self):
                raise AssertionError('property evaluated')
            def method(self):
                raise AssertionError('target method invoked')
        class Scope(ModuleType):
            def __getattribute__(self, name):
                raise AssertionError('module lookup evaluated')
            def __dir__(self):
                raise AssertionError('module discovery evaluated')
        module = Scope('hou')
        ModuleType.__getattribute__(module, '__dict__')['Owned'] = Owned
        result = {'rows': []}
        collect({'hou': module}, self.helpers(), result)
        self.assertEqual(touched, [])
        self.assertTrue(result['traversal_finished'])
        self.assertEqual(next(r for r in result['rows'] if r['identity'] == 'hou.Owned.value')['kind'], 'property')

    def test_alias_cycles_foreign_classes_and_singletons_stay_bounded(self):
        module = ModuleType('hou')
        class Owned:
            __module__ = 'hou'
            def method(self):
                pass
        class Foreign:
            __module__ = 'foreign'
            Explosive = Owned
        Owned.Cycle = Owned
        module.A = Owned
        module.B = Owned
        module.Foreign = Foreign
        module.self = module
        module.singleton = Owned()
        result = {'rows': []}
        collect({'hou': module}, self.helpers(), result)
        self.assertEqual(result['classes_inspected'], 1)
        self.assertEqual(result['namespaces_inspected'], 1)
        kinds = {r['identity']: r['kind'] for r in result['rows']}
        self.assertEqual(kinds['hou.B'], 'class_alias')
        self.assertEqual(kinds['hou.A.Cycle'], 'class_alias')
        self.assertEqual(kinds['hou.Foreign'], 'excluded_foreign_class')
        self.assertNotIn('hou.Foreign.Explosive', kinds)
        self.assertEqual(kinds['hou.singleton'], 'excluded_instance_or_constant')

    def test_resource_stop_keeps_partial_output_and_escapes_exception_handlers(self):
        result = {'rows': []}
        with self.assertRaises(InventoryLimit):
            collect({'hou': ModuleType('hou')}, self.helpers(), result, max_members=1)
        self.assertNotIn('traversal_finished', result)
        self.assertFalse(issubclass(InventoryLimit, Exception))
        result = {'rows': []}
        with self.assertRaises(InventoryLimit):
            collect({'hou': ModuleType('hou')}, self.helpers(), result, max_namespaces=0)
        self.assertNotIn('traversal_finished', result)

    def test_selected_namespace_inspects_type_without_touching_instance(self):
        touched = []
        class Namespace:
            __module__ = 'hou'
            def __getattribute__(self, name):
                touched.append(name)
                raise AssertionError('namespace instance accessed')
            @property
            def explosive(self):
                raise AssertionError('property bound')
            def action(self):
                raise AssertionError('API invoked')
        module = ModuleType('hou')
        module.ns = Namespace()
        module.same = module.ns
        result = {'rows': []}
        collect({'hou': module}, self.helpers(), result,
                namespace_instances=('hou.ns', 'hou.same'))
        self.assertEqual(touched, [])
        self.assertEqual(result['selected_namespace_instances'], ['hou.ns', 'hou.same'])
        rows = {row['identity']: row for row in result['rows'] if row['kind'] == 'singleton_namespace'}
        self.assertEqual(rows['hou.ns']['canonical_binding'], rows['hou.same']['canonical_binding'])
        self.assertEqual(sum(row['kind'] == 'class_alias' for row in result['rows']), 1)
        self.assertEqual(sum(row['identity'].endswith('.action') for row in result['rows']), 1)
        missing = {'rows': []}
        with self.assertRaises(InventoryLimit):
            collect({'hou': module}, self.helpers(), missing, namespace_instances=('hou.absent',))
        self.assertNotIn('traversal_finished', missing)

    def test_fixed_metadata_does_not_expand_dictionary_based_admission(self):
        touched = []
        class Meta(type):
            def __getattribute__(self, name):
                touched.append(name)
                raise AssertionError('metaclass lookup')
        class Owned(metaclass=Meta):
            __module__ = 'hou'
            def work(self):
                raise AssertionError('target invoked')
        module = ModuleType('hou')
        module.Owned, module.MissingModule = Owned, int
        helpers = self.helpers()
        # An accidental switch to fixed-provider admission would now admit int.
        helpers.owned_provider = lambda provider, root: provider in ('hou', 'builtins')
        result = {'rows': []}
        collect({'hou': module}, helpers, result)
        rows = {row['identity']: row for row in result['rows']}
        self.assertEqual(touched, [])
        self.assertEqual(rows['hou.Owned.work']['owner_provider'], 'hou')
        self.assertEqual(rows['hou.Owned.__dir__']['owner_provider'], 'builtins')
        self.assertEqual(rows['hou.Owned.__dir__']['owner'], 'builtins.object')
        self.assertEqual(rows['hou.MissingModule']['kind'], 'excluded_foreign_class')
        self.assertNotIn('hou.MissingModule.__dir__', rows)
        self.assertEqual(result['classes_inspected'], 1)

    def test_function_metadata_keeps_aliases_without_invocation_or_formatting(self):
        class Explosive:
            def __str__(self):
                raise AssertionError('metadata formatted')
            __repr__ = __str__
        class BadModule:
            __module__ = Explosive()
            def inherited(self):
                raise AssertionError('target invoked')
        class Accepted(BadModule):
            __module__ = 'hou'
        def original():
            raise AssertionError('function invoked')
        original.__module__ = 'hou'
        original.__qualname__ = 'original'
        module = ModuleType('hou')
        module.Alias, module.OtherAlias, module.builtin = original, original, len
        module.BadModule = BadModule
        module.Accepted = Accepted
        result = {'rows': []}
        collect({'hou': module}, self.helpers(), result)
        rows = {row['identity']: row for row in result['rows']}
        self.assertEqual(rows['hou.Alias']['function_name'], 'original')
        self.assertEqual(rows['hou.OtherAlias']['function_qualname'], 'original')
        self.assertEqual(rows['hou.Alias']['canonical_binding'], rows['hou.OtherAlias']['canonical_binding'])
        self.assertEqual(rows['hou.builtin']['function_qualname'], 'len')
        self.assertEqual(rows['hou.BadModule']['provider'], '')
        self.assertEqual(rows['hou.Accepted.inherited']['owner_provider'], '')

    def test_saved_metadata_scope_and_zero_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/static-loaded-surface-evidence.json').read_text())
        native = evidence['native']
        self.assertEqual(sum(native['kind_counts'].values()), native['rows'])
        self.assertEqual(native['namespaces_inspected'], len(evidence['namespace_identities']))
        self.assertEqual(native['classes_inspected'], native['kind_counts']['class'])
        self.assertEqual(native['property_exposures'], native['kind_counts']['property'])
        self.assertEqual(native['raw_callable_exposures_including_foreign'],
                         native['kind_counts']['callable'] + native['kind_counts']['function'])
        comparison = evidence['comparison']
        self.assertEqual(sum(comparison['status_counts'].values()), comparison['public_callable_exposures_compared'])
        self.assertEqual(sum(comparison['candidate_name_counts'].values()), comparison['owned_declared_unresolved_candidates'])
        self.assertEqual(len(evidence['priority_candidates']), 4)
        self.assertEqual(len({r['canonical_binding'] for r in evidence['priority_candidates']}), 2)
        self.assertTrue(all(r['status'] == 'unresolved_index' for r in evidence['priority_candidates']))
        self.assertEqual(comparison['indexed_needs_annotation'], 0)
        inspection = evidence['installed_inspection']
        self.assertEqual(inspection['expression_count'], 642)
        self.assertEqual(inspection['representation_str_returns'], 571)
        self.assertEqual(inspection['non_any_attribute_types'] + len(inspection['any_attribute_expressions']), 642)
        self.assertEqual(set(inspection['any_attribute_expressions']), {r['identity'] for r in evidence['priority_candidates']})
        self.assertEqual(inspection['explicit_scheduler_import_baseline']['attr_defined_errors'], 4)
        for field in ('newly_typed', 'existing_signature_improvements',
                      'property_annotation_improvements', 'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[field], 0)
        for field in ('exercise_ref',):
            ref = evidence[field]
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())


    def test_namespace_discovery_keeps_missing_route_and_zero_usage_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/namespace-discovery-evidence.json').read_text())
        self.assertEqual(len(evidence['selected_namespace_instances']), 22)
        self.assertEqual(evidence['native']['selected_cohort'], '22/22')
        self.assertFalse(evidence['full_public_denominator_known'])
        rows = evidence['rows']
        callables = [row for row in rows if row['kind'] != 'property']
        self.assertEqual(len(callables), 1181)
        self.assertEqual(len({row['canonical_binding'] for row in callables}), 583)
        self.assertEqual(sum(row['kind'] == 'property' for row in rows), 124)
        self.assertEqual(evidence['comparison']['owner_reconciliation_counts'],
                         {'direct_typed': 404, 'runtime_owner_typed': 136, 'unresolved_owner': 641})
        inspection = evidence['installed_name_inspection']
        self.assertEqual(inspection['expression_count'], 1181)
        self.assertEqual(inspection['diagnostics'], 142)
        self.assertEqual(inspection['missing_class_route'], 'hou.ik.targetType')
        missing = [row for row in inspection['rows'] if '[attr-defined]' in row['diagnostic']]
        self.assertEqual(len(missing), 22)
        self.assertTrue(all(row['identity'].startswith('hou.ik.targetType.') for row in missing))
        self.assertEqual(inspection['ordinary_method_errors'], 0)
        self.assertEqual(inspection['ordinary_method_any'], 0)
        for field in ('newly_typed', 'existing_signature_improvements',
                      'property_annotation_improvements', 'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[field], 0)
        for field in ('exercise_ref', 'typing_exercise_ref'):
            ref = evidence[field]
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())
        frozen = evidence['collector_ref']
        self.assertNotIn('file', frozen)
        old = subprocess.check_output(['git', 'show', frozen['source_revision'] + ':houdini/' + frozen['path']], cwd=root)
        self.assertEqual(hashlib.sha256(old).hexdigest(), frozen['sha256'])
        historical = json.loads((root / 'tests/integration/static-loaded-surface-evidence.json').read_text())
        fingerprint = historical['collector_ref']
        self.assertNotIn('file', fingerprint)
        self.assertEqual(fingerprint['path'], 'tests/integration/static_loaded_surface.py')
        self.assertTrue(fingerprint['source_revision'].startswith('e521be5'))
        self.assertEqual(fingerprint['sha256'], 'c95af3fbd899f9669c6151f0399e4cec6d9b45372c7f21490fa46190da006cdb')

    def test_enum_route_followup_repairs_one_export_without_usage_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/ik-enum-route-evidence.json').read_text())
        native = evidence['native']
        self.assertTrue(native['same_backing_class'])
        self.assertTrue(native['distinct_stored_constants'])
        self.assertEqual(native['target_method_invocations'], 0)
        self.assertEqual(set(native['constants']), {'Position', 'Orientation', 'All'})
        self.assertTrue(all(row['exact_enum_value_type'] for row in native['constants'].values()))
        self.assertEqual(evidence['export_improvements'], 1)
        self.assertEqual(evidence['functions'], [])
        for field in ('newly_typed', 'existing_signature_improvements',
                      'property_annotation_improvements', 'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[field], 0)
        installed = json.loads((root / evidence['installed_static']['evidence_ref']['file']).read_text())
        followup = installed['name_inspection_followup']
        self.assertEqual((followup['missing_route_before'], followup['missing_route_after']), (22, 0))
        self.assertEqual(followup['remaining_operator_diagnostics'], 124)
        self.assertEqual(installed['installed_static']['diagnostics']['ik_enum_route_positive.py'], [])
        self.assertEqual(installed['installed_static']['diagnostics']['ik_enum_route_negative.py'],
                         [[5, 5, 'attr-defined'], [6, 31, 'arg-type'], [7, 5, 'call-arg']])
        import ast
        for path in ('annotations/hou.pyi', 'stubs/hou-stubs/__init__.pyi'):
            cls = next(node for node in ast.parse((root / path).read_text()).body
                       if isinstance(node, ast.ClassDef) and node.name == 'ik')
            alias = next(node for node in cls.body if isinstance(node, ast.AnnAssign)
                         and ast.unparse(node.target) == 'targetType')
            self.assertEqual(ast.unparse(alias.value), '_ik_targetType')
            self.assertEqual(ast.unparse(alias.annotation), 'TypeAlias')
