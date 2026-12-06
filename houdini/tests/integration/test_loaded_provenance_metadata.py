"""Fresh provenance is a separate observation, never added typing or call proof."""
from collections import Counter
import hashlib
import json
import subprocess
from pathlib import Path
import unittest


class LoadedProvenanceMetadataTest(unittest.TestCase):
    def test_complete_fresh_cohort_retains_frozen_scope_and_zero_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/loaded-provenance-metadata-evidence.json').read_text())
        basis = json.loads((root / evidence['frozen_comparison_basis_ref']['file']).read_text())
        rows, properties = evidence['callables'], evidence['properties']
        self.assertEqual(len(rows), 34447)
        self.assertEqual(len(properties), 3961)
        old = {r['identity']: r for r in basis['callables'] + basis['properties']}
        fresh = {r['identity']: r for r in rows + properties}
        self.assertEqual(len(fresh), len(rows) + len(properties))
        self.assertEqual(old.keys(), fresh.keys())
        summary = evidence['summary']
        for field, key in [('callable_provenance', 'provenance'),
                           ('callable_reconciliation', 'reconciliation_status'),
                           ('callable_annotation', 'annotation_status')]:
            self.assertEqual(summary[field], dict(Counter(r[key] for r in rows)))
        self.assertNotIn('unresolved', summary['callable_provenance'])
        self.assertEqual(summary['callable_reconciliation']['metadata_index_correspondence'], 384)
        self.assertEqual(summary['functions_without_recorded_original_name'], 14)
        functions = [r for r in rows if r['kind'] == 'function']
        self.assertEqual(len(functions), 454)
        self.assertTrue(all('function_name' in r and 'function_qualname' in r for r in functions))
        self.assertTrue(all(r['established_sdk_owner'] is None for r in functions))
        owners = {r['established_sdk_owner'] for r in rows if r['established_sdk_owner']}
        self.assertEqual(len(owners), 8848)
        self.assertEqual(owners, set(evidence['resolved_sdk_declaration_owners']))
        self.assertEqual(owners - set(basis['resolved_sdk_declaration_owners']),
                         set(evidence['newly_resolved_existing_declarations']))
        self.assertEqual(len(evidence['newly_resolved_existing_declarations']), 3)
        comparison = evidence['fresh_vs_frozen']
        self.assertEqual(comparison['added_exposures'], [])
        self.assertEqual(comparison['removed_exposures'], [])
        self.assertFalse(comparison['cross_run_binding_identity_claim'])
        self.assertEqual(comparison['missing_provider_before'], 16260)
        self.assertEqual(comparison['missing_provider_after'], 0)
        observed_changes = []
        for name in sorted(fresh):
            fields = {key: {'before': old[name].get(key), 'after': fresh[name].get(key)}
                      for key in ('kind', 'owner', 'declared_here', 'provider')
                      if old[name].get(key) != fresh[name].get(key)}
            if fields:
                observed_changes.append({'identity': name, 'fields': fields})
        self.assertEqual(comparison['changed_stored_metadata'], observed_changes)
        self.assertEqual(evidence['native_scope']['new_modules_from_traversal'], [])
        self.assertTrue(evidence['native_scope']['metadata_fields_verified'])
        self.assertTrue(evidence['source_unchanged'])
        for field in ('collector_ref', 'exercise_ref', 'resolver_ref', 'frozen_comparison_basis_ref',
                      'prior_conflict_disposition_ref', 'unchanged_installed_evidence_ref'):
            ref = evidence[field]
            content = ((root / ref['file']).read_bytes() if 'file' in ref else
                       subprocess.check_output(['git', 'show', ref['source_revision'] + ':houdini/' + ref['path']], cwd=root))
            self.assertEqual(hashlib.sha256(content).hexdigest(), ref['sha256'])
        for key in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                    'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[key], 0)
        self.assertFalse(evidence['full_public_denominator_known'])


if __name__ == '__main__':
    unittest.main()
