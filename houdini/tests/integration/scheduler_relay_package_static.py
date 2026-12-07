"""Package the fixed current PDG source context and reused processed compiled artifact."""
from pathlib import Path
import builtins, shutil, hashlib, importlib.abc, importlib.machinery, json, os, signal, sys, traceback

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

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

def require_relay_export(text):
    import ast
    relay=[]
    for node in ast.parse(text).body:
        if isinstance(node,ast.ImportFrom):
            for alias in node.names:
                if alias.name=='PDGNetMQRelay' or alias.asname=='PDGNetMQRelay':
                    relay.append((node.module,node.level,alias.name,alias.asname))
        elif isinstance(node,ast.Import):
            for alias in node.names:
                if (alias.asname or alias.name.split('.')[0])=='PDGNetMQRelay':
                    relay.append((None,0,alias.name,alias.asname))
    assert relay==[('pdgutils',0,'PDGNetMQRelay','PDGNetMQRelay')],relay
    return True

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
    oldhfs=os.environ.get("HFS")
    catalog_cache=None
    changed = []
    import_changed = []
    tracer_changed = []
    oldpath, oldmeta = sys.path[:], sys.meta_path[:]
    package_restore = []
    audit_enabled = [True]
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    oldalarm = signal.getsignal(signal.SIGALRM)
    try:
        for path, digest in plan["pins"].items():
            assert sha(path) == digest, path
        assert len(plan["selected_files"])==59 and len(plan["raw_sources"])==59 and len(plan["staged_sources"])==59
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
        stage = root / "stage"
        def audit(event, args):
            if audit_enabled[0] and event == "exec":
                source_name = args[0].co_filename
                synthetic = source_name.startswith("<") and source_name.endswith(">")
                filename = None if synthetic else os.path.realpath(source_name)
                if filename is not None and any(filename.startswith(prefix + os.sep) for prefix in (str(root), plan["SDK_root"])):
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
        def deadline(signum,frame):
            raise CooperativeDeadline('Bounded source packaging deadline')
        signal.signal(signal.SIGALRM,deadline)
        signal.alarm(150)
        os.environ['HFS']=plan['SDK_root']
        catalog_cache=generator.stub_modules.cache_info()
        assert catalog_cache.currsize==0
        catalog=generator.stub_modules()
        assert catalog==plan['implicit_import_module_catalog']['names']
        assert hashlib.sha256(json.dumps(catalog,separators=(',',':')).encode()).hexdigest()==plan['implicit_import_module_catalog']['sha256']
        report['implicit_import_module_catalog']=plan['implicit_import_module_catalog']
        for attr in ('runtime_class','constructor_signatures'):
            changed.append((generator,attr,getattr(generator,attr)));setattr(generator,attr,forbidden)
        package_restore.append((generator,'STUBS_DIR',generator.STUBS_DIR))
        report['passes']=[]
        def manifest(directory):
            return {str(p.relative_to(directory)):sha(p) for p in directory.rglob('*') if p.is_file()}
        for ordinal in (1,2):
            work=root/('pass'+str(ordinal));work.mkdir();raw=work/'raw';raw.mkdir();staging=work/'staging';staging.mkdir();output=work/'stubs';output.mkdir()
            record={'ordinal':ordinal,'phase':'copying','output':str(output)};report['passes'].append(record)
            for group,destination in (('raw_sources',raw),('staged_sources',staging)):
                for rel,value in plan[group].items():
                    target=destination/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(value['path'],target);assert sha(target)==value['sha256']
            generator.STUBS_DIR=output
            assert output.resolve().is_relative_to(root.resolve()) and not list(output.iterdir())
            actual_reexports=generator.add_reexports;deferred=[]
            def defer_reexports(argument):
                assert argument==staging;deferred.append(str(argument))
            generator.add_reexports=defer_reexports
            record['phase']='source_cleanup'
            try:generator.package_stubs(raw,[],staging)
            finally:generator.add_reexports=actual_reexports
            record['deferred_export_calls']=len(deferred);record['source_cleanup_files']=manifest(output);assert len(deferred)==1
            compiled=output/'_pdg-stubs';compiled.mkdir();shutil.copyfile(plan['compiled_artifact']['path'],compiled/'__init__.pyi');(compiled/'py.typed').touch()
            assert sha(compiled/'__init__.pyi')==plan['compiled_artifact']['sha256']
            record['phase']='full_context_exports';record['export_calls']=1
            generator.add_reexports(staging)
            record['files']=manifest(output)
            assert set(record['files'])==set(plan['expected_output_files']) and len(record['files'])==62
            record['relay_aliases']={}
            for rel in ('utils/mq.pyi','utils/simple_mq.pyi','types/schedulers/tbdeadline.pyi'):
                path=output/'pdg-stubs'/rel;record['relay_aliases'][rel]=alias_shapes(path)
            # Retain all imports before evaluating the three explicit export contracts.
            record['relay_exports_accepted']={rel:require_relay_export((output/'pdg-stubs'/rel).read_text()) for rel in record['relay_aliases']}
            import ast
            record['preserved_pdg_class_exports']={}
            record['polling_dependency_checks']={}
            for module,selected,owner in [('mq',['CookError','Dictionary','ServiceManager','serviceState'],'MQSchedulerMixin'),('simple_mq',['CookError','ServiceManager','serviceState'],'SimpleMQSchedulerMixin')]:
                text=(output/'pdg-stubs/utils'/(module+'.pyi')).read_text();tree=ast.parse(text)
                aliases=[a.name for n in tree.body if isinstance(n,ast.ImportFrom) and n.module=='pdg' for a in n.names if a.asname==a.name and a.name in selected]
                assert sorted(aliases)==sorted(selected)
                assert not any(isinstance(n,ast.ImportFrom) and any(a.name=='PDGNPollingClient' for a in n.names) for n in tree.body)
                cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==owner);getter=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='getPollingClient')
                assert ast.unparse(getter.returns)=='_pdgutils.PDGNPollingClient | None'
                record['preserved_pdg_class_exports'][module]=sorted(aliases)
                record['polling_dependency_checks'][module]={'false_public_class_import_absent':True,'qualified_canonical_return_retained':True}
            record['scheduler_private_relay_dependencies']={}
            for rel,owner in [('types/houdini/hqueue.pyi','HQueueScheduler'),('types/schedulers/local.pyi','LocalScheduler')]:
                tree=ast.parse((output/'pdg-stubs'/rel).read_text())
                assert [(a.name,a.asname) for n in tree.body if isinstance(n,ast.Import) for a in n.names if a.asname=='_mqrelay']==[('pdgutils.pdgnetmqrelay','_mqrelay')]
                assert not any(isinstance(n,ast.ImportFrom) and any(a.name=='PDGNetMQRelay' for a in n.names) for n in tree.body)
                cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==owner)
                field=next(n for n in cls.body if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='mqrelay')
                assert ast.unparse(field.annotation)=='_mqrelay.PDGNetMQRelay[CallbackServerAPI] | None'
                record['scheduler_private_relay_dependencies'][rel]={'false_public_class_import_absent':True,'canonical_generic_field_retained':True,'private_alias':True}
            record['phase']='complete'
        assert report['passes'][0]['files']==report['passes'][1]['files']
        assert generator.stub_modules()==catalog
        report['byte_reproducible']=True
        report['scope']='Two actual source-cleanup and full60-context export passes using reused processed compiled input; no frontend, SDK import, compiled cleanup or constructor invocation.'
        report['acceptance_limit']='Generation phases only; independent full declaration/import comparison still required. No source promotion or whole2165 package completion.'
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
        for owner, attr, value in reversed(package_restore):
            setattr(owner, attr, value)
        report["package_globals_restored"] = all(getattr(owner, attr) is value for owner, attr, value in package_restore)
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
        report["partial_package_manifest"] = output_manifest(root / "stubs")
        for record in report.get('passes',[]):
            output=Path(record['output'])
            record['actual_files_at_exit']={str(p.relative_to(output)):sha(p) for p in output.rglob('*') if p.is_file()}
        if oldhfs is None:os.environ.pop('HFS',None)
        else:os.environ['HFS']=oldhfs
        report['HFS_environment_restored']=os.environ.get('HFS')==oldhfs
        if catalog_cache is not None:
            generator.stub_modules.cache_clear()
            report['catalog_cache_restored']=generator.stub_modules.cache_info()==catalog_cache
        else:report['catalog_cache_restored']=True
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
        restoration_fields = ("HFS_environment_restored", "catalog_cache_restored", "package_globals_restored", "inspection_patches_restored",
                              "alarm_handler_restored", "tracer_restored", "import_time_patches_restored",
                              "path_restored", "finders_restored", "audit_disabled_at_exit",
                              "cwd_restored", "cache_environment_restored")
        report["complete"] = report["complete"] and all(report.get(k) is True for k in restoration_fields)
        (root / "result.json").write_text(json.dumps(report, indent=2) + "\n")

if __name__ == "__main__":
    main()
