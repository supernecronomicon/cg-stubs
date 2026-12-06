"""Owner accounting must not confuse shared descriptors with declarations."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'annotate'))
from compare_public_versions import reconcile_loaded_owners


class LoadedOwnerReconciliationTest(unittest.TestCase):
    def compare(self, rows, names=(), aliases=None, stars=None):
        return reconcile_loaded_owners(
            rows, {name: {'annotation_status': 'annotated_by_existing_check'} for name in names},
            aliases or {}, stars or {},
            lambda provider, root: provider in (root, '_' + root))

    def method(self, identity, owner, declared=True, **extra):
        return {'identity': identity, 'kind': 'callable', 'owner': owner,
                'declared_here': declared, 'canonical_binding': 'shared.object', **extra}

    def test_shared_binding_never_collapses_owner_or_member_names(self):
        rows = [self.method('hou.A.first', 'hou.A'),
                self.method('hou.A.second', 'hou.A'), self.method('hou.B.first', 'hou.B')]
        names = [row['identity'] for row in rows]
        result = self.compare(rows, names)
        self.assertEqual(result['resolved_sdk_declaration_owners'], names)
        self.assertEqual(len(result['callables']), 3)
        self.assertEqual({row['canonical_binding'] for row in result['callables']}, {'shared.object'})

    def test_inheritance_functions_and_properties_keep_separate_provenance(self):
        rows = [self.method('hou.Child.work', 'hou.Base', False),
                self.method('hou.Child.external', 'foreign.Base', False),
                self.method('hou.Child.unknown', '.Unknown', False),
                self.method('hou.Child.value', 'hou.Base', False, kind='property'),
                {'identity': 'hou.renamed', 'kind': 'function', 'provider': 'hou',
                 'canonical_binding': 'hou.original'},
                {'identity': 'hou.imported', 'kind': 'function', 'provider': 'foreign',
                 'canonical_binding': 'hou.imported'}]
        result = self.compare(rows, ['hou.Base.work', 'hou.renamed'])
        by_name = {row['identity']: row for row in result['callables']}
        self.assertEqual(by_name['hou.Child.work']['established_sdk_owner'], 'hou.Base.work')
        self.assertEqual(by_name['hou.Child.work']['provenance'], 'sdk_inherited')
        self.assertEqual(by_name['hou.Child.external']['provenance'], 'foreign_inherited')
        self.assertEqual(by_name['hou.Child.unknown']['provenance'], 'unresolved')
        self.assertEqual(by_name['hou.renamed']['reconciliation_status'], 'route_only')
        self.assertIsNone(by_name['hou.renamed']['established_sdk_owner'])
        self.assertEqual(by_name['hou.imported']['provenance'], 'foreign_defined_or_imported')
        self.assertEqual(result['summary']['property_exposures'], 1)
        self.assertEqual(result['summary']['callable_exposures'], 5)
        self.assertEqual(result['resolved_sdk_declaration_owners'], ['hou.Base.work'])

    def test_conflicts_ambiguity_cycles_and_duplicate_exposures_are_not_hidden(self):
        rows = [self.method('hou.A.work', 'hou.Base', False),
                self.method('hou.A.ambiguous', 'hou.Base', False),
                self.method('hou.A.cycle', 'hou.Base', False)]
        result = self.compare(rows, ['hou.A.work', 'hou.Base.work', 'one.ambiguous', 'two.ambiguous'],
                              {'hou.Base.cycle': 'hou.A.cycle', 'hou.A.cycle': 'hou.Base.cycle'},
                              {'hou.A': ['one', 'two']})
        self.assertEqual(result['callables'][0]['reconciliation_status'], 'conflicting_targets')
        self.assertIsNone(result['callables'][0]['established_sdk_owner'])
        self.assertEqual([r['reconciliation_status'] for r in result['callables'][1:]],
                         ['unresolved', 'unresolved'])
        self.assertEqual(sum(result['summary']['callable_provenance'].values()), 3)
        self.assertEqual(sum(result['summary']['callable_reconciliation'].values()), 3)
        with self.assertRaisesRegex(ValueError, 'Duplicate public exposure'):
            self.compare([rows[0], rows[0]])

    def test_public_filter_preserves_backing_owners_but_not_private_exposures(self):
        rows = [self.method('pdg.A.work', '_pdg.A'), self.method('_pdg.A.work', '_pdg.A'),
                self.method('pdg.A._private', '_pdg.A')]
        result = self.compare(rows, ['_pdg.A.work'], {'pdg.A': '_pdg.A'})
        self.assertEqual(result['summary']['callable_exposures'], 1)
        self.assertEqual(result['resolved_sdk_declaration_owners'], ['_pdg.A.work'])
        self.assertFalse(result['full_public_denominator_known'])

    def test_explicit_provider_and_mutable_function_names_remain_candidates(self):
        rows = [self.method('hou.Child.work', 'wrong.Base', False, owner_provider='hou'),
                {'identity': 'hou.alias', 'kind': 'function', 'provider': 'hou',
                 'function_name': 'original', 'function_qualname': 'original'},
                {'identity': 'hou.conflict', 'kind': 'function', 'provider': 'hou',
                 'function_name': 'original', 'function_qualname': 'original'},
                {'identity': 'hou.local', 'kind': 'function', 'provider': 'hou',
                 'function_name': 'original', 'function_qualname': 'outer.<locals>.original'},
                {'identity': 'hou.disagree', 'kind': 'function', 'provider': 'hou',
                 'function_name': 'other', 'function_qualname': 'original'}]
        result = self.compare(rows, ['hou.original', 'hou.conflict'], {'hou.alias': 'hou.original'})
        by_name = {row['identity']: row for row in result['callables']}
        self.assertEqual(by_name['hou.Child.work']['defining_provider'], 'hou')
        self.assertEqual(by_name['hou.Child.work']['defining_provider_basis'], 'recorded_owner_provider')
        self.assertEqual(by_name['hou.alias']['reconciliation_status'], 'metadata_index_correspondence')
        self.assertIsNone(by_name['hou.alias']['established_sdk_owner'])
        self.assertEqual(by_name['hou.alias']['defining_owner_target'], 'hou.original')
        self.assertEqual(by_name['hou.conflict']['reconciliation_status'], 'conflicting_targets')
        self.assertEqual(by_name['hou.local']['reconciliation_status'], 'unresolved')
        self.assertFalse(by_name['hou.disagree']['function_metadata_usable'])
        self.assertEqual(result['resolved_sdk_declaration_owners'], [])
        self.assertEqual(result['summary']['functions_without_recorded_original_name'], 2)

    def test_saved_cohort_accounts_for_every_exposure_without_new_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/loaded-owner-reconciliation-evidence.json').read_text())
        rows, properties, summary = evidence['callables'], evidence['properties'], evidence['summary']
        self.assertEqual(len(rows), 34447)
        self.assertEqual(len(properties), 3961)
        self.assertEqual(len({r['identity'] for r in rows + properties}), 38408)
        for field, key in [('callable_provenance', 'provenance'),
                           ('callable_reconciliation', 'reconciliation_status'),
                           ('callable_annotation', 'annotation_status')]:
            self.assertEqual(summary[field], dict(Counter(r[key] for r in rows)))
            self.assertEqual(sum(summary[field].values()), len(rows))
        owners = sorted({r['established_sdk_owner'] for r in rows if r['established_sdk_owner']})
        self.assertEqual(evidence['resolved_sdk_declaration_owners'], owners)
        self.assertEqual(len(owners), 8845)
        self.assertEqual(summary['resolved_sdk_declaration_owners'], len(owners))
        self.assertEqual(summary['functions_without_recorded_original_name'],
                         sum(r['kind'] == 'function' for r in rows))
        self.assertEqual(summary['resolved_owner_with_unresolved_exposed_route'],
                         sum(bool(r['established_sdk_owner']) and not r['route_target'] for r in rows))
        for row in rows:
            if row['kind'] == 'function' or row['reconciliation_status'] == 'conflicting_targets':
                self.assertIsNone(row['established_sdk_owner'])
        self.assertTrue(all(r['kind'] == 'property' for r in properties))
        for key in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                    'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[key], 0)
        self.assertFalse(evidence['full_public_denominator_known'])
        for ref in ('resolver_ref', 'test_ref', 'discovery_basis_ref'):
            item = evidence[ref]
            source = ((root / item['file']).read_bytes() if 'file' in item else
                      subprocess.check_output(['git', 'show', item['source_revision'] + ':houdini/' + item['path']], cwd=root))
            self.assertEqual(hashlib.sha256(source).hexdigest(), item['sha256'])
        for relative, digest in evidence['stub_fingerprints'].items():
            self.assertEqual(hashlib.sha256((root / 'stubs' / relative).read_bytes()).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main()
