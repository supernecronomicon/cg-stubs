"""Nonexecuting discovery must preserve provenance and generator source selection."""
from pathlib import Path
import tempfile
import unittest

from pdg_source_census import CensusLimit, census, module_name, source_bindings


class PdgSourceCensusTest(unittest.TestCase):
    def test_functions_deduplicate_with_conditional_overload_locations(self):
        rows = source_bindings('''
if condition:
    @overload
    def read(x): ...
else:
    @overload
    def read(x, y): ...
def read(*args):
    def local(): ...
class Public:
    @property
    def value(self): ...
    @value.setter
    def value(self, value): ...
    async def fetch(self): ...
class _Private:
    def hidden(self): ...
''', 'pdg.example')
        read = next(row for row in rows if row['identity'] == 'pdg.example.read')
        self.assertEqual(len(read['locations']), 3)
        self.assertTrue(read['locations'][0]['conditional_containers'])
        self.assertTrue(read['locations'][1]['overload'])
        self.assertFalse(read['locations'][2]['conditional_containers'])
        self.assertFalse(any(row['identity'].endswith('.local') for row in rows))
        value = next(row for row in rows if row['identity'] == 'pdg.example.Public.value')
        self.assertEqual(value['kind'], 'property')
        self.assertEqual(len(value['locations']), 2)
        self.assertFalse(next(row for row in rows if row['identity'].endswith('.hidden'))['public'])
        with self.assertRaises(CensusLimit):
            source_bindings('def f(): ...', 'pdg.sample', max_nodes=1)

    def test_packages_imports_and_assignments_stay_potential_bindings(self):
        self.assertEqual(module_name('pdg/__init__.py'), 'pdg')
        self.assertEqual(module_name('pdg/types/f.py'), 'pdg.types.f')
        rows = source_bindings('''
import pdg.foo
import pdg.foo as explicit
from ..base import Item as PublicItem
from .values import *
Alias = PublicItem
Dynamic = factory()
''', 'pdg.types.feature')
        by_name = {row['identity']: row for row in rows}
        self.assertEqual(by_name['pdg.types.feature.pdg']['locations'][0]['origin'], 'pdg')
        self.assertEqual(by_name['pdg.types.feature.pdg']['locations'][0]['imported_module'], 'pdg.foo')
        self.assertEqual(by_name['pdg.types.feature.explicit']['locations'][0]['origin'], 'pdg.foo')
        self.assertEqual(by_name['pdg.types.feature.PublicItem']['locations'][0]['origin'], 'pdg.base.Item')
        self.assertEqual(by_name['pdg.types.feature.*']['kind'], 'star_import')
        self.assertEqual(by_name['pdg.types.feature.Alias']['kind'], 'assignment_alias')
        self.assertEqual(by_name['pdg.types.feature.Dynamic']['kind'], 'dynamic_or_value_assignment')

    def test_existing_extra_root_precedence_and_shipped_annotation_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            libs = root / 'hfs/houdini/python3.13libs'
            extra = root / 'hfs/houdini/pdg/types'
            (libs / 'pdg/types').mkdir(parents=True)
            extra.mkdir(parents=True)
            (libs / 'pdg/__init__.py').write_text('')
            (libs / 'pdg/types/shared.py').write_text('def base_only(x): ...\n')
            (extra / 'shared.py').write_text('raise AssertionError("must not execute")\ndef shadowed(x): ...\n')
            (extra / 'new.py').write_text('raise AssertionError("must not execute")\nfrom pdg.types.shared import base_only as exposed\nfrom pdg.types.shared import base_only as omitted\ndef loose(x): ...\n')
            stubs = root / 'stubs/pdg-stubs/types'
            stubs.mkdir(parents=True)
            (stubs / 'shared.pyi').write_text('def base_only(x: int) -> str: ...\n')
            (stubs / 'new.pyi').write_text('from .shared import base_only as exposed\ndef loose(x): ...\n')
            result = census(libs, root / 'stubs', {'pdg'})
            self.assertTrue(result['complete'])
            self.assertEqual(result['source_file_count'], 3)
            functions = {row['identity']: row for row in result['bindings'] if row['kind'] == 'function'}
            self.assertNotIn('pdg.types.shared.shadowed', functions)
            self.assertEqual(functions['pdg.types.shared.base_only']['status'], 'annotated_by_existing_check')
            self.assertEqual(functions['pdg.types.new.loose']['status'], 'needs_annotation')
            routes = {row['identity']: row for row in result['imported_function_routes']}
            self.assertTrue(routes['pdg.types.new.exposed']['target_found'])
            self.assertFalse(routes['pdg.types.new.omitted']['target_found'])
            self.assertEqual(routes['pdg.types.new.omitted']['origin_owner'], 'pdg.types.shared.base_only')
            self.assertIn('pdg.types', result['implicit_package_candidates'])
            self.assertEqual(result['source_modules_not_in_loaded_inventory'], ['pdg.types.new', 'pdg.types.shared'])
            stopped = census(libs, root / 'stubs', set(), max_file_bytes=1)
            self.assertFalse(stopped['complete'])
            self.assertIn('limit', stopped)
            self.assertTrue(stopped['source_modules'])
            self.assertEqual(stopped['newly_typed'], 0)
