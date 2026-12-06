"""Classify a pinned hou constructor cohort without importing Houdini."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.abc
import json
from pathlib import Path
import sys


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def immediate_rejection(function: ast.FunctionDef) -> bool:
    body = function.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        if isinstance(body[0].value.value, str):
            body = body[1:]
    if len(body) != 1 or not isinstance(body[0], ast.Raise):
        return False
    raised = body[0]
    value = raised.exc
    return (
        raised.cause is None
        and isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == "AttributeError"
        and len(value.args) == 1
        and not value.keywords
        and isinstance(value.args[0], ast.Constant)
        and isinstance(value.args[0].value, str)
        and value.args[0].value.startswith("No constructor defined")
    )


def constructors(tree: ast.Module) -> dict[str, list[ast.FunctionDef]]:
    return {
        node.name: [f for f in node.body if isinstance(f, ast.FunctionDef) and f.name == "__init__"]
        for node in tree.body if isinstance(node, ast.ClassDef)
    }


def signature(function: ast.FunctionDef) -> dict:
    args = function.args
    parameters = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    parameters += [arg for arg in (args.vararg, args.kwarg) if arg is not None]
    return {
        "line": function.lineno,
        "signature": f"def __init__({ast.unparse(args)}) -> {ast.unparse(function.returns) if function.returns else '<missing>'}",
        "decorators": [ast.unparse(d) for d in function.decorator_list],
        "missing_annotations": [a.arg for a in parameters if a.arg not in {"self", "cls"} and a.annotation is None],
        "generic_untyped_variadics": bool(
            args.vararg and args.kwarg and args.vararg.annotation is None and args.kwarg.annotation is None
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    plan = json.loads(options.plan.read_text())
    inputs = plan["inputs"]
    for value in inputs.values():
        assert digest(Path(value["path"])) == value["sha256"]
    assert not options.output.exists()
    options.output.mkdir()

    class DenySDK(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname.split(".")[0] in {"hou", "_hou", "_houshfs", "pdg", "_pdg", "PySide6", "shiboken6"}:
                raise AssertionError("SDK runtime import forbidden in static classification")

    sys.meta_path.insert(0, DenySDK())
    assert not {"hou", "_hou", "pdg", "_pdg"}.intersection(sys.modules)
    sys.path.insert(0, plan["project_houdini"])
    import annotation_overlays
    import stubgen_houdini as generator

    for name, module in (("generator", generator), ("merger", annotation_overlays)):
        actual = Path(module.__file__).resolve()
        assert str(actual) == inputs[name]["path"] and digest(actual) == inputs[name]["sha256"]

    def read(name):
        return Path(inputs[name]["path"]).read_text()

    native = json.loads(read("native_prefix_result"))
    cohort = native["constructor_candidates"]
    names = {row["class_name"] for row in cohort}
    assert len(cohort) == len(names) == plan["cohort_count"] == 392
    cleaned = read("cleaned_stub")
    assert {c.name for c, _ in generator.untyped_constructors(cleaned)} == names
    source_tree = ast.parse(read("SDK_source"))
    overlay_tree = ast.parse(read("canonical_overlay"))
    shipped_tree = ast.parse(read("shipped_stub"))
    source_classes = {}
    for node in source_tree.body:
        if isinstance(node, ast.ClassDef):
            source_classes.setdefault(node.name, []).append(node)
    source_inits = constructors(source_tree)
    overlay_inits = constructors(overlay_tree)
    shipped_inits = constructors(shipped_tree)
    census = json.loads(read("source_census"))
    assert census["source_modules"][0]["source_sha256"] == inputs["SDK_source"]["sha256"]
    bindings = {row["identity"]: row for row in census["bindings"] if row["logical_path"] == "hou.py"}
    wildcard_boundary = bindings["hou.*"]
    assert wildcard_boundary["kind"] == "star_import"
    rows = []
    full_external = []
    nonrejection_names = []
    for candidate in cohort:
        name = candidate["class_name"]
        classes = source_classes[name]
        functions = source_inits[name]
        assert len(classes) == len(functions) == 1, name
        cls, function = classes[0], functions[0]
        immediate = immediate_rejection(function)
        assert immediate == candidate["textual_rejection"], name
        binding = bindings["hou." + name]
        assert binding["kind"] == "class" and len(binding["locations"]) == 1, name
        overlay = overlay_inits.get(name, [])
        shipped = shipped_inits.get(name, [])
        assert shipped, name
        if not immediate:
            nonrejection_names.append(name)
            assert overlay and all(not signature(f)["missing_annotations"] for f in overlay), name
            assert all(not signature(f)["generic_untyped_variadics"] for f in shipped), name
        else:
            assert all(any(a.arg == "no_constructor" and a.annotation is not None
                           and ast.unparse(a.annotation) == "Never" for a in f.args.kwonlyargs)
                       for f in shipped), name
        rows.append({
            "class_name": name,
            "source_class_line": cls.lineno,
            "source_init_line": function.lineno,
            "source_init_ast_sha256": hashlib.sha256(ast.dump(function, include_attributes=False).encode()).hexdigest(),
            "source_body_statement_kinds": [type(statement).__name__ for statement in function.body],
            "source_function_decorators": [ast.unparse(d) for d in function.decorator_list],
            "source_class_decorators": [ast.unparse(d) for d in cls.decorator_list],
            "source_immediate_unconditional_rejection": immediate,
            "lexical_binding_record": binding,
            "canonical_constructors": [signature(f) for f in overlay],
            "shipped_constructors": [signature(f) for f in shipped],
            "disposition": "source_immediate_rejection_and_existing_shipped_contract" if immediate else "existing_canonical_precise_constructor",
            "runtime_initializer_identity_proved": False,
            "runtime_boundary": "Source facts only; trailing houcppportion wildcard import and runtime customization are not resolved by this lexical census.",
        })
        full_external.append({"class_name": name, "source_constructor_ast": ast.dump(function, include_attributes=False)})

    # Exercise the existing merger on just the 25 existing constructor contracts.
    selected = [copy.deepcopy(n) for n in overlay_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    for node in overlay_tree.body:
        if isinstance(node, ast.ClassDef) and node.name in nonrejection_names:
            selected_class = copy.deepcopy(node)
            selected_class.body = [copy.deepcopy(f) for f in overlay_inits[node.name]]
            selected.append(selected_class)
    selected_text = ast.unparse(ast.Module(body=selected, type_ignores=[]))
    merged = annotation_overlays.merge(cleaned, selected_text, stub=True)
    assert not merged.unmatched, merged.unmatched
    merged_inits = constructors(ast.parse(merged.code))
    def contract(function):
        return {
            "arguments": ast.dump(function.args, include_attributes=False),
            "return": ast.dump(function.returns, include_attributes=False) if function.returns else None,
            "decorators": [ast.dump(d, include_attributes=False) for d in function.decorator_list
                           if not (isinstance(d, ast.Name) and d.id == "replace")],
        }

    for name in nonrejection_names:
        assert all(not signature(f)["missing_annotations"] and not signature(f)["generic_untyped_variadics"]
                   for f in merged_inits[name]), name
        assert [contract(f) for f in merged_inits[name]] == [contract(f) for f in overlay_inits[name]], name

    def unrelated_declarations(text):
        tree = ast.parse(text)
        tree.body = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in nonrejection_names:
                node.body = [f for f in node.body if not (isinstance(f, ast.FunctionDef) and f.name == "__init__")]
        return ast.dump(tree, include_attributes=False)

    assert unrelated_declarations(cleaned) == unrelated_declarations(merged.code)
    (options.output / "selected-constructor-overlay.pyi").write_text(selected_text + "\n")
    (options.output / "selected-merged-hou.pyi").write_text(merged.code)
    (options.output / "source-constructors-full-AST.json").write_text(json.dumps(full_external, indent=2) + "\n")
    assert sum(row["source_immediate_unconditional_rejection"] for row in rows) == 367
    assert len(nonrejection_names) == 25
    for value in inputs.values():
        assert digest(Path(value["path"])) == value["sha256"]
    result = {
        "passed": True,
        "exercise_sha256": digest(Path(__file__)),
        "plan_sha256": digest(options.plan),
        "candidate_count": len(rows),
        "immediate_source_rejections": 367,
        "nonrejection_existing_canonical_constructors": 25,
        "selected_merger_matches": 25,
        "unmatched_overlay_entries": merged.unmatched,
        "exact_ordered_canonical_contracts_preserved": 25,
        "unrelated_declarations_preserved": True,
        "wildcard_runtime_boundary": wildcard_boundary,
        "rows": rows,
        "runtime_initializer_identities_proved": 0,
        "native_runs": 0,
        "constructor_calls": 0,
        "SDK_runtime_imports": 0,
        "newly_typed": 0,
        "existing_signature_improvements": 0,
        "full_public_denominator_known": False,
        "artifacts": {p.name: digest(p) for p in options.output.iterdir() if p.is_file()},
        "limits": [
            "Syntactic source rejection is distinct from actual runtime initializer identity, allocation or safety.",
            "The existing source census has one lexical class binding per candidate, but its trailing wildcard import and runtime customization remain unresolved here.",
            "Canonical overlay declarations and selected AST merge preserve existing precise contracts; this is neither installed validation nor native call proof.",
            "Complete SDK constructor AST bodies/docstrings stay in external evidence; portable summaries contain locations, structural facts and hashes only.",
        ],
    }
    (options.output / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("passed", "candidate_count", "immediate_source_rejections", "nonrejection_existing_canonical_constructors", "selected_merger_matches")}))


if __name__ == "__main__":
    main()
