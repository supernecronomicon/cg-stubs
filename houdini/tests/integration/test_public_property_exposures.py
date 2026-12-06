"""Keep descriptor provenance, declaration roles and precision signals separate."""
import json
from pathlib import Path
import tempfile
import unittest

from public_property_exposures import census


class PropertyExposureCensusTest(unittest.TestCase):
    def test_inherited_field_foreign_match_and_nested_any(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / 'tests/integration'
            tests.mkdir(parents=True)
            (root / 'annotate').mkdir()
            (root / 'annotate/compare_public_versions.py').write_text('fingerprint fixture\n')
            stubs = root / 'stubs/hou-stubs'
            stubs.mkdir(parents=True)
            (stubs / '__init__.pyi').write_text('''from typing import Any
class A:
    field: int
    @property
    def value(self) -> list[Any]: ...
Alias = A
''')
            def row(identity, owner, provenance, declared=True):
                return {'identity': identity, 'defining_owner_identity': owner,
                        'provenance': provenance, 'declared_here': declared,
                        'descriptor_kind': 'property'}
            rows = [row('hou.B.field', 'hou.A.field', 'sdk_inherited', False),
                    row('hou.Alias.value', 'hou.A.value', 'sdk_defined'),
                    row('hou.A.field', 'foreign.A.field', 'foreign_defined_or_imported'),
                    row('hou.A.__weakref__', 'hou.A.__weakref__', 'sdk_defined')]
            basis = tests / 'loaded-provenance-metadata-evidence.json'
            basis.write_text(json.dumps({'properties': rows}))
            (tests / 'pdg-unsupported-value-headings-evidence.json').write_text('{"dispositions": []}')
            result = census(root)
            by_name = {r['identity']: r for r in result['rows']}
            self.assertEqual(by_name['hou.B.field']['status'], 'annotated_field')
            self.assertFalse(by_name['hou.B.field']['declared_here'])
            self.assertEqual(by_name['hou.Alias.value']['owner_target'], 'hou.A.value')
            self.assertEqual(by_name['hou.A.field']['status'], 'annotated_field')
            self.assertEqual(by_name['hou.A.field']['original_provenance'], 'foreign_defined_or_imported')
            self.assertEqual(result['metadata_member_residual_counts'], {'__weakref__': 1})
            self.assertEqual([r['identity'] for r in result['precision_candidates']], ['hou.Alias.value'])
            self.assertEqual(result['property_annotation_improvements'], 0)
            self.assertFalse(result['full_public_denominator_known'])
            basis.write_text(json.dumps({'properties': rows + rows[:1]}))
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                census(root)


if __name__ == '__main__':
    unittest.main()
