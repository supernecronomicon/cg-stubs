"""Protect the census boundary: declarations and correspondences are not owners."""
import json
from pathlib import Path
import tempfile
import unittest

from public_callable_declarations import EVIDENCE, census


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


if __name__ == '__main__':
    unittest.main()
