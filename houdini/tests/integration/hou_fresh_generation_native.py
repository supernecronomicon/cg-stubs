"""Run one fresh hou frontend and cleanup with separate finite observation boundaries."""
from __future__ import annotations

import argparse
import ast
import ctypes
import hashlib
import json
import marshal
import os
import resource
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


def capture_providers(plan, result, *, verify=False, require_Qt=False, stage):
    """Record imported providers before validation; never import for inventory."""
    providers = result.setdefault("actual_providers", {})
    qt = result.setdefault("Qt_provider_observations", {})
    errors = []
    SDK_keys = {"hou": "SDK_source", "_hou": "SDK_hou_extension", "_houshfs": "SDK_houshfs_extension"}
    project_names = {"stubgen_houdini", "stubgen_houdini_libs", "annotation_overlays", "hou_cleanup_config"}
    for name, module in list(sys.modules.items()):
        is_Qt = name.startswith(("PySide6", "shiboken6", "shibokensupport"))
        is_tool = name in project_names or name.startswith(("mypy", "stubgenlib"))
        if name not in SDK_keys and not is_tool and not is_Qt and name not in {"ctypes", "_ctypes", "inspect", "types"}:
            continue
        try:
            values = vars(module)
            path = values.get("__file__")
            physical = bool(path and Path(path).is_file())
            row = {"origin": getattr(values.get("__spec__"), "origin", None),
                   "path": str(Path(path).resolve()) if physical else path,
                   "sha256": digest(Path(path)) if physical else None, "file_provider": physical}
            providers[name] = row
            if name in SDK_keys or is_tool:
                pin = plan["inputs"].get(SDK_keys[name]) if name in SDK_keys else plan["tool_providers"].get(name)
                if pin is None or not physical or row["path"] != pin["path"] or row["sha256"] != pin["sha256"]:
                    errors.append({"module": name, "reason": "actual SDK/tool provider differs from reviewed pin"})
            if is_Qt:
                qt[name] = dict(row)
                if name not in plan["Qt_module_names"]:
                    errors.append({"module": name, "reason": "Qt module name not reviewed"})
                if physical and plan["Qt_file_providers"].get(row["path"]) != row["sha256"]:
                    errors.append({"module": name, "reason": "actual Qt file provider differs from reviewed pin"})
        except (OSError, TypeError, ValueError) as error:
            providers[name] = {"observation_error_type": type(error).__name__}
            errors.append({"module": name, "reason": "provider observation failed", "error_type": type(error).__name__})
    if require_Qt:
        for name in ("PySide6", "shiboken6.Shiboken"):
            if name not in qt:
                errors.append({"module": name, "reason": "required frontend Qt provider not observed"})
    result["provider_validation_errors"] = errors
    result.setdefault("provider_observation_stages", []).append({"stage": stage, "verify": verify,
                                                               "require_Qt": require_Qt, "errors": list(errors)})
    if verify:
        assert not errors, errors


def run_fresh_frontend(plan, root, source, hou, generator, libraries, slots, originals, result):
    """Use the established finite frontend adaptation, then restore it before cleanup."""
    import mypy.stubgen
    row = result["frontend"]
    tree = ast.parse(source.read_text())
    classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    allowed_names = {node.name for node in classes}
    row.update(phase="preflight", enum_read_limit=len(classes), enum_reads=[], module_queries=[], forbidden_calls=[])
    expected = list(originals)
    expected[2] = generator.ASTStubGenerator
    assert all(getattr(module, name) is value for (module, name), value in zip(slots, expected))
    actual_inspect = libraries.InProcessModuleInspect
    class BoundedInspect(actual_inspect):
        def get_package_properties(self, name):
            row["module_queries"].append(name)
            assert name == "hou" and row["module_queries"] == ["hou"]
            assert "__path__" not in vars(hou)
            value = super().get_package_properties(name)
            row.setdefault("module_properties", []).append({"name": value.name, "file": value.file,
                "path": value.path, "all": value.all, "is_c_module": value.is_c_module,
                "subpackages": value.subpackages})
            assert value.name == "hou" and value.file == hou.__file__ and not value.is_c_module and not value.subpackages
            return value
    enum_reader = generator.ASTStubGenerator.get_runtime_enum_names
    def enum_read(name):
        observation = {"class_name": name, "status": "started"}
        row["enum_reads"].append(observation)
        try:
            assert name in allowed_names and len(row["enum_reads"]) <= len(classes)
            values = enum_reader(name)
            observation.update(status="complete", enum_names=sorted(values))
            return values
        except BaseException as error:
            observation.update(status="failed", error_type=type(error).__name__)
            raise
    def forbidden(*args, **kwargs):
        row["forbidden_calls"].append("constructor_or_later_cleanup")
        raise SDKCallViolation("Frontend invoked constructor classifier or later cleanup")
    guarded = ["has_no_constructor", *plan["phases"]]
    saved = {name: getattr(generator, name) for name in guarded}
    oldcwd = Path.cwd()
    previous_cache = os.environ.get("MYPY_CACHE_DIR")
    work = root / "frontend"
    work.mkdir()
    raw = work / "stubs/hou.pyi"
    try:
        mypy.stubgen.ModuleInspect = BoundedInspect
        generator.ASTStubGenerator.get_runtime_enum_names = staticmethod(enum_read)
        for name in guarded:
            setattr(generator, name, forbidden)
        os.chdir(work)
        os.environ["MYPY_CACHE_DIR"] = str(work / "mypy-cache")
        row["phase"] = "existing_frontend"
        result["frontend_runs"] += 1
        assert result["frontend_runs"] == plan["frontend_runs_allowed"] == 1
        try:
            mypy.stubgen.main(plan["frontend_args"])
        except SystemExit as error:
            if error.code:
                raise
        assert raw.is_file()
        (work / "raw-hou.pyi").write_bytes(raw.read_bytes())
        row["raw_sha256"] = digest(raw)
        assert row["raw_sha256"] == plan["inputs"]["retained_raw"]["sha256"]
        row["phase"] = "first_cleanup"
        generator.fix_swig_attributes(str(raw))
        (work / "first-cleanup-hou.pyi").write_bytes(raw.read_bytes())
        row["first_cleanup_sha256"] = digest(raw)
        assert row["first_cleanup_sha256"] == plan["inputs"]["first_cleanup"]["sha256"]
        assert row["module_queries"] == ["hou"] and not row["forbidden_calls"]
        row.update(complete=True, phase="fresh_first_cleanup_complete")
    except BaseException as error:
        row.update(error_type=type(error).__name__, error_message=str(error))
        raise
    finally:
        os.chdir(oldcwd)
        if previous_cache is None:
            os.environ.pop("MYPY_CACHE_DIR", None)
        else:
            os.environ["MYPY_CACHE_DIR"] = previous_cache
        for name, value in saved.items():
            setattr(generator, name, value)
        generator.ASTStubGenerator.get_runtime_enum_names = staticmethod(enum_reader)
        for (module, name), value in zip(slots, originals):
            setattr(module, name, value)
        row["adaptation_restored"] = all(getattr(generator, name) is value for name, value in saved.items()) and generator.ASTStubGenerator.get_runtime_enum_names is enum_reader
        row["tool_globals_restored"] = all(getattr(module, name) is value for (module, name), value in zip(slots, originals))
        row["cwd_restored"] = Path.cwd() == oldcwd
        row["cache_environment_restored"] = os.environ.get("MYPY_CACHE_DIR") == previous_cache
        assert row["adaptation_restored"] and row["tool_globals_restored"] and row["cwd_restored"] and row["cache_environment_restored"]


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
              "phases": [], "source_constructor_probes_enabled": False, "frontend_runs": 0, "frontend": {"complete": False}, "process_creation_attempts": [],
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
    tool_slots = []
    tool_originals = []
    guard = None
    source = Path(plan["SDK_root"]) / "houdini/python3.13libs/hou.py"
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    assert sorted(os.sched_getaffinity(0)) == plan["cores"]
    def no_process(event, args):
        if event in {"subprocess.Popen", "os.fork", "os.forkpty", "os.posix_spawn", "os.exec", "os.system"}:
            result["process_creation_attempts"].append(event)
            raise SDKCallViolation("Child creation forbidden")
    sys.addaudithook(no_process)
    try:
        for path, expected in plan["Qt_file_providers"].items():
            assert digest(Path(path)) == expected
        for pin in plan["inputs"].values():
            assert digest(Path(pin["path"])) == pin["sha256"]
        for pin in plan["tool_providers"].values():
            assert digest(Path(pin["path"])) == pin["sha256"]
        sys.path.insert(0, plan["project_houdini"])
        sys.path.insert(1, plan["tool_site_packages"])
        import hou
        import _hou
        import _houshfs
        capture_providers(plan, result, verify=True, stage="SDK_imports")
        assert "stubgen_houdini_libs" not in sys.modules and "stubgen_houdini" not in sys.modules
        import mypy.stubgen
        import mypy.stubgenc
        import mypy.stubdoc
        capture_providers(plan, result, verify=True, stage="mypy_imports_before_slots")
        tool_slots = [(mypy.stubgen, "InspectionStubGenerator"), (mypy.stubgenc, "InspectionStubGenerator"),
                      (mypy.stubgen, "ASTStubGenerator"), (mypy.stubgen, "ModuleInspect"),
                      (mypy.stubgen, "SelfTraverser"), (mypy.stubdoc, "DocStringParser")]
        tool_originals = [getattr(module, name) for module, name in tool_slots]
        import stubgen_houdini_libs as libraries
        capture_providers(plan, result, verify=True, stage="library_import_before_use")
        for (module, name), value in zip(tool_slots, tool_originals):
            setattr(module, name, value)
        assert all(getattr(module, name) is value for (module, name), value in zip(tool_slots, tool_originals))
        import stubgen_houdini as generator
        capture_providers(plan, result, verify=True, stage="generator_import_before_use")
        assert generator.ASTStubGenerator.__bases__ == (tool_originals[2],)
        run_fresh_frontend(plan, root, source, hou, generator, libraries, tool_slots, tool_originals, result)
        import annotation_overlays
        capture_providers(plan, result, verify=True, require_Qt=True, stage="after_frontend")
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

        output = work / "hou.pyi"
        output.write_bytes((root / "frontend/first-cleanup-hou.pyi").read_bytes())
        assert digest(output) == plan["inputs"]["first_cleanup"]["sha256"]
        phases = ["type_unconstructible_classes", "type_exception_messages", "type_enum_values", "apply_overlay",
                  "take_float_sequences", "mark_positional_only", "report_untyped_constructors", "report_bare_enum_values"]
        sys.setprofile(guard)
        for index, phase in enumerate(phases):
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
        assert guard.expansion_calls == guard.expansion_native_calls == 1 and guard.expansion_results == [plan["SDK_root"]]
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
        capture_providers(plan, result, verify=False, stage="final_observation")
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm_handler)
        result["alarm_handler_restored"] = signal.getsignal(signal.SIGALRM) is previous_alarm_handler
        result["alarm_cancelled"] = signal.getitimer(signal.ITIMER_REAL)[0] == 0
        result["profile_active_at_stop"] = guard is not None and sys.getprofile() is guard
        sys.setprofile(previous_profile)
        for module, name, function in original:
            setattr(module, name, function)
        for (module, name), value in zip(tool_slots, tool_originals):
            setattr(module, name, value)
        result["tool_globals_restored"] = len(tool_slots) == 6 and all(
            getattr(module, name) is value for (module, name), value in zip(tool_slots, tool_originals))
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
        result["Qt_input_preservation"] = {path: Path(path).is_file() and digest(Path(path)) == expected
                                           for path, expected in plan["Qt_file_providers"].items()}
        result["complete"] = result["complete"] and not result["provider_validation_errors"] and all(result["Qt_input_preservation"].values()) and result["tool_globals_restored"] and result["frontend"]["complete"]
        result["explicit_artifacts"] = {str(p.relative_to(root)): digest(p) for p in work.glob("*.pyi")}
        for relative in ("frontend/raw-hou.pyi", "frontend/first-cleanup-hou.pyi", "frontend/stubs/hou.pyi"):
            path = root / relative
            if path.is_file():
                result["explicit_artifacts"][relative] = digest(path)
        result["limits"] = ["The profile guard observes Python and profile-visible C calls after SDK/tool import, not opaque native implementation, every descriptor effect or process initialization.",
                            "Known SDK builtin identities and module/receiver classification are a finite observation boundary, not a universal foreign-call sandbox.",
                            "During cleanup, the only allowed SDK target is the source-bound literal HFS expansion; frontend initialization/enum metadata runs under its separate finite boundary. Metadata reads and ctypes public flag queries do not prove SDK API usage or constructor safety. Constructor probes are disabled by the selected source path, not a universal allocation-call counter.",
                            "Child alarm is cooperative at Python execution boundaries; the parent owns the hard process deadline and cleanup.",
                            "One fresh hou frontend plus cleanup is not unmodified fullmain, fresh combined hou+pdg packaging, installed validation or all-configuration proof."]
        (root / "native.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
