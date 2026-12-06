"""Discriminating fixtures for the deliberately narrow documentation scanner."""
from pathlib import Path
import tempfile
import unittest
import warnings
from zipfile import ZipFile

from public_documentation_census import DocumentationLimit, documentation_records, page_records


class DocumentationTests(unittest.TestCase):
    def test_section_and_role_separation(self):
        page = page_records('= hou.Example =\n#type: homclass\n@methods\n::`read(self)` -> int\n@properties\n::`value`\n@values\n:: Enum\n', 'hou/Example.txt')
        self.assertEqual([(x['name'], x['kind']) for x in page['member_records']], [('read', 'method'), ('value', 'property')])
        self.assertEqual(len(page['unsupported_headings']), 1)

    def test_examples_and_unrelated_sections(self):
        page = page_records('= hou.example =\n#type: hommodule\n@functions\n{{{\n::`fake()`\n}}}\n::`real()`\n@related\n::`other()`', 'hou/example.txt')
        self.assertEqual([x['name'] for x in page['member_records']], ['real'])
        self.assertEqual(page['example_headings_excluded'], 1)
        self.assertEqual(len(page['unsupported_headings']), 1)

    def test_nested_examples_do_not_reenable_headings(self):
        page = page_records('= hou.F =\n#type: homclass\n@methods\n{{{\n{{{\n}}}\n::`fake()`\n}}}\n::`real()`', 'hou/F.txt')
        self.assertEqual([x['name'] for x in page['member_records']], ['real'])

    def test_code_closing_delimiter_on_content_line(self):
        page = page_records('= hou.F =\n#type: homclass\n@methods\n{{{\nprint(1)}}}\n::`real()`', 'hou/F.txt')
        self.assertEqual(page['status'], 'recognized_page')
        self.assertEqual([x['name'] for x in page['member_records']], ['real'])

    def test_malformed_heading_delimiters_remain_unsupported(self):
        page = page_records('= hou.F =\n#type: homclass\n@methods\n::`fake(\n@properties\n::`opening\n::closing`', 'hou/F.txt')
        self.assertFalse(page['member_records'])
        self.assertEqual(len(page['unsupported_headings']), 3)

    def test_narrow_title_format_normalization(self):
        for text in ('\ufeff= hou.F =\n#type: homfunction', '= hou.F=\n#type: homfunction', '= hou.F() =\n#type: homfunction'):
            page = page_records(text, 'hou/F.txt')
            self.assertEqual(page['status'], 'recognized_page')
            self.assertEqual(page['identity'], 'hou.F')

    def test_title_normalization_rejects_ambiguous_forms(self):
        for text in ('\ufeff\ufeff= hou.F =\n#type: homfunction', '= hou.\ufeffF =\n#type: homfunction', '= hou.F(arg) =\n#type: homfunction', '= hou.F() =\n#type: homclass', '= hou.F =\n= hou.F =\n#type: homfunction', '= hou.Other=\n#type: homfunction'):
            self.assertEqual(page_records(text, 'hou/F.txt')['status'], 'unsupported_metadata')

    def test_metadata_must_match_and_be_unique(self):
        for text in ('= hou.Wrong =\n#type: homclass', '= hou.Example =\n#type: homclass\n#type: hommodule', '= hou.Example =\n#type: unknown'):
            self.assertEqual(page_records(text, 'hou/Example.txt')['status'], 'unsupported_metadata')
        self.assertEqual(page_records('= hou.qt =\n#type: pypackage', 'hou/qt/index.txt')['identity'], 'hou.qt')

    def test_enum_and_unknown_signature_forms(self):
        page = page_records('= hou.flags =\n#type: hommodule\n@values\n:: One\n::`Two`\n@functions\n:: not_a_signature\n::`f()`', 'hou/flags.txt')
        self.assertEqual([x['kind'] for x in page['member_records']], ['enum_value', 'enum_value', 'function'])
        self.assertEqual(len(page['unsupported_headings']), 1)

    def test_unterminated_example_is_explicit(self):
        page = page_records('= hou.F =\n#type: homclass\n@methods\n{{{\n::`fake()`', 'hou/F.txt')
        self.assertEqual(page['status'], 'unterminated_example')
        self.assertFalse(page['member_records'])

    def test_pdg_root_types_and_internal_tags(self):
        page = page_records('= pdg.F =\n#type: pyclass\n#tags: internal tagattributes\n@methods\n::`read(self)`\n::`value`', 'pdg/F.txt', package='pdg')
        self.assertEqual(page['status'], 'recognized_page')
        self.assertEqual([(x['name'], x['kind']) for x in page['member_records']], [('read', 'method')])
        self.assertEqual(len(page['unsupported_headings']), 1)
        self.assertTrue(page['explicit_internal_tag'])
        self.assertEqual(page['tag_records'], [{'line': 3, 'tags': ['internal', 'tagattributes']}])
        for kind in ('pymodule', 'pypackage'):
            result = page_records('= pdg =\n#type: ' + kind + '\n@functions\n::`f()`', 'pdg/index.txt', package='pdg')
            self.assertEqual(result['member_records'][0]['kind'], 'function')
        self.assertEqual(page_records('= pdg.F =\n#type: homclass', 'pdg/F.txt', package='pdg')['status'], 'unsupported_metadata')
        self.assertEqual(page_records('= pdg.F =\n#type: pyclass', 'pdg/F.txt')['status'], 'unsupported_metadata')
        self.assertEqual(page_records('= pdg.F() =\n#type: pyclass', 'pdg/F.txt', package='pdg')['status'], 'unsupported_metadata')

    def test_explicit_root_selection_excludes_siblings(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self.make_zip(Path(temp), [('pdg/F.txt', '= pdg.F =\n#type: pyclass'), ('pdgd/F.txt', ''), ('pdgutils/F.txt', ''), ('hou/F.txt', '= hou.F =\n#type: homclass')])
            self.assertEqual([x['member'] for x in documentation_records(path, package='pdg')['selected_pages']], ['pdg/F.txt'])
            self.assertEqual([x['member'] for x in documentation_records(path)['selected_pages']], ['hou/F.txt'])
            with self.assertRaises(DocumentationLimit):
                documentation_records(path, package='other')

    def make_zip(self, root, entries):
        path = root / 'docs.zip'
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with ZipFile(path, 'w') as archive:
                for name, text in entries:
                    archive.writestr(name, text)
        return path

    def test_duplicate_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for entries in ([('hou/F.txt', ''), ('hou/F.txt', '')], [('../hou/F.txt', '')], [('/hou/F.txt', '')], [('hou\\F.txt', '')]):
                with self.assertRaises(DocumentationLimit):
                    documentation_records(self.make_zip(root, entries))

    def test_every_resource_cap_and_encoding(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = self.make_zip(root, [('hou/F.txt', '= hou.F =\n#type: homfunction')])
            for key in ('max_archive_bytes', 'max_members', 'max_member_bytes', 'max_total_bytes'):
                with self.assertRaises(DocumentationLimit):
                    documentation_records(path, **{key: 0})
            with self.assertRaises(DocumentationLimit):
                documentation_records(self.make_zip(root, [('hou/F.txt', b'\xff')]))

    def test_finite_archive_dispositions_without_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = self.make_zip(root, [('hou/F.txt', '= hou.F =\n#type: homfunction'), ('notes.txt', 'ignored')])
            result = documentation_records(path)
            self.assertEqual(result['archive_member_count'], 2)
            self.assertEqual(len(result['selected_pages']), 1)
            self.assertFalse(result['extracted'])
            self.assertFalse(result['runtime_owner_claim'])
            self.assertEqual([x.name for x in root.iterdir()], ['docs.zip'])


if __name__ == '__main__':
    unittest.main()
