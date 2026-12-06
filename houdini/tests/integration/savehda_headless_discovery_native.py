"""Observe four stored PDG owners without constructing or calling any UI."""
import hashlib
import ast
import importlib
import importlib.machinery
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
from static_loaded_surface import InventoryLimit, class_namespace, function_metadata, stored_type_is


def expired(signum, frame):
    raise InventoryLimit('90-second headless import deadline')


signal.signal(signal.SIGALRM, expired)
output = Path(sys.argv[1])
result = {'complete': False, 'selected_owners': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'native_method_usage_delta': 0,
          'target_method_invocations': 0, 'full_public_denominator_known': False,
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
root = before = contexts_before = None
qt_core = qt_widgets = None
namespace = ModuleType.__dict__['__dict__'].__get__
sdk = Path('/opt/hfs22.0.508')
source = sdk / 'houdini/python3.13libs/pdg/hda/savehda.py'
pins = {
    'savehda': (source, '8a51a220481dc4a10a613eb0407f6f5f1cea1715103d5c82ad27ac7aada01dc6'),
    'hutil.Qt': (sdk / 'houdini/python3.13libs/hutil/Qt.py', 'f4472d6e037e26dee689f00e5c30cebe925433809274ac1b6739668d068bd078'),
    'PySide6': (sdk / 'python/lib/python3.13/site-packages-forced/PySide6/__init__.py', 'ea932da6e3141ef00af65ebd8d3a763022a8c6bec6ce9ce9c1396f8263198044'),
    'PySide6.QtCore': (sdk / 'python/lib/python3.13/site-packages-forced/PySide6/QtCore.abi3.so', 'fd87a8e802cf4c7be38af88230b704b90923a5f21b6b4657b19836bc6d891378'),
    'PySide6.QtWidgets': (sdk / 'python/lib/python3.13/site-packages-forced/PySide6/QtWidgets.abi3.so', '2b4e63f6a9baf8a1c008d1e34a463680e28d8ee87ae72d2483f4b207aa223ea1'),
    'shiboken6': (sdk / 'python/lib/python3.13/site-packages-forced/shiboken6/__init__.py', '3286cd2196e9f58d523fe6aa87164b03470103fa29879e80832257d1353c2d51'),
    'shiboken6.Shiboken': (sdk / 'python/lib/python3.13/site-packages-forced/shiboken6/Shiboken.abi3.so', 'd664ad559cc5382fef1f481b61ce0f5c3ee0e39d52490b727b54a34bb27b37e3'),
}
try:
    signal.alarm(90)
    import hou
    import pdg
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
    result['affinity'] = sorted(os.sched_getaffinity(0))
    assert result['affinity'] == [2, 3]
    result['pinned_sources'] = {}
    for name, (path, expected) in pins.items():
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected
        result['pinned_sources'][name] = {'path': str(path), 'sha256': actual}
    shim_tree = ast.parse(pins['hutil.Qt'][0].read_text())
    common = next(ast.literal_eval(node.value) for node in shim_tree.body
                  if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_common_members' for t in node.targets))
    attempted = tuple(common)
    assert len(attempted) == 16
    result['shim_attempted_submodules'] = list(attempted)
    sdk_packages = sdk / 'python/lib/python3.13/site-packages-forced'
    result['transitive_module_files_before'] = {}
    for name in attempted:
        path = sdk_packages / 'PySide6' / (name + '.abi3.so')
        result['transitive_module_files_before'][name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    result['target_module_loaded_before'] = 'pdg.hda.savehda' in sys.modules
    assert not result['target_module_loaded_before']
    result['shim_loaded_before'] = 'hutil.Qt' in sys.modules
    result['foreign_qt_bindings_loaded_before'] = sorted(name for name in sys.modules if name.split('.')[0] in ('PySide', 'PySide2', 'PyQt4', 'PyQt5', 'PyQt6'))
    assert not result['shim_loaded_before'] and not result['foreign_qt_bindings_loaded_before']
    result['custom_qt_site_config_loaded'] = 'QtSiteConfig' in sys.modules
    result['custom_qt_site_config_discoverable'] = importlib.machinery.PathFinder.find_spec('QtSiteConfig', sys.path) is not None
    assert not result['custom_qt_site_config_loaded'] and not result['custom_qt_site_config_discoverable']
    preferred = os.environ.get('HOUDINI_QT_PREFERRED_BINDING', '')
    assert preferred in ('', 'PySide6')
    result['preferred_binding_is_absent_or_pyside6'] = True
    root = hou.node('/')
    assert root is not None
    before = tuple(root.children())
    result['root_children_before'] = [node.path() for node in before]
    result['hip_dirty_before'] = hou.hipFile.hasUnsavedChanges()
    contexts_before = tuple(pdg.GraphContext.names())
    qt_core = importlib.import_module('PySide6.QtCore')
    qt_widgets = importlib.import_module('PySide6.QtWidgets')
    result['qt_application_absent_before_target_import'] = qt_core.QCoreApplication.instance() is None and qt_widgets.QApplication.instance() is None
    assert result['qt_application_absent_before_target_import']
    module = importlib.import_module('pdg.hda.savehda')
    result['actual_providers'] = {}
    for name in ('hutil.Qt', 'PySide6', 'PySide6.QtCore', 'PySide6.QtWidgets', 'shiboken6', 'shiboken6.Shiboken'):
        path = Path(namespace(sys.modules[name])['__file__']).resolve()
        assert path == pins[name][0]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pins[name][1]
        result['actual_providers'][name] = {'path': str(path), 'sha256': pins[name][1]}
    shim = namespace(sys.modules['hutil.Qt'])
    assert shim['__binding__'] == 'PySide6'
    result['qt_binding'] = shim['__binding__']
    result['foreign_qt_bindings_loaded_after'] = sorted(name for name in sys.modules if name.split('.')[0] in ('PySide', 'PySide2', 'PyQt4', 'PyQt5', 'PyQt6'))
    assert not result['foreign_qt_bindings_loaded_after']
    result['attempted_module_outcomes'] = {}
    for name in attempted:
        loaded = sys.modules.get('PySide6.' + name)
        if loaded is None:
            result['attempted_module_outcomes'][name] = {'status': 'not_loaded'}
            continue
        path = Path(namespace(loaded)['__file__']).resolve()
        assert path == sdk_packages / 'PySide6' / (name + '.abi3.so')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == result['transitive_module_files_before'][name]
        result['attempted_module_outcomes'][name] = {'status': 'loaded_from_sdk', 'path': str(path), 'sha256': digest}
    result['all_loaded_pyside_providers'] = {}
    result['non_file_provider_origins'] = {}
    for name, loaded in tuple(sys.modules.items()):
        if name.split('.')[0] not in ('PySide6', 'shiboken6') or not stored_type_is(loaded, ModuleType):
            continue
        raw = namespace(loaded).get('__file__')
        if raw is None:
            continue
        path = Path(raw).resolve()
        if not path.is_file():
            assert name in (
                'PySide6.support.feature', 'PySide6.support.signature',
                'PySide6.support.signature.mapping', 'PySide6.support.signature.errorhandler',
                'PySide6.support.signature.layout', 'PySide6.support.signature.lib',
                'PySide6.support.signature.parser', 'PySide6.support.signature.importhandler',
                'PySide6.support.signature.lib.enum_sig', 'PySide6.support.signature.lib.pyi_generator',
                'PySide6.support.signature.lib.tool')
            result['non_file_provider_origins'][name] = {'reported_origin': str(raw), 'status': 'not a file; provenance not established'}
            continue
        assert path.is_relative_to(sdk_packages / name.split('.')[0])
        result['all_loaded_pyside_providers'][name] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    assert namespace(shim['QtWidgets'])['QDialog'] is namespace(qt_widgets)['QDialog']
    stored = namespace(module)
    assert Path(stored['__file__']).resolve() == source
    cls = stored['QCreateSaveNodeDialog']
    bases = type.__dict__['__bases__'].__get__(cls)
    result['qdialog_base_identity_matches'] = len(bases) == 1 and bases[0] is namespace(qt_widgets)['QDialog']
    assert result['qdialog_base_identity_matches']
    own = class_namespace(cls)
    selected = [('QCreateSaveNodeDialog.' + name, own[name]) for name in ('__init__', 'createUI')]
    selected += [(name, stored[name]) for name in ('createSaveHDADialog', 'createSavePythonNodeDialog')]
    for name, raw in selected:
        assert type(raw) is FunctionType
        metadata = function_metadata(raw)
        assert Path(metadata['function_code']['co_filename']).resolve() == source
        result['selected_owners']['pdg.hda.savehda.' + name] = metadata
    assert len(result['selected_owners']) == 4
    result['runtime_version'] = hou.applicationVersionString()
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    # Import failures still need the discriminating binding/provider observation.
    # Keep this best-effort snapshot independent of report writing/readiness checks.
    result['final_binding_snapshot'] = {'providers': {}, 'provider_errors': {},
        'foreign_binding_names': sorted(name for name in sys.modules if name.split('.')[0] in ('PySide', 'PySide2', 'PyQt4', 'PyQt5', 'PyQt6'))}
    try:
        snapshot = result['final_binding_snapshot']
        for name, loaded in tuple(sys.modules.items()):
            if name.split('.')[0] not in ('PySide6', 'shiboken6') and name != 'hutil.Qt':
                continue
            try:
                if not stored_type_is(loaded, ModuleType):
                    snapshot['provider_errors'][name] = 'not a module instance'
                    continue
                data = namespace(loaded)
                raw = data.get('__file__')
                if raw is not None:
                    path = Path(raw).resolve()
                    snapshot['providers'][name] = ({'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} if path.is_file() else {'reported_origin': str(raw), 'status': 'not a file; provenance not established'})
                if name == 'hutil.Qt':
                    value = data.get('__binding__')
                    snapshot['shim_binding'] = value if type(value) is str else None
            except BaseException as error:
                snapshot['provider_errors'][name] = type(error).__name__
        snapshot['attempted_module_loaded'] = {name: 'PySide6.' + name in sys.modules for name in result.get('shim_attempted_submodules', ())}
    except BaseException as error:
        result['final_binding_snapshot_error_type'] = type(error).__name__
        result['complete'] = False
    try:
        result['qt_application_absent_after'] = qt_core is not None and qt_widgets is not None and qt_core.QCoreApplication.instance() is None and qt_widgets.QApplication.instance() is None
        result['root_children_preserved'] = root is not None and before is not None and tuple(root.children()) == before
        result['contexts_preserved'] = contexts_before is not None and tuple(pdg.GraphContext.names()) == contexts_before
        result['hip_dirty_after'] = hou.hipFile.hasUnsavedChanges() if 'hou' in globals() else None
    except BaseException as error:
        result['preservation_check_error_type'] = type(error).__name__
        result['complete'] = False
    result['complete'] = result['complete'] and all(result.get(k, False) for k in ('qt_application_absent_after', 'root_children_preserved', 'contexts_preserved'))
    result['limits'] = 'Stored metadata for four already annotated owners and QDialog base identity only. File-backed Qt providers verified against SDK roots; non-file support origins retained without provider provenance credit. No target owner, application/widget constructor, show/event loop, asset creation or UI renderer invoked. Root immediate children and context names are partial scene checks, not full content preservation. Native UI usage remains zero and full public unique denominator unknown.'
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
