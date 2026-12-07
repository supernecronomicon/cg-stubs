"""Run existing hou cleanup on retained input with bounded SDK-call observation."""
from __future__ import annotations

import argparse
import ast
import ctypes
import hashlib
import json
import marshal
import struct
import signal
from pathlib import Path
import sys
import types


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


CODE_FIELDS = (
    "co_argcount", "co_posonlyargcount", "co_kwonlyargcount", "co_nlocals",
    "co_stacksize", "co_flags", "co_code", "co_consts", "co_names",
    "co_varnames", "co_filename", "co_name", "co_qualname", "co_firstlineno",
    "co_linetable", "co_exceptiontable", "co_freevars", "co_cellvars",
)


def code_value(value):
    """Preserve code structure and constant types without marshal reference flags."""
    kind = type(value)
    if kind is types.CodeType:
        return {"type": "code", "fields": code_snapshot(value)}
    if kind in (tuple, frozenset):
        items = [code_value(item) for item in value]
        if kind is frozenset:
            items.sort(key=lambda item: json.dumps(item, sort_keys=True))
        return {"type": kind.__name__, "items": items}
    if kind is bytes:
        return {"type": "bytes", "hex": value.hex()}
    if kind is float:
        return {"type": "float", "bits": struct.pack(">d", value).hex()}
    if kind is complex:
        return {"type": "complex", "bits": struct.pack(">dd", value.real, value.imag).hex()}
    if kind in (str, int, bool, type(None)):
        return {"type": kind.__name__, "value": value}
    if value is Ellipsis:
        return {"type": "ellipsis"}
    raise TypeError("Unsupported code constant type: " + kind.__name__)


def code_snapshot(code):
    assert type(code) is types.CodeType
    return {field: code_value(getattr(code, field)) for field in CODE_FIELDS}


class SDKCallViolation(RuntimeError):
    pass


class SDKCallGuard:
    """Observe Python/profile-visible SDK calls; not a native-code sandbox."""
    def __init__(self, sdk_roots, known_targets, *, expansion_code=None, expansion_target=None,
                 receiver=None, caller_code=None, expected_root=None):
        self.sdk_roots = tuple(str(p) for p in sdk_roots)
        self.known_targets = {id(x) for x in known_targets}
        self.expansion_code = expansion_code
        self.expansion_target = expansion_target
        self.receiver = receiver
        self.caller_code = caller_code
        self.expected_root = expected_root
        self.phase = None
        self.active_expansion = None
        self.expansion_calls = 0
        self.expansion_native_calls = 0
        self.expansion_results = []
        self.violations = []

    def fail(self, reason):
        self.violations.append({"phase": self.phase, "reason": reason})
        raise SDKCallViolation(reason)

    def sdk_builtin(self, function):
        if id(function) in self.known_targets:
            return True
        module = getattr(function, "__module__", None)
        receiver = getattr(function, "__self__", None)
        owner_module = getattr(type(receiver), "__module__", None)
        class_module = getattr(receiver, "__module__", None) if isinstance(receiver, type) else None
        return any(isinstance(name, str) and name.split(".")[0] in {"hou", "_hou", "_houshfs", "houcppportion", "pdg", "_pdg"}
                   for name in (module, owner_module, class_module))

    def __call__(self, frame, event, arg):
        if event == "call" and frame.f_code.co_filename.startswith(self.sdk_roots):
            if frame.f_code is not self.expansion_code:
                self.fail("Unexpected SDK Python body")
            if self.phase != "type_enum_values" or frame.f_back is None or frame.f_back.f_code is not self.caller_code:
                self.fail("Unexpected expansion phase or caller")
            values = frame.f_locals
            if values.get("self") is not self.receiver or values.get("str") != "$HFS" or values.get("expand_tilde") is not True:
                self.fail("Unexpected expansion receiver or arguments")
            if self.expansion_calls or self.active_expansion is not None:
                self.fail("Extra expansion call")
            self.expansion_calls += 1
            self.active_expansion = frame
        elif event == "c_call" and self.sdk_builtin(arg):
            if arg is not self.expansion_target or frame is not self.active_expansion:
                self.fail("Unexpected SDK builtin invocation")
            if self.expansion_native_calls:
                self.fail("Extra expansion builtin invocation")
            self.expansion_native_calls += 1
        elif event == "return" and frame is self.active_expansion:
            if type(arg) is not str or arg != self.expected_root:
                self.fail("Unexpected expansion result")
            self.expansion_results.append(arg)
            self.active_expansion = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("plan", type=Path)
    options = parser.parse_args()
    plan = json.loads(options.plan.read_text())
    root = options.root
    work = root / "cleanup"
    work.mkdir()
    result = {"complete": False, "exercise_sha256": digest(Path(__file__)), "plan_sha256": digest(options.plan),
              "phases": [], "source_constructor_probes_enabled": False, "frontend_runs": 0, "process_creation_attempts": [],
              "actual_providers": {}, "actual_builtin_metadata": [], "overlay_merges": []}
    previous_profile = sys.getprofile()
    previous_alarm_handler = signal.getsignal(signal.SIGALRM)
    previous_timer = signal.getitimer(signal.ITIMER_REAL)
    assert previous_timer[0] == 0
    modules_before = set(sys.modules)
    def timeout(signum, frame):
        raise TimeoutError("Child cleanup deadline expired")
    signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, plan["child_deadline_seconds"])
    result["child_deadline_seconds"] = plan["child_deadline_seconds"]
    original = []
    guard = None
    source = Path(plan["SDK_root"]) / "houdini/python3.13libs/hou.py"
    try:
        for pin in plan["inputs"].values():
            assert digest(Path(pin["path"])) == pin["sha256"]
        for pin in plan["tool_providers"].values():
            assert digest(Path(pin["path"])) == pin["sha256"]
        sys.path.insert(0, plan["project_houdini"])
        sys.path.insert(1, plan["tool_site_packages"])
        import hou
        import _hou
        import _houshfs
        import stubgen_houdini as generator
        import annotation_overlays
        providers = result["actual_providers"]
        for name, module in list(sys.modules.items()):
            if name in {"hou", "_hou", "_houshfs", "ctypes", "_ctypes", "inspect", "types", "annotation_overlays", "stubgen_houdini", "hou_cleanup_config"} or name.startswith(("mypy", "stubgenlib", "PySide6", "shiboken6")):
                path = getattr(module, "__file__", None)
                providers[name] = {"origin": getattr(getattr(module, "__spec__", None), "origin", None),
                                   "path": str(Path(path).resolve()) if path else None,
                                   "sha256": digest(Path(path)) if path and Path(path).is_file() else None}
        for name, key in (("hou", "SDK_source"), ("_hou", "SDK_hou_extension"), ("_houshfs", "SDK_houshfs_extension")):
            assert providers[name]["path"] == plan["inputs"][key]["path"]
            assert providers[name]["sha256"] == plan["inputs"][key]["sha256"]
        for name, pin in plan["tool_providers"].items():
            if name in providers:
                assert providers[name]["path"] == pin["path"] and providers[name]["sha256"] == pin["sha256"], name
        for name, observed in providers.items():
            if name in {"stubgen_houdini", "annotation_overlays", "hou_cleanup_config"} or name.startswith(("mypy", "stubgenlib")):
                assert name in plan["tool_providers"], name
        expansion = hou.text.expandString
        binding = result["expansion_binding"] = {"actual_type_module": type(expansion).__module__, "actual_type_name": type(expansion).__qualname__}
        assert isinstance(expansion, types.MethodType)
        binding["receiver_is_hou_text"] = expansion.__self__ is hou.text
        binding["globals_are_pinned_hou"] = expansion.__func__.__globals__ is vars(hou)
        binding["globals_extension_is_pinned_hou"] = expansion.__func__.__globals__.get("_hou") is _hou
        binding["defaults_match"] = expansion.__func__.__defaults__ == (True,)
        binding["actual_runtime_code_sha256"] = hashlib.sha256(marshal.dumps(expansion.__func__.__code__)).hexdigest()
        assert binding["receiver_is_hou_text"] and binding["globals_are_pinned_hou"]
        assert binding["globals_extension_is_pinned_hou"] and binding["defaults_match"]
        compiled = compile(source.read_text(), str(source), "exec", flags=0, dont_inherit=True, optimize=sys.flags.optimize)
        class_code = next(c for c in compiled.co_consts if isinstance(c, types.CodeType) and c.co_name == "text")
        expected_code = next(c for c in class_code.co_consts if isinstance(c, types.CodeType) and c.co_name == "expandString")
        binding["expected_runtime_code_sha256"] = hashlib.sha256(marshal.dumps(expected_code)).hexdigest()
        actual_fields = code_snapshot(expansion.__func__.__code__)
        expected_fields = code_snapshot(expected_code)
        binding["reference_compile_dont_inherit"] = True
        binding["code_identity_method"] = "type-sensitive recursive comparison of all 18 code fields"
        binding["code_field_comparison"] = {
            field: {
                "equal": actual_fields[field] == expected_fields[field],
                "actual_sha256": hashlib.sha256(json.dumps(actual_fields[field], sort_keys=True).encode()).hexdigest(),
                "expected_sha256": hashlib.sha256(json.dumps(expected_fields[field], sort_keys=True).encode()).hexdigest(),
            } for field in CODE_FIELDS
        }
        binding["different_code_fields"] = [field for field in CODE_FIELDS if actual_fields[field] != expected_fields[field]]
        binding["runtime_code_matches_compiled_source"] = not binding["different_code_fields"]
        assert binding["runtime_code_matches_compiled_source"], binding["different_code_fields"]
        source_tree = ast.parse(source.read_text())
        cls = next(c for c in source_tree.body if isinstance(c, ast.ClassDef) and c.name == "text")
        fn = next(f for f in cls.body if isinstance(f, ast.FunctionDef) and f.name == "expandString")
        assert len(fn.body) == 2 and isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) and isinstance(fn.body[0].value.value, str)
        assert isinstance(fn.body[1], ast.Return) and isinstance(fn.body[1].value, ast.Call)
        returned = fn.body[1].value
        assert ast.unparse(returned.func) == "_hou.text_expandString" and [ast.unparse(a) for a in returned.args] == ["self", "str", "expand_tilde"] and not returned.keywords
        assert type(_hou.text_expandString) is types.BuiltinFunctionType
        binding.update(source_AST_sha256=hashlib.sha256(ast.dump(fn, include_attributes=False).encode()).hexdigest(),
                       native_target_module=_hou.text_expandString.__module__)
        known = [value for module in (hou, _hou, _houshfs) for value in vars(module).values()
                 if type(value) is types.BuiltinFunctionType]
        guard = SDKCallGuard([str(source.parent), str(Path(plan["SDK_root"]) / "houdini/pdg")], known,
            expansion_code=expansion.__func__.__code__, expansion_target=_hou.text_expandString,
            receiver=hou.text, caller_code=generator.EnumValueTyper.__init__.__code__, expected_root=plan["SDK_root"])
        result["known_SDK_builtin_identities"] = len({id(x) for x in known})
        getter = ctypes.pythonapi["PyCFunction_GetFlags"]
        getter.argtypes = [ctypes.py_object]
        getter.restype = ctypes.c_int
        address = ctypes.cast(getter, ctypes.c_void_p).value
        mapped = []
        for line in Path("/proc/self/maps").read_text().splitlines():
            fields = line.split(maxsplit=5)
            low, high = (int(x, 16) for x in fields[0].split("-"))
            if address is not None and low <= address < high:
                assert len(fields) == 6
                mapped.append(Path(fields[5]))
        result["metadata_getter_mapped_candidates"] = [{"path": str(path), "sha256": digest(path)} for path in mapped]
        assert len(mapped) == 1 and str(mapped[0].resolve()) == plan["inputs"]["SDK_libpython"]["path"]
        assert digest(mapped[0]) == plan["inputs"]["SDK_libpython"]["sha256"]
        result["metadata_getter_provider"] = {"path": str(mapped[0]), "sha256": digest(mapped[0])}
        builtin_queries = result["actual_builtin_metadata"]
        actual_keyword_helper = generator.rejects_keywords

        def observed_keywords(function):
            row = {"module": getattr(function, "__module__", None), "name": getattr(function, "__qualname__", None), "status": "started"}
            builtin_queries.append(row)
            try:
                assert type(function) is types.BuiltinFunctionType
                row["flags"] = getter(function)
                decision = actual_keyword_helper(function)
                row.update(rejects_keywords=decision, status="complete")
                return decision
            except BaseException as error:
                row.update(status="failed", error_type=type(error).__name__, error_message=str(error))
                raise

        original.append((generator, "rejects_keywords", actual_keyword_helper))
        generator.rejects_keywords = observed_keywords
        actual_merge = annotation_overlays.merge
        merges = result["overlay_merges"]

        def observed_merge(*args, **kwargs):
            row = {"status": "started"}
            merges.append(row)
            try:
                merged = actual_merge(*args, **kwargs)
                row.update(unmatched=merged.unmatched, output_sha256=hashlib.sha256(merged.code.encode()).hexdigest())
                assert not merged.unmatched, merged.unmatched
                row["status"] = "complete"
                return merged
            except BaseException as error:
                row.update(status="failed", error_type=type(error).__name__, error_message=str(error))
                raise

        original.append((annotation_overlays, "merge", actual_merge))
        annotation_overlays.merge = observed_merge

        def no_process(event, args):
            if event in {"subprocess.Popen", "os.fork", "os.posix_spawn", "os.exec", "os.system"}:
                result["process_creation_attempts"].append(event)
                raise SDKCallViolation("Child creation forbidden")

        sys.addaudithook(no_process)
        output = work / "hou.pyi"
        output.write_bytes(Path(plan["inputs"][plan.get("retained_input_key", "first_cleanup")]["path"]).read_bytes())
        phases = ["type_unconstructible_classes", "type_exception_messages", "type_enum_values", "apply_overlay",
                  "take_float_sequences", "mark_positional_only", "report_untyped_constructors", "report_bare_enum_values"]
        start = plan.get("start_phase", phases[0])
        assert start in (phases[0], "apply_overlay")
        phase_offset = phases.index(start)
        phases = phases[phase_offset:]
        assert phases == plan["phases"]
        result["retained_phase_start"] = start
        sys.setprofile(guard)
        for index, phase in enumerate(phases, start=phase_offset):
            guard.phase = phase
            before = digest(output)
            row = {"name": phase, "before_sha256": before, "status": "started"}
            result["phases"].append(row)
            try:
                if phase == "type_unconstructible_classes":
                    getattr(generator, phase)(str(output), source_path=str(source))
                else:
                    getattr(generator, phase)(str(output))
                snapshot = work / f"{index:02d}-{phase}.pyi"
                snapshot.write_bytes(output.read_bytes())
                row.update(after_sha256=digest(snapshot), artifact=str(snapshot.relative_to(root)))
                assert sys.getprofile() is guard
                row["status"] = "complete"
            except BaseException as error:
                snapshot = work / f"{index:02d}-{phase}-partial.pyi"
                snapshot.write_bytes(output.read_bytes())
                row.update(status="failed", error_type=type(error).__name__, error_message=str(error),
                           after_sha256=digest(snapshot), artifact=str(snapshot.relative_to(root)))
                raise
        sys.setprofile(previous_profile)
        expected_expansions = int("type_enum_values" in phases)
        assert guard.expansion_calls == guard.expansion_native_calls == expected_expansions
        assert guard.expansion_results == ([plan["SDK_root"]] if expected_expansions else [])
        assert not guard.violations and len(merges) == 1
        result.update(complete=True, actual_builtin_metadata=builtin_queries, overlay_merges=merges,
                      remaining_generic_constructors=len(generator.untyped_constructors(output.read_text())),
                      remaining_bare_enum_annotation_identities=len(generator.bare_enum_values(ast.parse(output.read_text()))),
                      final_sha256=digest(output))
    except BaseException as error:
        result["error_type"] = type(error).__name__
        result["error_message"] = str(error)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm_handler)
        result["alarm_handler_restored"] = signal.getsignal(signal.SIGALRM) is previous_alarm_handler
        result["alarm_cancelled"] = signal.getitimer(signal.ITIMER_REAL)[0] == 0
        result["profile_active_at_stop"] = guard is not None and sys.getprofile() is guard
        sys.setprofile(previous_profile)
        for module, name, function in original:
            setattr(module, name, function)
        result["profile_restored"] = sys.getprofile() is previous_profile
        result["wrapped_helpers_restored"] = all(getattr(m, n) is f for m, n, f in original)
        if guard is not None:
            result["call_guard"] = {"expansion_calls": guard.expansion_calls, "expansion_native_calls": guard.expansion_native_calls,
                                    "expansion_results": guard.expansion_results, "violations": guard.violations,
                                    "active_expansion_cleared": guard.active_expansion is None}
        result["input_preservation"] = {name: Path(pin["path"]).is_file() and digest(Path(pin["path"])) == pin["sha256"] for name, pin in plan["inputs"].items()}
        result["tool_input_preservation"] = {name: Path(pin["path"]).is_file() and digest(Path(pin["path"])) == pin["sha256"] for name, pin in plan["tool_providers"].items()}
        result["module_delta"] = {}
        for name in sorted(set(sys.modules) - modules_before):
            module = sys.modules[name]
            if isinstance(module, types.ModuleType):
                values = vars(module)
                path = values.get("__file__")
                result["module_delta"][name] = {"path": str(Path(path).resolve()) if path else None,
                    "sha256": digest(Path(path)) if path and Path(path).is_file() else None}
        result["exercise_unchanged"] = digest(Path(__file__)) == result["exercise_sha256"]
        result["plan_unchanged"] = digest(options.plan) == result["plan_sha256"]
        result["complete"] = (result["complete"] and all(result["input_preservation"].values())
                              and all(result["tool_input_preservation"].values())
                              and result["exercise_unchanged"] and result["plan_unchanged"])
        result["explicit_artifacts"] = {str(p.relative_to(root)): digest(p) for p in work.glob("*.pyi")}
        result["limits"] = ["The profile guard observes Python and profile-visible C calls after SDK/tool import, not opaque native implementation, every descriptor effect or process initialization.",
                            "Known SDK builtin identities and module/receiver classification are a finite observation boundary, not a universal foreign-call sandbox.",
                            "The only allowed SDK target is the source-bound literal HFS expansion; metadata reads and ctypes public flag queries do not prove SDK API usage or constructor safety. Constructor probes are disabled by the selected source path, not a universal allocation-call counter.",
                            "Child alarm is cooperative at Python execution boundaries; the parent owns the hard process deadline and cleanup.",
                            "Retained frontend input plus actual cleanup is not a fresh end-to-end frontend/package run or installed validation."]
        (root / "native.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
