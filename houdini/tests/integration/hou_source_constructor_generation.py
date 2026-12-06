"""Replay the hou source constructor policy without importing SDK runtime modules."""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.abc
import json
from pathlib import Path
import sys
import types


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contracts(text: str) -> dict[str, list[dict]]:
    result = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.ClassDef):
            result[node.name] = [
                {"args": ast.dump(f.args, include_attributes=False),
                 "return": ast.dump(f.returns, include_attributes=False) if f.returns else None,
                 "decorators": [ast.dump(d, include_attributes=False) for d in f.decorator_list
                                if not (isinstance(d, ast.Name) and d.id == "replace")]}
                for f in node.body if isinstance(f, ast.FunctionDef) and f.name == "__init__"
            ]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    plan = json.loads(options.plan.read_text())
    for pin in plan["inputs"].values():
        assert digest(Path(pin["path"])) == pin["sha256"]
    assert not options.output.exists()
    options.output.mkdir()

    class DenySDK(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname.split(".")[0] in {"hou", "_hou", "_houshfs", "pdg", "_pdg", "PySide6", "shiboken6"}:
                raise AssertionError("SDK runtime import forbidden")

    class RuntimeTrap(types.ModuleType):
        def __getattr__(self, name):
            raise AssertionError("SDK runtime attribute lookup forbidden: " + name)

    sys.meta_path.insert(0, DenySDK())
    assert not {"hou", "_hou", "pdg", "_pdg"}.intersection(sys.modules)
    sys.modules["hou"] = RuntimeTrap("hou")
    sys.path.insert(0, plan["project_houdini"])
    import annotation_overlays
    import stubgen_houdini as generator

    for name, module in (("generator", generator), ("merger", annotation_overlays)):
        pin = plan["inputs"][name]
        assert str(Path(module.__file__).resolve()) == pin["path"]
        assert digest(Path(module.__file__)) == pin["sha256"]

    def read(name):
        return Path(plan["inputs"][name]["path"]).read_text()

    classified = json.loads(read("classification"))
    rejected = {r["class_name"] for r in classified["rows"] if r["source_immediate_unconditional_rejection"]}
    precise = {r["class_name"] for r in classified["rows"]} - rejected
    assert len(rejected) == 367 and len(precise) == 25
    before = read("cleaned_stub")
    cohort = {c.name for c, _ in generator.untyped_constructors(before)}
    assert cohort == rejected | precise
    output = options.output / "source-policy-hou.pyi"
    output.write_text(before)
    source = plan["inputs"]["SDK_source"]["path"]
    generator.type_unconstructible_classes(str(output), source_path=source)
    transformed = output.read_text()
    remaining = {c.name for c, _ in generator.untyped_constructors(transformed)}
    assert remaining == precise
    before_lines, after_lines = before.splitlines(), transformed.splitlines()
    assert len(before_lines) == len(after_lines)
    changed_lines = [i for i, (a, b) in enumerate(zip(before_lines, after_lines)) if a != b]
    expected_lines = {line for cls, line in generator.untyped_constructors(before) if cls.name in rejected}
    assert set(changed_lines) == expected_lines and len(changed_lines) == 367
    # Exercise the production default source lookup as well as the explicit replay seam.
    # Only __file__ exists; any attempted SDK class lookup trips RuntimeTrap.
    sys.modules["hou"].__file__ = source
    default_output = options.output / "default-source-policy-hou.pyi"
    default_output.write_text(before)
    generator.type_unconstructible_classes(str(default_output))
    assert default_output.read_bytes() == output.read_bytes()
    shipped = contracts(read("shipped_stub"))
    actual = contracts(transformed)
    assert all(actual[name] == shipped[name] for name in rejected)

    merged = annotation_overlays.merge(transformed, read("canonical_overlay"), stub=True)
    assert not merged.unmatched, merged.unmatched
    overlay_contracts = contracts(read("canonical_overlay"))
    merged_contracts = contracts(merged.code)
    assert all(merged_contracts[name] == overlay_contracts[name] for name in precise)
    full = options.output / "canonical-merged-hou.pyi"
    full.write_text(merged.code)
    generator.take_float_sequences(str(full))
    final_contracts = contracts(full.read_text())
    assert all(final_contracts[name] == shipped[name] for name in cohort)
    assert not generator.untyped_constructors(full.read_text())

    bodies = [
        ("exact", "raise AttributeError('No constructor defined')", True),
        ("docstring", "'documentation'\nraise AttributeError('No constructor defined')", True),
        ("conditional", "if flag:\n    raise AttributeError('No constructor defined')", False),
        ("nested", "def inner():\n    raise AttributeError('No constructor defined')", False),
        ("effect", "effect()\nraise AttributeError('No constructor defined')", False),
        ("cause", "raise AttributeError('No constructor defined') from reason", False),
        ("extra_args", "raise AttributeError('No constructor defined', 1)", False),
        ("keyword", "raise AttributeError(message='No constructor defined')", False),
        ("other_error", "raise ValueError('No constructor defined')", False),
        ("other_text", "raise AttributeError('Other failure')", False),
    ]
    controls = []
    fixture = options.output / "source-control.py"
    for name, body, expected in bodies:
        fixture.write_text('class Example:\n    def __init__(self, *args, **kwargs):\n' +
                           ''.join('        ' + line + '\n' for line in body.splitlines()))
        generator.source_classes_without_constructor.cache_clear()
        got = generator.has_no_constructor('Example', source_path=str(fixture))
        assert got == expected, name
        controls.append({"name": name, "expected": expected, "actual": got})
    for name, text in (
        ('duplicate_class', "class Example:\n    def __init__(self):\n        raise AttributeError('No constructor defined')\nclass Example: pass\n"),
        ('duplicate_init', "class Example:\n    def __init__(self):\n        raise AttributeError('No constructor defined')\n    def __init__(self): pass\n"),
        ('class_decorator', "@decorate\nclass Example:\n    def __init__(self):\n        raise AttributeError('No constructor defined')\n"),
        ('init_decorator', "class Example:\n    @decorate\n    def __init__(self):\n        raise AttributeError('No constructor defined')\n"),
    ):
        fixture.write_text(text)
        generator.source_classes_without_constructor.cache_clear()
        assert not generator.has_no_constructor('Example', source_path=str(fixture)), name
        controls.append({"name": name, "expected": False, "actual": False})
    rejection_class = "class Example:\n    def __init__(self):\n        raise AttributeError('No constructor defined')\n"
    for name, text in (
        ("init_assignment", rejection_class + "    __init__ = factory\n"),
        ("init_deletion", rejection_class + "    del __init__\n"),
        ("conditional_init_assignment", rejection_class + "    if flag:\n        __init__ = factory\n"),
        ("module_assignment", rejection_class + "Example = factory\n"),
        ("conditional_module_assignment", rejection_class + "if flag:\n    Example = factory\n"),
        ("module_deletion", rejection_class + "del Example\n"),
        ("external_init_assignment", rejection_class + "Example.__init__ = factory\n"),
        ("module_import_binding", rejection_class + "from module import Example\n"),
    ):
        fixture.write_text(text)
        generator.source_classes_without_constructor.cache_clear()
        assert not generator.has_no_constructor('Example', source_path=str(fixture)), name
        controls.append({"name": name, "expected": False, "actual": False})
    generator.source_classes_without_constructor.cache_clear()
    for pin in plan["inputs"].values():
        assert digest(Path(pin["path"])) == pin["sha256"]
    report = {
        "passed": True,
        "exercise_sha256": digest(Path(__file__)),
        "plan_sha256": digest(options.plan),
        "candidate_count": len(cohort),
        "rejection_contracts_preserved": len(rejected),
        "precise_contracts_preserved": len(precise),
        "changed_constructor_lines": len(changed_lines),
        "other_lines_unchanged": True,
        "default_source_lookup_matches_explicit": True,
        "remaining_generic_constructors_after_overlay": 0,
        "full_overlay_unmatched": merged.unmatched,
        "controls": controls,
        "SDK_runtime_imports": 0,
        "SDK_class_lookups": 0,
        "constructor_calls": 0,
        "native_runs": 0,
        "newly_typed": 0,
        "existing_signature_improvements": 0,
        "artifacts": {p.name: digest(p) for p in options.output.iterdir() if p.is_file()},
        "limits": [
            "Source generation policy is not runtime initializer correspondence or allocation/destruction safety proof.",
            "Existing source wildcard imports and runtime customization remain unresolved.",
            "Actual source constructor pass, canonical merge and lexical float-sequence transformation are replayed; exception, enum, positional-only and full main generation are not run.",
            "Generated outputs are external only and are not installed validation. Existing package and actual installed evidence are unchanged.",
            "Full public unique denominator remains unknown; no owner, typing, signature, property or usage credit.",
        ],
    }
    (options.output / "report.json").write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ("passed", "candidate_count", "changed_constructor_lines", "precise_contracts_preserved", "full_overlay_unmatched")}))


if __name__ == "__main__":
    main()
