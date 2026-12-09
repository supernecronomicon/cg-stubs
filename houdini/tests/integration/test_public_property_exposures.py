"""Keep descriptor provenance, declaration roles and precision signals separate."""
import json
from pathlib import Path
import tempfile
import unittest

from public_property_exposures import census, cvar_source_aliases, value_declarations


class CvarSourceAliasesTest(unittest.TestCase):
    def test_literal_source_aliases_reuse_exact_field_annotations(self):
        fields = value_declarations([('hou', 'hou-stubs/__init__.pyi',
                                     'class Mode:\n    A: EnumValue\n    B: int\n')])
        source = 'raise RuntimeError("must not execute")\nMode.A = _hou.cvar.Mode_A\nMode.B = _hou.cvar.Mode_B\n'
        result = cvar_source_aliases(source, fields)
        self.assertEqual(result['counts'], {'literal_names': 2, 'alias_targets': 2,
                                           'unresolved_alias_targets': 0,
                                           'conflicting_alias_targets': 0})
        target = result['rows'][0]['alias_targets'][0]
        self.assertEqual(target['identity'], 'hou.Mode.A')
        self.assertEqual(target['declarations'][0], {'role': 'annotated_field',
                         'file': 'hou-stubs/__init__.pyi', 'line': 2, 'annotation': 'EnumValue'})
        self.assertEqual(result['rows'][1]['alias_targets'][0]['declarations'][0]['annotation'], 'int')
        self.assertFalse(result['compiled_proxy_contents_enumerated'])
        self.assertEqual(result['newly_typed_delta'], 0)

    def test_missing_and_nonliteral_aliases_are_explicit(self):
        result = cvar_source_aliases('Mode.Missing = _hou.cvar.Mode_Missing\nitems[0] = _hou.cvar.Other\n', {})
        self.assertEqual(result['counts']['unresolved_alias_targets'], 2)
        self.assertEqual(result['rows'][1]['alias_targets'][0]['source_target'], 'items[0]')
        self.assertIsNone(result['rows'][1]['alias_targets'][0]['identity'])

    def test_only_exact_proxy_assignments_and_unique_names(self):
        source = 'A.X = other.cvar.X\nA.Y = _hou.other.Y\nA.Z = call(_hou.cvar.Z)\n'
        self.assertEqual(cvar_source_aliases(source, {})['counts']['literal_names'], 0)
        with self.assertRaisesRegex(ValueError, 'Duplicate literal cvar source name'):
            cvar_source_aliases('A.X = _hou.cvar.X\nB.X = _hou.cvar.X\n', {})

    def test_conflicting_contracts_stay_unresolved_but_equivalent_duplicates_match(self):
        field = {'role': 'annotated_field', 'annotation': 'EnumValue', 'file': 'a.pyi', 'line': 1}
        source = 'Mode.A = _hou.cvar.Mode_A\n'
        equivalent = {**field, 'file': 'b.pyi', 'line': 7}
        result = cvar_source_aliases(source, {'hou.Mode.A': [field, equivalent]})
        self.assertEqual(result['counts']['unresolved_alias_targets'], 0)
        for other in ({**field, 'annotation': 'int'},
                      {'role': 'property_accessor', 'accessor_role': 'getter',
                       'return_annotation': 'EnumValue', 'argument_annotations': {}}):
            result = cvar_source_aliases(source, {'hou.Mode.A': [field, other]})
            target = result['rows'][0]['alias_targets'][0]
            self.assertEqual(target['status'], 'conflicting_declarations')
            self.assertEqual(target['declarations'], [field, other])
            self.assertEqual(result['counts']['conflicting_alias_targets'], 1)
            self.assertEqual(result['counts']['unresolved_alias_targets'], 1)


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
