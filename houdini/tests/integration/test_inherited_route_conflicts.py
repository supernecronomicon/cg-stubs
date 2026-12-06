"""Static dispositions retain the exact frozen conflict cohort and source intent."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest


class InheritedRouteConflictsTest(unittest.TestCase):
    def test_all_conflicts_keep_targets_and_explicit_existing_specializations(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/inherited-route-conflicts-evidence.json').read_text())
        basis_ref = evidence['comparison_basis_ref']
        basis_path = root / basis_ref['file']
        self.assertEqual(hashlib.sha256(basis_path.read_bytes()).hexdigest(), basis_ref['sha256'])
        basis = json.loads(basis_path.read_text())
        expected = {(r['identity'], r['route_target'], r['defining_owner_target'])
                    for r in basis['callables'] if r['reconciliation_status'] == 'conflicting_targets'}
        rows = evidence['rows']
        self.assertEqual(len(rows), 60)
        self.assertEqual({(r['identity'], r['route_target'], r['defining_owner_target']) for r in rows}, expected)
        self.assertEqual(dict(Counter(r['classification'] for r in rows)), evidence['classification_counts'])
        self.assertEqual(evidence['classification_counts'], {'deliberate_specialization': 60})
        parsed = {}
        for row in rows:
            self.assertTrue(row['rationale'])
            self.assertTrue(row['intent_evidence'])
            for side in ('exposed', 'defining'):
                value = row[side]
                for reference in ('declaration_ref', 'overlay_ref'):
                    ref = value[reference]
                    path = root / ref['file']
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), ref['sha256'])
                    if path not in parsed:
                        parsed[path] = {n.lineno: n for n in ast.walk(ast.parse(path.read_text()))
                                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
                for field, reference in (('contracts', 'declaration_ref'),
                                         ('overlay_declarations', 'overlay_ref')):
                    nodes = parsed[root / value[reference]['file']]
                    for contract in value[field]:
                        node = nodes[contract['line']]
                        self.assertEqual(contract['parameters'], ast.unparse(node.args))
                        self.assertEqual(contract['returns'], ast.unparse(node.returns))
                        self.assertEqual(contract['decorators'], [ast.unparse(d) for d in node.decorator_list])
                        self.assertEqual(contract['asynchronous'], isinstance(node, ast.AsyncFunctionDef))
            overlay = row['exposed']['overlay_declarations']
            self.assertEqual(len(overlay), 1)
            self.assertIn('type_check_only', overlay[0]['decorators'])
            self.assertEqual([(c['parameters'], c['returns']) for c in row['exposed']['contracts']],
                             [(c['parameters'], c['returns']) for c in overlay])
        for key in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                    'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[key], 0)
        self.assertFalse(evidence['full_public_denominator_known'])


if __name__ == '__main__':
    unittest.main()
