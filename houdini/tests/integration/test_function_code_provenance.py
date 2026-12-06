"""Code/source correspondence must not become ownership or invocation proof."""
import unittest
from static_loaded_surface import function_metadata
from pdg_source_census import CensusLimit, function_source_index, match_function_code


class FunctionCodeProvenanceTest(unittest.TestCase):
    @staticmethod
    def fixture(text, filename='/fixture/functions.py'):
        namespace = {}
        exec(compile(text, filename, 'exec'), namespace)
        index = function_source_index([('functions.py', filename, text)])
        return namespace, index

    @staticmethod
    def row(value, identity='hou.target'):
        return {'identity': identity, 'kind': 'function', 'canonical_binding': identity,
                **function_metadata(value)}

    def test_fixed_metadata_does_not_invoke_function_or_read_dynamic_attributes(self):
        ns, index = self.fixture('def actual(): raise AssertionError("called")\n')
        value = ns['actual']
        value.__name__ = 'misleading'
        value.__qualname__ = 'misleading'
        r = match_function_code([self.row(value)], index)['functions'][0]
        self.assertEqual(r['function_code']['co_qualname'], 'actual')
        self.assertEqual(r['source_code_status'], 'direct_source_code_correspondence')
        self.assertFalse(r['name_metadata_agrees_with_code'])
        self.assertIsNone(r['established_sdk_owner'])
        self.assertFalse(r['runtime_behavior_proven'])

    def test_replaced_code_records_actual_code_location_without_promoting_owner(self):
        ns, index = self.fixture('def target(): raise AssertionError("target")\n'
                                 'def replacement(): raise AssertionError("replacement")\n')
        ns['target'].__code__ = ns['replacement'].__code__
        row = match_function_code([self.row(ns['target'])], index)['functions'][0]
        self.assertEqual(row['source_candidates'][0]['qualified_name'], 'replacement')
        self.assertEqual(row['identity'], 'hou.target')
        self.assertFalse(row['name_metadata_agrees_with_code'])
        self.assertIsNone(row['established_sdk_owner'])

    def test_shared_local_code_does_not_merge_distinct_function_instances(self):
        ns, index = self.fixture('def factory(value):\n'
                                 '    def inner(): raise AssertionError(value)\n'
                                 '    return inner\n')
        first, second = ns['factory'](1), ns['factory'](2)
        self.assertIsNot(first, second)
        rows = [self.row(first, 'hou.first'), self.row(second, 'hou.second')]
        result = match_function_code(rows, index)
        self.assertEqual(result['status_counts'], {'local_code_correspondence': 2})
        self.assertEqual([x['canonical_binding'] for x in result['functions']], ['hou.first', 'hou.second'])
        self.assertTrue(all(not x['source_definition_is_function_instance'] for x in result['functions']))
        self.assertEqual(result['functions'][0]['source_candidates'], result['functions'][1]['source_candidates'])

    def test_decorator_line_is_distinct_from_definition_line(self):
        ns, index = self.fixture('def transparent(fn): return fn\n'
                                 '@transparent\n'
                                 'def decorated(): raise AssertionError("called")\n')
        row = match_function_code([self.row(ns['decorated'])], index)['functions'][0]
        definition = row['source_candidates'][0]
        self.assertEqual(definition['code_first_line'], 2)
        self.assertEqual(definition['definition_line'], 3)
        self.assertEqual(row['source_code_status'], 'direct_source_code_correspondence')

    def test_full_filenames_and_ambiguous_definitions_remain_explicit(self):
        ns, index = self.fixture('def sample(): pass\n', '/actual/same.py')
        other = function_source_index([('same.py', '/different/same.py', 'def sample(): pass\n')])
        self.assertEqual(match_function_code([self.row(ns['sample'])], other)['status_counts'],
                         {'unmatched_filename': 1})
        duplicate = {'sources': index['sources'], 'definitions': index['definitions'] * 2}
        self.assertEqual(match_function_code([self.row(ns['sample'])], duplicate)['status_counts'],
                         {'ambiguous_source_definition': 1})
        altered = self.row(ns['sample'])
        altered['function_code']['co_firstlineno'] = 99
        self.assertEqual(match_function_code([altered], index)['status_counts'],
                         {'unmatched_source_location': 1})

    def test_builtins_and_missing_code_are_unsupported(self):
        metadata = function_metadata(len)
        self.assertEqual(metadata['function_code'], {'status': 'builtin_unsupported'})
        index = function_source_index([])
        rows = [self.row(len, 'hou.builtin'), {'kind': 'function', 'identity': 'hou.old'}]
        self.assertEqual(match_function_code(rows, index)['status_counts'],
                         {'builtin_unsupported': 1, 'missing_code_metadata': 1})

    def test_source_and_observation_caps_are_enforced(self):
        sources = [('sample.py', '/fixture/sample.py', 'def sample(): pass\n')]
        for limits in ({'max_files': 0}, {'max_file_bytes': 1}, {'max_total_bytes': 1},
                       {'max_nodes': 1}, {'max_definitions': 0}):
            with self.subTest(limits=limits), self.assertRaises(CensusLimit):
                function_source_index(sources, **limits)
        with self.assertRaises(CensusLimit):
            function_source_index([('sample.py', 'relative.py', sources[0][2])])
        row = self.row(len)
        with self.assertRaises(CensusLimit):
            match_function_code([row], function_source_index([]), max_functions=0)
        with self.assertRaises(CensusLimit):
            match_function_code([row, row], function_source_index([]))


if __name__ == '__main__':
    unittest.main()
