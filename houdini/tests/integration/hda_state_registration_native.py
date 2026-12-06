"""Register callbacks inside an owned asset PythonModule, then uninstall only its file."""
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
name = "typing_state_" + uuid.uuid4().hex
asset_file = out / (name + ".hda")
node = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert not asset_file.exists()
    node = parent.createNode("subnet", name)
    node = node.createDigitalAsset(name=name, hda_file_name=str(asset_file), create_backup=False)
    definition = node.type().definition()
    assert definition is not None and definition.libraryFilePath() == str(asset_file)
    code = """import hou
sentinel = object()
original_sentinel = sentinel
def first(): return 17
def second(): return 'checked'
def other(): return 23
hou.hda.setStateEventCallback(globals(), 'typing_state', 'first_event', first)
first_registry = __OnState
first_state_registry = __OnState['typing_state']
hou.hda.setStateEventCallback(globals(), 'typing_state', 'second_event', other)
hou.hda.setStateEventCallback(globals(), 'typing_other_state', 'first_event', first)
hou.hda.setStateEventCallback(globals(), 'typing_state', 'first_event', second)
"""
    definition.addSection("PythonModule", code)
    module = node.hdaModule()
    registry = module.__getattr__('__OnState')
    assert type(registry) is dict and registry is module.first_registry
    assert set(registry) == {'typing_state', 'typing_other_state'}
    state = registry['typing_state']
    assert state is module.first_state_registry and set(state) == {'first_event', 'second_event'}
    assert state['first_event'] is module.second
    assert state['second_event'] is module.other
    assert registry['typing_other_state']['first_event'] is module.first
    assert module.sentinel is module.original_sentinel
    assert state['first_event']() == 'checked'
    result['section_sha256'] = hashlib.sha256(code.encode()).hexdigest()
    result['implementation_sha256'] = hashlib.sha256(Path('/opt/hfs22.0.508/houdini/python3.13libs/houpythonportion/hda.py').read_bytes()).hexdigest()
    result['observations'] = [{'case': 'actual PythonModule globals registration', 'states': sorted(registry), 'events': sorted(state), 'registry_identity_preserved': True, 'state_registry_identity_preserved': True, 'replacement_callback_identity': True, 'other_event_identity': True, 'other_state_identity': True, 'ordinary_global_identity_preserved': True, 'direct_owned_callback_result': 'checked'}]
    result['limits'] = ['Registration storage only; direct invocation is not viewer event dispatch.', 'Malformed registries, event-specific callback arguments and arbitrary assets are not validated.']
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
