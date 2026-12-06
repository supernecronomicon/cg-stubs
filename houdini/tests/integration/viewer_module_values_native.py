"""Read owned viewer module values without registration or interactive UI."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
import uuid
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg

def expired(signum, frame):
    raise TimeoutError("Owned HDA module exercise exceeded90seconds")
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
result = {"complete": False, "runtime_version": hou.applicationVersionString(), "exercise_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "observations": [], "newly_typed": 0}
parent = hou.node("/obj")
before = tuple(parent.children())
files = tuple(sorted(hou.hda.loadedFiles()))
contexts = tuple(sorted(pdg.GraphContext.names()))
name = "typing_viewer_module_" + uuid.uuid4().hex
asset_file = out / (name + ".hda")
node = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert not asset_file.exists()
    node = parent.createNode("subnet", name)
    node = node.createDigitalAsset(name=name, hda_file_name=str(asset_file), create_backup=False)
    definition = node.type().definition()
    assert definition is not None and definition.libraryFilePath() == str(asset_file)
    code = "class ProbeValue: pass\nnumber = 17\ntext = 'checked'\npayload = {'answer': 23}\ncustom = ProbeValue()\ndef answer(): return 29\n"
    result['ui_available'] = hou.isUIAvailable()
    assert not result['ui_available']
    for section, accessor, module_type in [
        ('ViewerStateModule', 'hdaViewerStateModule', hou.HDAViewerStateModule),
        ('ViewerHandleModule', 'hdaViewerHandleModule', hou.HDAViewerHandleModule),
    ]:
        definition.addSection(section, code)
        module = getattr(node, accessor)()
        assert isinstance(module, module_type)
        result['observations'].append({'section': section, 'module_type': type(module).__name__})
        assert type(module.number) is int and module.number == 17
        assert module.__getattr__('number') == module.number
        assert type(module.text) is str and module.text.upper() == 'CHECKED'
        payload = module.payload
        assert type(payload) is dict and payload == {'answer': 23}
        assert payload is module.__getattr__('payload')
        custom = module.custom
        assert type(custom).__name__ == 'ProbeValue' and custom is module.__getattr__('custom')
        function = module.answer
        assert callable(function) and function() == 29
        reference = getattr(node.type(), accessor)()
        assert isinstance(reference, module_type) and reference.number == 17
        try:
            module.__getattr__('typing_missing_member')
        except AttributeError:
            missing = 'AttributeError'
        else:
            raise AssertionError(section + ' missing member accepted')
        result['observations'][-1].update(integer=module.number, text=module.text, dictionary=payload, custom_identity=True, callable_result=function(), node_and_type_accessors=True, missing_exception=missing)
    result['section_sha256'] = hashlib.sha256(code.encode()).hexdigest()
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    result['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    if node is not None:
        node.destroy()
    if str(asset_file) in hou.hda.loadedFiles():
        hou.hda.uninstallFile(str(asset_file), change_oplibraries_file=False)
    signal.alarm(0)
    result['cleanup_preserved_scene'] = tuple(parent.children()) == before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    result['cleanup_preserved_loaded_files'] = tuple(sorted(hou.hda.loadedFiles())) == files
    result['owned_file_exists'] = asset_file.is_file()
    result['complete'] = result['complete'] and all(result[k] for k in ('cleanup_preserved_scene','cleanup_preserved_contexts','cleanup_preserved_loaded_files'))
    (out / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
