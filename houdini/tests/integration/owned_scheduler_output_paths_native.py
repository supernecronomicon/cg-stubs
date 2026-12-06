"""Finite absolute output-path helper cases with a real owned scheduler."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import tempfile
from types import ModuleType
import uuid

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

class Deadline(BaseException):
    pass


def expired(signum, frame):
    raise Deadline("90-second owned-output-path deadline")


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
r = {"complete": False, "observations": [], "newly_typed": 0,
     "existing_signature_improvements": 0, "property_annotation_improvements": 0,
     "full_public_denominator_known": False,
     "exercise_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
network = scheduler = None
parent = None
before_children = before_contexts = None
temporary_path = None
try:
    import hou
    import pdg
    assert hou.applicationVersion() == (22, 0, 508)
    r["runtime_version"] = hou.applicationVersionString()
    r["affinity"] = sorted(os.sched_getaffinity(0))
    assert r["affinity"] == [2, 3]
    parent = hou.node("/obj")
    before_children = tuple(parent.children())
    before_contexts = tuple(sorted(pdg.GraphContext.names()))
    r["wrapper_source_fingerprints"] = {}
    assert hashlib.sha256(Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/callback.py').read_bytes()).hexdigest() == 'efc5876e1b2eea51e11cd22da356ce1f8f12ca20b870b73ed709d49350580f4d'
    r["wrapper_source_fingerprints"]['pdg/callback.py'] = 'efc5876e1b2eea51e11cd22da356ce1f8f12ca20b870b73ed709d49350580f4d'
    assert hashlib.sha256(Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/scheduler.py').read_bytes()).hexdigest() == '1e7a18b5d3e26ab1e1241915c0830f3f4db4f74acaff84f4f7ce1c2045a30566'
    r["wrapper_source_fingerprints"]['pdg/scheduler.py'] = '1e7a18b5d3e26ab1e1241915c0830f3f4db4f74acaff84f4f7ce1c2045a30566'
    expected_source = Path("/opt/hfs22.0.508/houdini/python3.13libs/pdg/parms.py")
    expected_hash = "6980cc4fb1c2aa9d2ac9c3180e59c93e5921c147397842a0fe5b7cb7aa26a946"
    assert hashlib.sha256(expected_source.read_bytes()).hexdigest() == expected_hash
    module = importlib.import_module("pdg.parms")
    namespace = ModuleType.__dict__["__dict__"].__get__(module)
    assert Path(namespace["__file__"]).resolve() == expected_source
    function = namespace["resolveOutputFilenameParm"]
    assert function.__module__ == "pdg.parms"
    assert Path(function.__code__.co_filename).resolve() == expected_source
    r["source_provider"] = {"relative_source": "pdg/parms.py", "sha256": expected_hash}
    network = parent.createNode("topnet", "typing_output_path_" + uuid.uuid4().hex)
    top = network.createNode("pythonscheduler", "owned_scheduler")
    scheduler = top.getPDGNode()
    wrapper_dict = object.__getattribute__(scheduler, "__dict__")
    backing = wrapper_dict.get("_cpp_object")
    r["scheduler_representation"] = {
        "type": type(scheduler).__module__ + "." + type(scheduler).__name__,
        "mro": [c.__module__ + "." + c.__name__ for c in type.__getattribute__(type(scheduler), "__mro__")],
        "is_PyScheduler": isinstance(scheduler, pdg.PyScheduler),
        "is_compiled_SchedulerBase": isinstance(scheduler, pdg.SchedulerBase),
        "backing_type": type(backing).__module__ + "." + type(backing).__name__,
        "backing_is_compiled_SchedulerBase": isinstance(backing, pdg.SchedulerBase)}
    assert r["scheduler_representation"]["is_PyScheduler"] and type(scheduler).__name__ == "PythonScheduler"
    assert r["scheduler_representation"]["backing_is_compiled_SchedulerBase"]
    context = network.getPDGGraphContext()
    assert context is not None
    r["scheduler_type"] = type(scheduler).__module__ + "." + type(scheduler).__name__
    r["callback_running_before"] = scheduler.isCallbackServerRunning()
    r["context_cooking_before"] = context.cooking
    assert not r["callback_running_before"] and not r["context_cooking_before"]
    with tempfile.TemporaryDirectory(prefix="owned-output-path-", dir=output) as temporary:
        temporary_path = Path(temporary).resolve()
        r["temporary_root"] = str(temporary_path)
        def localized_path(path, localizer=scheduler):
            localized = Path(localizer.localizePath(str(path)))
            row = {"input": str(path), "localized": str(localized),
                   "absolute": localized.is_absolute(),
                   "inside_owned_root": localized.is_absolute() and localized.resolve().is_relative_to(temporary_path)}
            r.setdefault("localization_preflights", []).append(row)
            assert row["absolute"] and row["inside_owned_root"]
            return localized
        destination = temporary_path / "missing" / "nested" / "image.exr"
        localized = localized_path(destination)
        assert not localized.parent.exists()
        row = {"case": "missing_parent", "representation": "Python wrapper", "passed": False}
        r["observations"].append(row)
        actual = function(str(destination), scheduler)
        row.update(returned=actual, parent_created=localized.parent.is_dir(), output_file_exists=localized.exists())
        assert actual == str(destination) and row["parent_created"] and not row["output_file_exists"]
        row["passed"] = True
        entries = sorted(str(p.relative_to(temporary_path)) for p in temporary_path.rglob("*"))
        row = {"case": "existing_parent", "representation": "compiled backing scheduler", "passed": False}
        r["observations"].append(row)
        assert localized_path(destination, backing) == localized
        actual = function(str(destination), backing)
        row.update(returned=actual, parent_preserved=localized.parent.is_dir(), output_file_exists=localized.exists(),
                   entries_preserved=entries == sorted(str(p.relative_to(temporary_path)) for p in temporary_path.rglob("*")))
        assert actual == str(destination) and row["parent_preserved"] and not row["output_file_exists"] and row["entries_preserved"]
        row["passed"] = True
        blocker = temporary_path / "blocker"
        blocker.write_bytes(b"owned blocker bytes")
        blocked = temporary_path / "blocker" / "nested" / "image.exr"
        localized_path(blocked)
        row = {"case": "file_as_parent", "passed": False, "raised_OSError": False}
        r["observations"].append(row)
        try:
            function(str(blocked), scheduler)
        except OSError as error:
            row.update(raised_OSError=True, error_type=type(error).__name__, errno=error.errno)
        row["blocker_preserved"] = blocker.is_file() and blocker.read_bytes() == b"owned blocker bytes"
        assert row["raised_OSError"] and row["blocker_preserved"]
        row["passed"] = True
        r["callback_running_after"] = scheduler.isCallbackServerRunning()
        r["context_cooking_after"] = context.cooking
        assert not r["callback_running_after"] and not r["context_cooking_after"]
    r["owned_paths_cleaned"] = not temporary_path.exists()
    assert r["owned_paths_cleaned"]
    r["submission_cook_server_APIs_invoked_by_exercise"] = False
    r["complete"] = True
except BaseException as error:
    r["fatal_type"] = type(error).__name__
finally:
    signal.alarm(0)
    if network is not None:
        try:
            network.destroy()
        except BaseException as error:
            r["cleanup_error_type"] = type(error).__name__
            r["complete"] = False
    if parent is not None and before_children is not None:
        r["immediate_obj_children_preserved"] = tuple(parent.children()) == before_children
        r["contexts_preserved"] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
        r["complete"] = r["complete"] and r["immediate_obj_children_preserved"] and r["contexts_preserved"]
    if temporary_path is not None:
        r["owned_paths_cleaned"] = not temporary_path.exists()
        r["complete"] = r["complete"] and r["owned_paths_cleaned"]
    r["limits"] = "Absolute localized owned paths only; no relative/token expansion, output-file creation or full scene-content/dirty-flag preservation proof. No universal job-activity trace; explicit API exclusions plus cooking/callback readbacks only."
    (output / "native.json").write_text(json.dumps(r, indent=2) + "\n")
