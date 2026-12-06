"""Discriminate static inventory from dynamic discovery and foreign traversal."""
from pathlib import Path
import hashlib
import json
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
        for field in ('exercise_ref', 'collector_ref'):
            ref = evidence[field]
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())
