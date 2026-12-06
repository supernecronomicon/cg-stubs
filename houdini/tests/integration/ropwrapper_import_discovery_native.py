"""Controlled import and stored owner metadata; no ROP-wrapper API usage credit."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback
from types import FunctionType, ModuleType

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
sys.path.insert(0, str(Path(__file__).parent))
from static_loaded_surface import InventoryLimit, class_namespace, collect, function_metadata
from prototype import capture_surface as helpers


def expired(signum, frame):
    raise InventoryLimit('90-second controlled import deadline')


signal.signal(signal.SIGALRM, expired)
output = Path(sys.argv[1])
result = {'complete': False, 'rows': [], 'newly_typed': 0,
          'existing_signature_improvements': 0, 'native_method_usage_delta': 0,
          'target_method_invocations': 0, 'full_public_denominator_known': False,
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
root = None
before = None
created = None
contexts_before = None
try:
    import hou
    import pdg
    assert hou.applicationVersion() == (22, 0, 508)
    result['affinity'] = sorted(os.sched_getaffinity(0))
    assert result['affinity'] == [2, 3]
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
    source = Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/hda/ropwrapper.py')
    result['source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    assert result['source_sha256'] == 'a0fbb306c6a6d5d68f4b517af394dc102feebcaf187fef0eb7d1cbbe0f28a61b'
    result['target_module_loaded_before'] = 'pdg.hda.ropwrapper' in sys.modules
    assert not result['target_module_loaded_before']
    root = hou.node('/tasks')
    assert root is not None and hou.node('/tasks/topnet1') is None
    before = tuple(root.children())
    result['children_before'] = [node.path() for node in before]
    result['hip_dirty_before'] = hou.hipFile.hasUnsavedChanges()
    contexts_before = tuple(pdg.GraphContext.names())
    signal.alarm(90)
    module = importlib.import_module('pdg.hda.ropwrapper')
    after = tuple(root.children())
    new = tuple(node for node in after if node not in before)
    result['new_child_paths'] = [node.path() for node in new]
    result['existing_children_preserved_after_import'] = all(node in after for node in before)
    assert len(new) == 1 and result['existing_children_preserved_after_import']
    created = new[0]
    result['created_node_type'] = created.type().name()
    assert result['created_node_type'] == 'topnet'
    namespace = ModuleType.__dict__['__dict__'].__get__(module)
    assert Path(namespace['__file__']).resolve() == source
    cls = namespace['RopWrapper']
    stored = class_namespace(cls)
    result['declared_root_matches_created_path'] = stored['RootTop'] == created.path()
    assert result['declared_root_matches_created_path']
    collect({'pdg.hda.ropwrapper': module}, helpers, result,
            max_namespaces=4, max_classes=8, max_members=128)
    result['selected_owners'] = {}
    for name in ('__init__', 'wrapRopsFile', 'wrapRopsJson'):
        raw = stored[name]
        fn = classmethod.__dict__['__func__'].__get__(raw) if type(raw) is classmethod else raw
        assert type(fn) is FunctionType
        metadata = function_metadata(fn)
        assert Path(metadata['function_code']['co_filename']).resolve() == source
        result['selected_owners']['pdg.hda.ropwrapper.RopWrapper.' + name] = metadata
    assert len(result['selected_owners']) == 3
    result['runtime_version'] = hou.applicationVersionString()
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    try:
        if created is None and root is not None and before is not None:
            current = tuple(root.children())
            delta = tuple(node for node in current if node not in before)
            result['cleanup_recovery_delta'] = [node.path() for node in delta]
            if (len(delta) == 1 and all(node in current for node in before)
                    and delta[0].type().name() == 'topnet'
                    and delta[0].path() == '/tasks/topnet1'):
                created = delta[0]
            elif delta:
                result['ambiguous_cleanup_delta'] = True
        if created is not None:
            created.destroy()
    except BaseException as error:
        result['cleanup_error_type'] = type(error).__name__
        result['complete'] = False
    try:
        result['exact_owned_node_cleaned'] = created is not None and root is not None and tuple(root.children()) == before
        result['contexts_preserved'] = contexts_before is not None and tuple(pdg.GraphContext.names()) == contexts_before
        result['hip_dirty_after'] = hou.hipFile.hasUnsavedChanges() if 'hou' in globals() else None
    except BaseException as error:
        result['preservation_check_error_type'] = type(error).__name__
        result['exact_owned_node_cleaned'] = False
        result['contexts_preserved'] = False
    result['limits'] = 'Normal import creates one owned TOP node; selected stored owner metadata only. No ROP-wrapper constructor/method, asset generation or cook invoked. Exact immediate children and context names checked, not full scene contents or dirty-flag restoration. Isolated child exits after observation; full public unique denominator remains unknown.'
    result['complete'] = result['complete'] and result['exact_owned_node_cleaned'] and result['contexts_preserved']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
