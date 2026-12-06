"""Check that generated state getters retain source contracts without inventing types."""
import ast
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import stubgen_houdini_libs as generator


class StateGettersTest(unittest.TestCase):
    def test_missing_getter_keeps_import_and_is_idempotent(self):
        source = 'from typing import NoReturn\nclass Socket:\n    def __getstate__(self) -> NoReturn:\n        raise TypeError("blocked")\n'
        stub = 'class Socket:\n    def fileno(self) -> int: ...\n'
        result = generator.restore_state_getters(stub, source)
        tree = ast.parse(result)
        self.assertTrue(any(isinstance(n, ast.ImportFrom) and n.module == 'typing' and any(a.name == 'NoReturn' for a in n.names) for n in tree.body))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
        self.assertEqual([n.name for n in cls.body], ['fileno', '__getstate__'])
        self.assertEqual(ast.unparse(cls.body[-1].returns), 'NoReturn')
        self.assertEqual(generator.restore_state_getters(result, source), result)

    def test_inline_empty_class_keeps_comment_when_expanded(self):
        source = 'class Value:\n    def __getstate__(self) -> int: ...\n'
        result = generator.restore_state_getters('class Value: ...  # preserve this\n', source)
        self.assertIn('# preserve this', result)
        self.assertEqual([n.name for n in ast.parse(result).body[0].body if isinstance(n, ast.FunctionDef)], ['__getstate__'])

    def test_loose_or_runtime_annotations_are_not_promoted(self):
        stub = 'class Value: ...\n'
        for annotation in ['', ' -> Any', ' -> dict[str, Any]', ' -> tuple[typing.Any, ...]', ' -> Incomplete', ' -> "C++::Value"', ' -> factory()']:
            with self.subTest(annotation=annotation):
                source = f'class Value:\n    def __getstate__(self){annotation}: ...\n'
                self.assertEqual(generator.restore_state_getters(stub, source), stub)

    def test_existing_methods_and_variables_win(self):
        source = 'class Value:\n    def __getstate__(self) -> int: ...\n'
        for member in ['def __getstate__(self) -> str: ...', '__getstate__: object', '__getstate__ = existing']:
            stub = 'class Value:\n    ' + member + '\n'
            self.assertEqual(generator.restore_state_getters(stub, source), stub)

    def test_final_source_binding_wins(self):
        stub = 'class Value: ...\n'
        for replacement in ['def __getstate__(self): ...', '__getstate__ = replacement', '__getstate__: object = replacement']:
            source = 'class Value:\n    def __getstate__(self) -> int: ...\n    ' + replacement + '\n'
            self.assertEqual(generator.restore_state_getters(stub, source), stub)
        source = 'class Value:\n    def __getstate__(self) -> int: ...\nclass Value:\n    pass\n'
        self.assertEqual(generator.restore_state_getters(stub, source), stub)

    def test_nested_positional_getter_keeps_scope(self):
        source = 'class Outer:\n    class Inner:\n        def __getstate__(self, /) -> bytes: ...\n'
        result = generator.restore_state_getters('class Outer:\n    class Inner: ...\n', source)
        method = ast.parse(result).body[0].body[0].body[-1]
        self.assertEqual(method.name, '__getstate__')
        self.assertEqual(method.args.posonlyargs[0].arg, 'self')
        self.assertEqual(ast.unparse(method.returns), 'bytes')

    def test_other_dunders_and_nonstandard_getters_stay_unchanged(self):
        stub = 'class Value: ...\n'
        for method in ['def __repr__(self) -> str: ...', 'def __setstate__(self, state: object) -> None: ...', 'def __getstate__(self, extra: int) -> int: ...', '@staticmethod\n    def __getstate__() -> int: ...']:
            source = 'class Value:\n    ' + method + '\n'
            self.assertEqual(generator.restore_state_getters(stub, source), stub)
        self.assertEqual(generator.restore_state_getters('class Other: ...\n', 'class Value:\n    def __getstate__(self) -> int: ...\n'), 'class Other: ...\n')
