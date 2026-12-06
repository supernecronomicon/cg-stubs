"""Finite extra-cohort RopConfig and pure path-helper observations."""
import hashlib
import importlib
import json
from pathlib import Path
import resource
import signal
import sys
from types import FunctionType, ModuleType

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

class Deadline(BaseException):
    pass


def expired(signum, frame):
    raise Deadline("90-second selected-observation deadline")


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {"complete": False, "rows": [], "newly_typed": 0,
          "existing_signature_improvements": 0, "property_annotation_improvements": 0,
          "full_public_denominator_known": False, "original_loaded_owner_cohort_changed": False,
          "exercise_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
scene_before = None


def scene_snapshot():
    return {"hip_path": hou.hipFile.path(), "hip_dirty": hou.hipFile.hasUnsavedChanges(),
            "child_paths": {root: [c.path() for c in node.children()] if (node := hou.node(root)) else None
                            for root in ("/obj", "/tasks")}}


try:
    import hou
    import pdg
    assert hou.applicationVersion() == (22, 0, 508)
    result["runtime_version"] = hou.applicationVersionString()
    scene_before = scene_snapshot()
    result["affinity"] = sorted(__import__("os").sched_getaffinity(0))
    assert result["affinity"] == [2, 3]
    sources = {
        "pdg.hda.ropconfig": ("pdg/hda/ropconfig.py", "6a0e1a9b4ff6c191c2a4723763a681ed55f7cb6271d67b2880e9ee7a842d9a2e"),
        "pdg.parms": ("pdg/parms.py", "6980cc4fb1c2aa9d2ac9c3180e59c93e5921c147397842a0fe5b7cb7aa26a946")}
    result["required_parent_loaded"] = "pdg" in sys.modules
    assert result["required_parent_loaded"]
    before_modules = set(sys.modules)
    modules = {}
    result["providers"] = {}
    for name, (relative, expected) in sources.items():
        path = Path("/opt/hfs22.0.508/houdini/python3.13libs") / relative
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
        module = importlib.import_module(name)
        namespace = ModuleType.__dict__["__dict__"].__get__(module)
        assert Path(namespace["__file__"]).resolve() == path
        modules[name] = namespace
        result["providers"][name] = {"relative_source": relative, "sha256": expected}
    result["new_modules"] = sorted(set(sys.modules) - before_modules)
    assert not set(result["new_modules"]) & {"pdg.hda.ropwrapper", "pdg.hda.savehda", "pdg.types.schedulers.prtractor"}
    cls = modules["pdg.hda.ropconfig"]["RopConfig"]
    assert type(cls) is type and cls.__module__ == "pdg.hda.ropconfig"
    constructor = type.__getattribute__(cls, "__dict__")["__init__"]
    owners = {"pdg.hda.ropconfig.RopConfig.__init__": constructor}
    parms = modules["pdg.parms"]
    owners.update({"pdg.parms." + name: parms[name] for name in
                   ("getBaseOutputDir", "pathHasExtension", "appendPathExtension")})
    for identity, function in owners.items():
        assert type(function) is FunctionType
        module_name = identity.rsplit(".", 1)[0]
        if ".RopConfig" in module_name:
            module_name = module_name.removesuffix(".RopConfig")
        assert function.__module__ == module_name
        expected_path = Path("/opt/hfs22.0.508/houdini/python3.13libs") / sources[module_name][0]
        assert Path(function.__code__.co_filename).resolve() == expected_path
    shared_before = {name: tuple(value) for name, value in type.__getattribute__(cls, "__dict__").items()
                     if type(value) is list}
    config = cls("/not-created-output", None, "1.0", {
        "assetname": "bounded_asset", "assetlabel": "Bounded Asset", "assetfile": "bounded.hda",
        "roptype": "geometry", "ropname": "bounded_rop"})
    actual = {name: getattr(config, name) for name in
              ("asset_name", "asset_label", "asset_file", "asset_version", "asset_category",
               "rop_name", "fetch_batch", "dive_toggle", "section_overrides", "extra_nodes", "expand")}
    expected = {"asset_name": "bounded_asset", "asset_label": "Bounded Asset",
                "asset_file": "/not-created-output/bounded.hda", "asset_version": "1.0",
                "asset_category": "Render", "rop_name": "bounded_rop", "fetch_batch": False,
                "dive_toggle": None, "section_overrides": {}, "extra_nodes": [], "expand": True}
    constructor_row = {"identity": "pdg.hda.ropconfig.RopConfig.__init__", "passed": False,
                       "readbacks": actual, "expected_readbacks": expected,
                       "folders": config.folders,
                       "scope": "Minimal literal required fields; no sectionoverrides or filesystem branch"}
    result["rows"].append(constructor_row)
    assert actual == expected
    assert config.folders == [("rop", "bounded_rop"), ("fetch", "ROP Fetch"),
                               ("scripts", "Scripts"), ("manual", "Manual Render"), ("schedulers", "Schedulers")]
    assert config.rop_parms["scripts"] is cls.RopScript
    assert config.rop_parms["manual"] is cls.RopManual
    constructor_row["shared_lists_preserved"] = {
        name: tuple(value) for name, value in type.__getattribute__(cls, "__dict__").items()
        if type(value) is list} == shared_before
    assert constructor_row["shared_lists_preserved"]
    constructor_row["passed"] = True
    cases = {
        "getBaseOutputDir": [((), "__PDG_DIR__/output")],
        "pathHasExtension": [(("render.exr",), True), (("render",), False), ((".hidden",), False)],
        "appendPathExtension": [(("render", "exr"), "render.exr"), (("render", ".exr"), "render..exr")]}
    for name, selected in cases.items():
        observations = []
        row = {"identity": "pdg.parms." + name, "passed": False, "observations": observations}
        result["rows"].append(row)
        for args, expected in selected:
            actual = parms[name](*args)
            observations.append({"args": args, "result": actual, "result_type": type(actual).__name__,
                                 "expected": expected, "expected_type": type(expected).__name__})
            assert actual == expected and type(actual) is type(expected)
        row["passed"] = True
    assert len(result["rows"]) == 4
    result["complete"] = True
except BaseException as error:
    result["fatal_type"] = type(error).__name__
finally:
    signal.alarm(0)
    if scene_before is not None:
        result["scene_snapshot_preserved"] = scene_snapshot() == scene_before
        result["complete"] = result["complete"] and result["scene_snapshot_preserved"]
    result["scene_preservation_limit"] = "Hip path/dirty flag and /obj,/tasks immediate child paths; not a full scene-content digest"
    (output / "native.json").write_text(json.dumps(result, indent=2) + "\n")
