"""Protect the census boundary: declarations and correspondences are not owners."""
import json
from pathlib import Path
import tempfile
import unittest

from public_callable_declarations import EVIDENCE, census, reconcile_binding_groups, binding_overlap


class CallableDeclarationCensusTest(unittest.TestCase):
    def test_aliases_conflicts_and_unmeasured_members_stay_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / 'tests/integration'
            tests.mkdir(parents=True)
            (root / 'annotate').mkdir()
            # The scanner hashes the real resolver but does not load this fixture file.
            (root / 'annotate/compare_public_versions.py').write_text('fixture resolver fingerprint\n')
            hou = root / 'stubs/hou-stubs'
            hou.mkdir(parents=True)
            (hou / '__init__.pyi').write_text('''class A:
    value: int
    @property
    def prop(self) -> int: ...
    def method(self) -> int: ...
Alias = A
''')
            pdg = root / 'stubs/pdg-stubs'
            pdg.mkdir()
            (pdg / '__init__.pyi').write_text('from _pdg import *\n')
            hidden = root / 'stubs/_pdg-stubs'
            hidden.mkdir()
            (hidden / '__init__.pyi').write_text('def unrecorded() -> int: ...\n')
            data = {name: {} for name in EVIDENCE}
            data['loaded-owner-reconciliation-evidence.json'] = {'callables': [
                {'identity': 'hou.A.method', 'kind': 'callable', 'reconciliation_status': 'conflicting_targets'}]}
            data['hou-source-census-evidence.json'] = {'name_comparison': []}
            data['qt-source-class-discovery-evidence.json'] = {'source_assessment': {'rows': []}}
            data['hou-forwarding-discovery-evidence.json'] = {'factory_routes': []}
            data['compiled-qt-model-evidence.json'] = {'native_observations': {'member_rows': []}}
            data['initializer-discovery-evidence.json'] = {'module_aliases': []}
            data['companion-source-evidence.json'] = {'registration_candidates': []}
            for name, contents in data.items():
                (tests / name).write_text(json.dumps(contents))
            mapping = {'rows': [{'public_exposures': {'hou.Alias.method': 'hou.A.method',
                                                     'hou.missing': None}}]}
            (root / 'annotate/public-integration-map.json').write_text(json.dumps(mapping))
            result = census(root)
            self.assertEqual(result['counts']['distinct_resolved_declaration_targets'], 1)
            self.assertEqual(result['counts']['additional_recorded_exposure_spellings'], 2)
            self.assertEqual(result['counts']['unresolved_route_spellings'], 1)
            self.assertEqual(result['public_routes']['hou.Alias.method'], 'hou.A.method')
            self.assertNotIn('pdg.unrecorded', result['public_routes'])
            self.assertNotIn('hou.A.prop', result['public_routes'])
            self.assertNotIn('hou.A.value', result['public_routes'])
            match = result['target_correspondences']['hou.A.method'][0]
            self.assertEqual(match['original_status'], 'conflicting_targets')
            self.assertEqual(match['original_kind'], 'callable')
            self.assertEqual(match['evidence_kind'], 'saved_metadata_correspondence')
            self.assertFalse(result['full_public_denominator_known'])
            self.assertEqual(result['newly_typed'], 0)


class BindingInventoryTest(unittest.TestCase):
    def row(self, route, canonical=None, owner='hou.A.method', provenance='sdk_inherited', kind='callable'):
        return {'identity': route, 'canonical_binding': canonical or route,
                'kind': kind, 'provenance': provenance, 'defining_owner_identity': owner,
                'established_sdk_owner': owner if provenance.startswith('sdk_') and kind == 'callable' else None,
                'reconciliation_status': 'frozen_status', 'annotation_status': 'frozen_annotation'}

    def reconcile(self, rows, declarations=None, **kwargs):
        return reconcile_binding_groups(rows, declarations or {'hou.A.method': {'file': 'stubs/hou-stubs/__init__.pyi', 'line': 3, 'annotation_status': 'annotated_by_existing_check'}}, {}, {},
                                        version='22.0.508', native_result_sha256='a' * 64, **kwargs)

    def test_duplicate_route_and_invalid_group_rejected(self):
        row = self.row('hou.A.method')
        with self.assertRaisesRegex(ValueError, 'Duplicate saved route'):
            self.reconcile([row, row])
        with self.assertRaisesRegex(ValueError, 'Invalid saved canonical binding'):
            self.reconcile([{**row, 'canonical_binding': None}])
        with self.assertRaisesRegex(ValueError, 'Unclassified saved provenance'):
            self.reconcile([{**row, 'provenance': 'unresolved'}])

    def test_capture_key_required(self):
        for version, capture in [('wrong', 'a'*64), ('22.0.508', 'not-a-digest')]:
            with self.assertRaisesRegex(ValueError, 'Invalid capture/version key'):
                reconcile_binding_groups([], {}, {}, {}, version=version, native_result_sha256=capture)

    def test_shared_target_or_source_never_merges_groups(self):
        rows = [self.row('hou.A.method'), self.row('hou.B.method')]
        relations = [{'route': r['identity'], 'source_code': 'same bytes'} for r in rows]
        result = self.reconcile(rows, relations=relations)
        self.assertEqual(result['counts']['same_child_binding_groups'], 2)
        self.assertEqual(result['counts']['current_distinct_established_declaration_owners'], 1)
        self.assertEqual(result['groups'][1]['current_established_declaration_owners'], ['hou.A.method'])
        self.assertEqual(result['groups'][0]['observed_routes'][0]['frozen']['reconciliation_status'], 'frozen_status')
        # Exact saved public-hou route shares the capture's first exception binding.
        public_route = self.row('hou.webServer.APIError.__init__', canonical='pdg.AttribError.__init__', owner='builtins.Exception.__init__', provenance='foreign_inherited')
        crosswalk = self.reconcile([public_route])
        self.assertEqual(crosswalk['groups'][0]['canonical_binding'], 'pdg.AttribError.__init__')
        self.assertEqual(crosswalk['groups'][0]['observed_routes'][0]['identity'], public_route['identity'])
        self.assertEqual(crosswalk['groups'][0]['exclusion'], 'foreign_only_saved_binding_group')

    def test_multi_target_specialization_preserved(self):
        rows = [self.row('hou.A.method'), self.row('hou.B.method', 'hou.A.method')]
        declarations = {name: {'line': line} for line, name in enumerate(('hou.A.method', 'hou.B.method'), 1)}
        relation = {'route': 'hou.B.method', 'evidence': 'inherited-route-conflicts-evidence.json', 'record_index': 0}
        result = self.reconcile(rows, declarations, relations=[relation])
        self.assertEqual(list(result['groups'][0]['current_declarations']), ['hou.A.method', 'hou.B.method'])
        self.assertEqual(result['unresolved_queue'][0]['routes'][0]['reason'], 'conflicting_targets')
        self.assertFalse(result['unresolved_queue'][0]['is_annotation_defect'])
        self.assertEqual(result['unresolved_queue'][0]['routes'][0]['evidence_relations'], [relation])

    def test_foreign_exclusion_and_unresolved_function_not_new_owner(self):
        rows = [self.row('hou.A.__repr__', owner='builtins.object.__repr__', provenance='foreign_inherited'),
                self.row('hou.factory', owner=None, kind='function')]
        result = self.reconcile(rows)
        self.assertEqual(result['counts']['foreign_only_binding_groups'], 1)
        self.assertEqual(result['unresolved_queue'][0]['canonical_binding'], 'hou.factory')
        self.assertEqual(result['unresolved_queue'][0]['routes'][0]['reason'], 'unresolved')
        self.assertEqual(result['counts']['current_distinct_established_declaration_owners'], 0)

    def test_derived_routes_require_exact_observed_representative(self):
        row = self.row('hou.A.method')
        derived = {'identity': 'hou.Alias.method', 'canonical_binding': 'hou.A.method', 'observed_member_identity': 'hou.A.method'}
        result = self.reconcile([row], derived=[derived])
        self.assertEqual(result['counts']['saved_exposure_routes'], 1)
        self.assertEqual(result['counts']['same_child_binding_groups'], 1)
        self.assertEqual(result['counts']['derived_alias_routes'], 1)
        with self.assertRaisesRegex(ValueError, 'Alias has no representative'):
            self.reconcile([row], derived=[{**derived, 'observed_member_identity': 'hou.missing'}])
        with self.assertRaisesRegex(ValueError, 'Alias has no saved group'):
            self.reconcile([row], derived=[{**derived, 'canonical_binding': 'hou.missing'}])
        excluded = {**derived, 'identity': 'pdg.Other.method', 'canonical_binding': 'pdg.missing'}
        self.assertEqual(self.reconcile([row], derived=[excluded])['counts']['derived_alias_routes'], 0)

    def test_input_order_does_not_change_partition(self):
        rows = [self.row('hou.B.method', 'hou.A.method'), self.row('hou.A.method')]
        self.assertEqual(self.reconcile(rows), self.reconcile(list(reversed(rows))))

    def test_pdg_root_preserves_canonical_origin_and_alias_membership(self):
        rows = [self.row('pdg.A.method', canonical='hou.A.method'), self.row('hou.A.method')]
        alias = {'identity': 'pdg.Alias.method', 'canonical_binding': 'hou.A.method',
                 'observed_member_identity': 'pdg.A.method'}
        result = self.reconcile(rows, public_root='pdg', derived=[alias])
        self.assertEqual(result['counts']['saved_exposure_routes'], 1)
        self.assertEqual(result['counts']['derived_alias_routes'], 1)
        self.assertEqual(result['groups'][0]['canonical_binding'], 'hou.A.method')
        self.assertEqual(self.reconcile(rows)['counts']['saved_exposure_routes'], 1)
        with self.assertRaisesRegex(ValueError, 'Unsupported public root'):
            self.reconcile(rows, public_root='_pdg')
        with self.assertRaisesRegex(ValueError, 'Alias has no representative'):
            self.reconcile(rows, public_root='pdg', derived=[{**alias, 'observed_member_identity': 'hou.A.method'}])

    def test_overlap_requires_same_capture_and_retains_route_memberships(self):
        left = self.reconcile([self.row('hou.A.method')])
        right = self.reconcile([self.row('pdg.A.method', canonical='hou.A.method'),
                                self.row('pdg.B.method')], public_root='pdg')
        overlap = binding_overlap(left, right)
        self.assertEqual((overlap['shared_groups'], overlap['union_groups']), (1, 2))
        self.assertEqual(overlap['shared_memberships'][0]['left_observed_routes'], ['hou.A.method'])
        self.assertEqual(overlap['shared_memberships'][0]['right_observed_routes'], ['pdg.A.method'])
        self.assertFalse(overlap['is_full_public_unique_owner_denominator'])
        with self.assertRaisesRegex(ValueError, 'different captures'):
            binding_overlap(left, {**right, 'capture_key': {**right['capture_key'], 'native_result_sha256': 'b'*64}})
        with self.assertRaisesRegex(ValueError, 'Invalid capture/version key'):
            binding_overlap(left, {**right, 'capture_key': {**right['capture_key'], 'version': 'wrong'}})
        with self.assertRaisesRegex(ValueError, 'Duplicate saved group'):
            binding_overlap(left, {**right, 'groups': right['groups'] * 2})


if __name__ == '__main__':
    unittest.main()
