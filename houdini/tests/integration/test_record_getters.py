"""Verify generated record getter tuples without changing existing record contracts."""
import ast
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import stubgen_houdini_libs as generator


class RecordGettersTest(unittest.TestCase):
    def test_field_order_aliases_and_idempotence(self):
        stub = 'from typing import NamedTuple\n_Id = int | str\nclass Event(NamedTuple):\n    item: _Id\n    name: str\n'
        result = generator.declare_record_getnewargs(stub)
        tree = ast.parse(result)
        cls = tree.body[-1]
        self.assertEqual(ast.unparse(cls.body[-1].returns), 'tuple[_Id, str]')
        self.assertIn('# type: ignore[misc]', result)
        self.assertEqual(generator.declare_record_getnewargs(result), result)
        cls.body.pop()
        self.assertEqual(ast.dump(ast.parse(stub)), ast.dump(tree))

    def test_existing_getter_or_variable_wins(self):
        for member in ['def __getnewargs__(self) -> tuple[str]: ...', '__getnewargs__: object']:
            stub = 'class Event(NamedTuple):\n    field: int\n    ' + member + '\n'
            self.assertEqual(generator.declare_record_getnewargs(stub), stub)

    def test_unrelated_empty_and_loose_classes_stay_unchanged(self):
        for stub in ['class Other:\n    field: int\n', 'class Empty(NamedTuple): ...\n', 'class Loose(NamedTuple):\n    field: Any\n', 'class Loose(NamedTuple):\n    field: list[typing.Any]\n', 'class Loose(NamedTuple):\n    field: "C++::Value"\n']:
            self.assertEqual(generator.declare_record_getnewargs(stub), stub)

    def test_multiple_records_and_default_fields_keep_their_bodies(self):
        stub = 'class First(NamedTuple):\n    count: int = 0\nclass Second(typing.NamedTuple):\n    name: str\n    def label(self) -> str: ...\n'
        result = generator.declare_record_getnewargs(stub)
        tree = ast.parse(result)
        self.assertEqual([ast.unparse(n.body[-1].returns) for n in tree.body], ['tuple[int]', 'tuple[str]'])
        for cls in tree.body:
            cls.body.pop()
        self.assertEqual(ast.dump(tree), ast.dump(ast.parse(stub)))
