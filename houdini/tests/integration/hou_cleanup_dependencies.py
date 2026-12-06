"""Audit the existing hou cleanup's pinned source and retained candidate forms."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    forbidden = {"hou", "_hou", "_houshfs", "pdg", "_pdg", "PySide6", "shiboken6", "ctypes"}
    assert not forbidden.intersection(sys.modules)

    def audit(event, args):
        if event == "import" and args[0].split(".")[0] in forbidden:
            raise AssertionError("SDK or FFI import forbidden in dependency audit")

    sys.addaudithook(audit)
    source_path = Path(plan["inputs"]["generator"]["path"])
    source = source_path.read_text()
    tree = ast.parse(source)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    enum_class = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "EnumValueTyper")
    methods = {n.name: n for n in enum_class.body if isinstance(n, ast.FunctionDef)}
    expected_order = ["mypy.stubgen.main", "fix_swig_attributes", "type_unconstructible_classes",
                      "type_exception_messages", "type_enum_values", "apply_overlay", "take_float_sequences",
                      "mark_positional_only", "report_untyped_constructors", "report_bare_enum_values"]
    main_calls = [ast.unparse(n.value.func) for n in functions["main"].body
                  if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)]
    assert main_calls == expected_order
    keyword_calls = [n for n in ast.walk(functions["rejects_keywords"])
                     if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "func"]
    assert len(keyword_calls) == 1 and not keyword_calls[0].args
    assert len(keyword_calls[0].keywords) == 1
    assert keyword_calls[0].keywords[0].arg == "__no_such_keyword__"
    expansion = [n for n in ast.walk(methods["__init__"])
                 if isinstance(n, ast.Call) and ast.unparse(n.func) == "hou.text.expandString"]
    assert len(expansion) == 1 and len(expansion[0].args) == 1
    assert ast.literal_eval(expansion[0].args[0]) == "$HFS"

    # Execute only these three existing lexical definitions, with explicit globals.
    lexical_nodes = [next(n for n in tree.body if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == "BARE_ENUM_VALUE" for t in n.targets)),
                     functions["scopes_of"], functions["bare_enum_values"]]
    lexical = {"ast": ast, "re": re}
    exec(compile(ast.Module(body=lexical_nodes, type_ignores=[]), str(source_path), "exec"), lexical)
    candidate_reports = {}
    for stage in ("first_cleanup", "after_constructor", "after_overlay_float"):
        text = Path(plan["inputs"][stage]["path"]).read_text()
        stub_tree = ast.parse(text)
        lines = text.splitlines()
        bare = lexical["bare_enum_values"](stub_tree)
        generic = []
        exception_shape = []
        positional = []
        enum_functions = []
        for scope in lexical["scopes_of"](stub_tree):
            name = scope.name if isinstance(scope, ast.ClassDef) else ""
            for function in scope.body:
                if not isinstance(function, ast.FunctionDef):
                    continue
                key = name + "." + function.name if name else function.name
                if scope is stub_tree or scope in stub_tree.body and function.name != "__init__":
                    positional.append(key)
                args = function.args
                params = [*args.posonlyargs, *args.args, *args.kwonlyargs]
                params += [a for a in (args.vararg, args.kwarg) if a is not None]
                if args.vararg and args.kwarg and args.vararg.annotation is None and args.kwarg.annotation is None and function.name == "__init__":
                    generic.append(key)
                if name and function.name == "__init__" and "(self, message: str = ..." in lines[function.lineno - 1]:
                    exception_shape.append(key)
                enum_cells = sum(bool(a.annotation is not None and lexical["BARE_ENUM_VALUE"].search(ast.unparse(a.annotation))) for a in params)
                enum_cells += bool(function.returns is not None and lexical["BARE_ENUM_VALUE"].search(ast.unparse(function.returns)))
                if enum_cells:
                    enum_functions.append({"declaration": key, "line": function.lineno,
                                           "annotation_cells": enum_cells,
                                           "runtime_doc_fallback_candidate": not bool(ast.get_docstring(function, clean=False))})
        candidate_reports[stage] = {
            "generic_constructor_count": len(generic),
            "exception_message_shape_candidates": exception_shape,
            "exception_runtime_subclass_membership_established": False,
            "bare_enum_annotation_cells": sum(r["annotation_cells"] for r in enum_functions),
            "bare_enum_annotation_identity_count": len(bare),
            "bare_enum_annotation_identities": sorted(bare),
            "enum_declaration_candidates": enum_functions,
            "runtime_doc_fallback_candidates": sum(r["runtime_doc_fallback_candidate"] for r in enum_functions),
            "potential_positional_lookup_declarations": len(positional),
            "potential_positional_lookup_spellings": positional,
            "actual_runtime_builtin_subset_known": False,
        }
    assert candidate_reports["first_cleanup"]["generic_constructor_count"] == 392
    assert candidate_reports["after_constructor"]["generic_constructor_count"] == 25
    assert candidate_reports["after_overlay_float"]["generic_constructor_count"] == 0

    def owner(name):
        return methods[name.split(".", 1)[1]] if name.startswith("EnumValueTyper.") else functions[name]

    dependency_specs = [
        ("type_unconstructible_classes", "source generation policy", "Reads pinned source; default imports hou to locate __file__; no class call after preceding correction."),
        ("type_exception_messages", "runtime metadata", "getattr(hou,name), isinstance and issubclass against hou.Error; dynamic attribute hooks and runtime subclass membership are not established by source forms."),
        ("type_enum_values", "mixed lexical and runtime metadata", "Uses runtime enum namespace and docs/help provider; edits existing source annotations without evaluating annotation expressions."),
        ("hou_enum_classes", "runtime metadata", "vars(hou), vars(class) and isinstance(value,hou.EnumValue); no enum value constructor is called."),
        ("EnumValueTyper.__init__", "SDK function call and archive read", "Calls hou.text.expandString with literal $HFS, then reads every hou/*.txt entry in hom.zip. This is not an import-free lexical phase."),
        ("EnumValueTyper.docs", "runtime metadata and text", "Missing source docs trigger runtime class/member __doc__ lookups; help text parsing does not execute SDK bodies. Attribute hooks remain a boundary."),
        ("apply_overlay", "lexical merger", "Uses the existing canonical overlay and merger."),
        ("take_float_sequences", "lexical transformation", "Edits parameter annotation ASTs without runtime evaluation."),
        ("mark_positional_only", "lexical edit using runtime classification", "Uses swig_positional_only_lines and therefore reaches runtime callable inspection and builtin probing."),
        ("swig_positional_only_lines", "runtime metadata", "Reads hou/class dictionaries and inspect.signature; builtin functions go to rejects_keywords. Candidate spelling counts are not runtime identities."),
        ("rejects_keywords", "potential arbitrary builtin call", "On inspect.signature ValueError, calls func(__no_such_keyword__=None). An unknown keyword alone does not prove that the builtin body cannot execute."),
        ("report_untyped_constructors", "lexical report", "Reports remaining generic constructor declarations, not native rejection behavior."),
        ("report_bare_enum_values", "lexical report", "Compares bare enum annotation identities against the canonical overlay."),
    ]
    dependencies = [{"owner": name, "line": owner(name).lineno, "end_line": owner(name).end_lineno,
                     "owner_AST_sha256": hashlib.sha256(ast.dump(owner(name), include_attributes=False).encode()).hexdigest(),
                     "kind": kind, "disposition": disposition} for name, kind, disposition in dependency_specs]
    header = Path(plan["inputs"]["CPython_method_header"]["path"]).read_text()
    assert re.search(r"PyAPI_FUNC\(int\)\s+PyCFunction_GetFlags\(PyObject \*\)", header)
    assert re.search(r"#define\s+METH_KEYWORDS\s+0x0002\b", header)
    nm = shutil.which("nm")
    assert nm
    symbols = subprocess.run([nm, "-D", plan["inputs"]["SDK_libpython"]["path"]], capture_output=True, text=True, check=True)
    matching_symbols = [line for line in symbols.stdout.splitlines() if line.split()[-1:] == ["PyCFunction_GetFlags"]]
    assert len(matching_symbols) == 1
    with zipfile.ZipFile(plan["inputs"]["help_archive"]["path"]) as archive:
        help_entries = [n for n in archive.namelist() if n.startswith("hou/") and n.endswith(".txt")]
    for pin in plan["inputs"].values():
        assert digest(Path(pin["path"])) == pin["sha256"]
    assert not forbidden.intersection(sys.modules)
    result = {
        "passed": True, "exercise_sha256": digest(Path(__file__)), "plan_sha256": digest(options.plan),
        "ordered_main_calls": main_calls, "phase_dependencies": dependencies, "retained_candidates": candidate_reports,
        "builtin_unknown_keyword_call_line": keyword_calls[0].lineno,
        "SDK_path_expansion_call_line": expansion[0].lineno, "help_archive_selected_entries": len(help_entries),
        "CPython_metadata_feasibility": {"public_declaration_present": True, "METH_KEYWORDS": "0x0002", "exported_symbol": matching_symbols[0],
            "symbol_tool": {"path": nm, "sha256": digest(Path(nm))}, "FFI_query_executed": False,
            "limit": "Header/export existence establishes an available API, not actual SDK callable flag values or approved pointer use."},
        "next_step": "Review a narrow noncalling fallback in existing rejects_keywords using supported CPython builtin metadata, restricted to actual builtin function objects; retain unsupported cases instead of executing targets. Then review a fixed retained-input cleanup metadata child with exact providers and call guards; do not repeat the frontend.",
        "safe_full_cleanup_launch_established": False,
        "SDK_runtime_imports": 0, "native_runs": 0, "FFI_queries": 0, "SDK_function_calls": 0,
        "newly_typed": 0, "existing_signature_improvements": 0, "public_owner_discoveries": 0,
        "full_public_denominator_known": False,
        "limits": ["Static potential lookup spellings and enum/message annotation candidates are not actual runtime bindings, builtin subsets, unique public owners or usage evidence.",
                   "Runtime attribute/signature metadata may invoke hooks; only exact future reviewed providers/cases can support a bounded native cleanup.",
                   "The original main ignores outdir and writes a relative stubs/hou.pyi; it must not be run inside the source tree for this assessment.",
                   "No full generation, package build, native or installed checker runs; existing package and prior proof remain unchanged."]}
    (options.output / "report.json").write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({"passed": True, "phase_dependencies": len(dependencies), "help_entries": len(help_entries),
                      "stages": {name: {k: r[k] for k in ("generic_constructor_count", "bare_enum_annotation_cells", "bare_enum_annotation_identity_count", "runtime_doc_fallback_candidates", "potential_positional_lookup_declarations")} for name, r in candidate_reports.items()}}))


if __name__ == "__main__":
    main()
