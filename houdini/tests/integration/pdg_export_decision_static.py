"""Trace existing five-file source export decisions without loading SDK modules."""
from pathlib import Path
import builtins, hashlib, importlib.abc, importlib.machinery, json, os, signal, sys, traceback

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def trace_methods(original, private, observations):
    active = []
    def traced_private(self, name, fullname=None):
        value = private(self, name, fullname)
        if active:
            active[-1]["private_decisions"].append({"name": name, "fullname": fullname, "result": value})
        return value
    def traced(self, name, full_module, name_is_alias):
        if name not in {"PDGNPollingClient", "PDGNetMQRelay"}:
            return original(self, name, full_module, name_is_alias)
        row = {"module": self.module_name, "name": name, "full_module": full_module,
               "name_is_alias": name_is_alias, "referenced": name in self.referenced_names,
               "all": self._all_, "export_less": self.export_less, "private_decisions": []}
        observations.append(row)
        active.append(row)
        try:
            value = original(self, name, full_module, name_is_alias)
            row["decision"] = value
            return value
        except BaseException as exc:
            row["error_type"] = type(exc).__name__
            raise
        finally:
            assert active.pop() is row
    return traced, traced_private

def checked_providers(modules, pins):
    providers = {}
    for name, module in list(modules.items()):
        path = getattr(module, "__file__", None)
        if path and (name.startswith(("mypy", "libcst", "stubgenlib")) or name in {"stubgen_houdini_libs", "annotation_overlays"}):
            path = str(Path(path).resolve())
            assert path in pins and sha(path) == pins[path], (name, path)
            providers[name] = {"path": path, "sha256": sha(path)}
    return providers

def output_manifest(root):
    return {str(p.relative_to(root)): sha(p) for p in root.rglob("*.pyi")}

def alias_shapes(path):
    import ast
    return [{"module": n.module, "name": alias.name, "asname": alias.asname}
            for n in ast.walk(ast.parse(path.read_text())) if isinstance(n, ast.ImportFrom)
            for alias in n.names if alias.name in {"PDGNPollingClient", "PDGNetMQRelay"}]

class CooperativeDeadline(BaseException):
    pass

def main():
    plan_path, root = (Path(p).resolve() for p in sys.argv[1:])
    plan = json.loads(plan_path.read_text())
    assert root.is_dir() and not list(root.iterdir())
    report = {"complete": False, "exercise_sha256": sha(__file__), "plan_sha256": sha(plan_path),
              "decisions": [], "providers": {}, "Hython_runs": 0,
              "newly_typed": 0, "existing_signature_improvements": 0,
              "public_owner_discoveries": 0, "native_usage_delta": 0, "installed_usage_delta": 0}
    oldcwd, oldcache = Path.cwd(), os.environ.get("MYPY_CACHE_DIR")
    changed = []
    import_changed = []
    tracer_changed = []
    oldpath, oldmeta = sys.path[:], sys.meta_path[:]
    audit_enabled = [True]
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    oldalarm = signal.getsignal(signal.SIGALRM)
    try:
        for path, digest in plan["pins"].items():
            assert sha(path) == digest, path
        selected = {"pdg/utils/mq.py", "pdg/utils/simple_mq.py", "pdg/types/houdini/hqueue.py", "pdg/types/schedulers/local.py", "pdg/types/schedulers/tbdeadline.py"}
        assert set(plan["selected_files"]) == selected and len(plan["selected_files"]) == 5
        denied = {"pdg", "_pdg", "_pdgd", "_pdgutils", "pdgutils", "hou", "_hou", "houqt", "_houqt", "PySide6", "shiboken6", "hqueue", "tractor"}
        assert not denied.intersection(sys.modules)
        class DenyVendor(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname.split(".")[0] in denied:
                    raise RuntimeError("Vendor import forbidden: " + fullname)
                spec = importlib.machinery.PathFinder.find_spec(fullname, path)
                if spec and spec.origin and str(spec.origin).startswith(plan["SDK_root"] + os.sep):
                    raise RuntimeError("SDK provider forbidden")
                return None
        sys.meta_path.insert(0, DenyVendor())
        stage = Path(plan["stage_root"])
        def audit(event, args):
            if audit_enabled[0] and event == "exec":
                source_name = args[0].co_filename
                synthetic = source_name.startswith("<") and source_name.endswith(">")
                filename = None if synthetic else os.path.realpath(source_name)
                if filename is not None and any(filename.startswith(prefix + os.sep) for prefix in (str(stage), plan["SDK_root"])):
                    raise RuntimeError("Vendor/staged execution forbidden")
        sys.addaudithook(audit)
        sys.path.insert(0, plan["project_houdini"])
        import mypy.stubgen, mypy.stubgenc, mypy.stubdoc
        report["providers_before_generator"] = checked_providers(sys.modules, plan["pins"])
        for owner, attr in ((mypy.stubgen, "InspectionStubGenerator"), (mypy.stubgenc, "InspectionStubGenerator"),
                            (mypy.stubgen, "ASTStubGenerator"), (mypy.stubgen, "ModuleInspect"),
                            (mypy.stubgen, "SelfTraverser"), (mypy.stubdoc, "DocStringParser")):
            import_changed.append((owner, attr, getattr(owner, attr)))
        import stubgen_houdini_libs as generator
        report["providers"] = checked_providers(sys.modules, plan["pins"])
        def forbidden(*args, **kwargs):
            raise RuntimeError("Runtime inspection forbidden")
        for owner, attr in ((generator.InProcessModuleInspect, "get_package_properties"),
                            (generator.mypy.stubgen, "find_module_paths_using_imports"),
                            (generator.mypy.stubgen, "generate_stub_for_c_module")):
            changed.append((owner, attr, getattr(owner, attr)))
            setattr(owner, attr, forbidden)
        try:
            __import__("pdg")
        except RuntimeError:
            report["import_guard_control"] = True
        else:
            raise AssertionError("Vendor import guard did not fire")
        try:
            exec(compile("raise AssertionError('body ran')", str(stage / "guard_control.py"), "exec"), {})
        except RuntimeError:
            report["execution_guard_control"] = True
        else:
            raise AssertionError("Vendor execution guard did not fire")
        owner = generator.ASTStubGenerator
        wrappers = trace_methods(owner.should_reexport, owner.is_private_name, report["decisions"])
        for attr, wrapper in zip(("should_reexport", "is_private_name"), wrappers):
            tracer_changed.append((owner, attr, getattr(owner, attr), attr in owner.__dict__))
            setattr(owner, attr, wrapper)
        os.environ["MYPY_CACHE_DIR"] = str(root / "cache")
        os.chdir(stage)
        def deadline(signum, frame):
            raise CooperativeDeadline("Bounded source export diagnosis deadline")
        signal.signal(signal.SIGALRM, deadline)
        signal.alarm(150)
        generator.run_stubgen(["--no-import", "--include-docstrings", "-o", str(root / "raw"), *plan["selected_files"]])
        outputs = output_manifest(root / "raw")
        assert set(outputs) == {str(Path(p).with_suffix(".pyi")) for p in plan["selected_files"]}
        report["outputs"] = outputs
        report["comparisons"] = {}
        for rel, digest in outputs.items():
            report["comparisons"][rel] = {label: {"bytes_equal": digest == sha(Path(base) / rel), "reference_sha256": sha(Path(base) / rel), "aliases": alias_shapes(Path(base) / rel)} for label, base in plan["reference_roots"].items()}
            report["comparisons"][rel]["actual_aliases"] = alias_shapes(root / "raw" / rel)
        for path, digest in plan["pins"].items():
            assert sha(path) == digest, path
        report["providers_after_frontend"] = checked_providers(sys.modules, plan["pins"])
        assert not denied.intersection(sys.modules)
        report["complete"] = True
    except BaseException as exc:
        report.update(error_type=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, oldalarm)
        for owner, attr, value in reversed(changed):
            setattr(owner, attr, value)
        report["inspection_patches_restored"] = all(getattr(owner, attr) is value for owner, attr, value in changed)
        report["alarm_handler_restored"] = signal.getsignal(signal.SIGALRM) is oldalarm
        for owner, attr, original, was_own in reversed(tracer_changed):
            if was_own:
                setattr(owner, attr, original)
            else:
                delattr(owner, attr)
        report["tracer_restored"] = all(getattr(owner, attr) is value for owner, attr, value, _ in tracer_changed)
        for owner, attr, value in reversed(import_changed):
            setattr(owner, attr, value)
        report["import_time_patches_restored"] = all(getattr(owner, attr) is value for owner, attr, value in import_changed)
        try:
            report["providers_at_exit"] = checked_providers(sys.modules, plan["pins"])
        except BaseException as exc:
            report["provider_exit_error"] = type(exc).__name__ + ": " + str(exc)
            report["complete"] = False
        report["partial_output_manifest"] = output_manifest(root / "raw")
        audit_enabled[0] = False
        sys.path[:] = oldpath
        sys.meta_path[:] = oldmeta
        report["path_restored"] = sys.path == oldpath
        report["finders_restored"] = sys.meta_path == oldmeta
        report["audit_disabled_at_exit"] = not audit_enabled[0]
        os.chdir(oldcwd)
        if oldcache is None:
            os.environ.pop("MYPY_CACHE_DIR", None)
        else:
            os.environ["MYPY_CACHE_DIR"] = oldcache
        report["cwd_restored"] = Path.cwd() == oldcwd
        report["cache_environment_restored"] = os.environ.get("MYPY_CACHE_DIR") == oldcache
        (root / "result.json").write_text(json.dumps(report, indent=2) + "\n")

if __name__ == "__main__":
    main()
