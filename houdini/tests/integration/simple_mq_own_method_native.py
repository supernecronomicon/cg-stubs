"""Supplemental stored-member discovery; no selected MQ method is invoked."""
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
from static_loaded_surface import InventoryLimit, class_namespace, function_metadata
from prototype import capture_surface as helpers

EXPECTED = {'MQError': {'__init__': {'code_first_line': 129, 'qualified_name': 'MQError.__init__'}, '__repr__': {'code_first_line': 139, 'qualified_name': 'MQError.__repr__'}, '__str__': {'code_first_line': 133, 'qualified_name': 'MQError.__str__'}}, 'MQInfo': {'__init__': {'code_first_line': 63, 'qualified_name': 'MQInfo.__init__'}, '__str__': {'code_first_line': 102, 'qualified_name': 'MQInfo.__str__'}, 'hasMQConnectTimeExpired': {'code_first_line': 113, 'qualified_name': 'MQInfo.hasMQConnectTimeExpired'}, 'isRunning': {'code_first_line': 121, 'qualified_name': 'MQInfo.isRunning'}, 'resetState': {'code_first_line': 86, 'qualified_name': 'MQInfo.resetState'}, 'startMQConnectTime': {'code_first_line': 107, 'qualified_name': 'MQInfo.startMQConnectTime'}}, 'MQUtility': {'createLocalMQCommand': {'code_first_line': 249, 'qualified_name': 'MQUtility.createLocalMQCommand'}, 'isWindows': {'code_first_line': 242, 'qualified_name': 'MQUtility.isWindows'}, 'killLocalMQ': {'code_first_line': 205, 'qualified_name': 'MQUtility.killLocalMQ'}, 'setMQServerAddress': {'code_first_line': 176, 'qualified_name': 'MQUtility.setMQServerAddress'}, 'startLocalMQ': {'code_first_line': 183, 'qualified_name': 'MQUtility.startLocalMQ'}, 'stopMQRemotely': {'code_first_line': 215, 'qualified_name': 'MQUtility.stopMQRemotely'}}, 'SimpleMQSchedulerMixin': {'__init__': {'code_first_line': 275, 'qualified_name': 'SimpleMQSchedulerMixin.__init__'}, 'checkPollingClient': {'code_first_line': 556, 'qualified_name': 'SimpleMQSchedulerMixin.checkPollingClient'}, 'getPollingClient': {'code_first_line': 279, 'qualified_name': 'SimpleMQSchedulerMixin.getPollingClient'}, 'startPollingClient': {'code_first_line': 510, 'qualified_name': 'SimpleMQSchedulerMixin.startPollingClient'}, 'stopPollingClient': {'code_first_line': 523, 'qualified_name': 'SimpleMQSchedulerMixin.stopPollingClient'}}}


def expired(signum, frame):
    raise InventoryLimit('90-second own-member observation deadline')


signal.signal(signal.SIGALRM, expired)
output = Path(sys.argv[1])
result = {'complete': False, 'selected_owners': {}, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'native_method_usage_delta': 0,
          'target_method_invocations': 0, 'full_public_denominator_known': False,
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'import_default_TLS_initialization_disclosed': True,
          'import_default_constructor_usage_credit': 0}
root = before = contexts_before = None
try:
    signal.alarm(90)
    import hou
    import pdg
    assert hou.applicationVersion() == (22, 0, 508)
    assert hashlib.sha256(Path(helpers.__file__).read_bytes()).hexdigest() == 'a99d523f0506f8f1240be6da1e7e89a034176dbc63250acd6aa976960f333f55'
    assert hashlib.sha256(Path(__file__).with_name('static_loaded_surface.py').read_bytes()).hexdigest() == 'e042663e40f938b058ff6608c7d1d8c5ae02c146c997cf2456e54238b12ba6b8'
    result['affinity'] = sorted(os.sched_getaffinity(0))
    assert result['affinity'] == [2, 3]
    source = Path('/opt/hfs22.0.508/houdini/python3.13libs/pdg/utils/simple_mq.py')
    result['source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    assert result['source_sha256'] == '5ab03789d381f6cd2ed4d257917470dffa1bd0ce6d00a407368d74384fe04ed1'
    result['dependency_preflight'] = {name: name in sys.modules for name in ('pdg', 'pdg.job.callbackserver', 'pdgutils', '_pdgutils')}
    assert all(result['dependency_preflight'].values())
    result['module_loaded_before'] = 'pdg.utils.simple_mq' in sys.modules
    assert not result['module_loaded_before']
    root = hou.node('/')
    assert root is not None
    before = tuple(root.children())
    contexts_before = tuple(pdg.GraphContext.names())
    result['hip_dirty_before'] = hou.hipFile.hasUnsavedChanges()
    module_before = set(sys.modules)
    module = importlib.import_module('pdg.utils.simple_mq')
    stored = ModuleType.__dict__['__dict__'].__get__(module)
    result['new_modules'] = sorted(set(sys.modules) - module_before)
    assert result['new_modules'] == ['pdg.utils.simple_mq']
    assert Path(stored['__file__']).resolve() == source
    assert len(EXPECTED) == 4 and sum(map(len, EXPECTED.values())) == 20
    bindings = helpers.BindingIndex()
    result['class_providers'] = {}
    for class_name, members in EXPECTED.items():
        own = class_namespace(stored[class_name])
        result['class_providers'][class_name] = own.get('__module__')
        assert result['class_providers'][class_name] == 'pdg.utils.simple_mq'
        for member_name, expected in members.items():
            identity = 'pdg.utils.simple_mq.' + class_name + '.' + member_name
            raw = own.get(member_name)
            record = {'descriptor_kind': type(raw).__name__, 'present_in_own_dictionary': member_name in own}
            result['selected_owners'][identity] = record
            fn = staticmethod.__dict__['__func__'].__get__(raw) if type(raw) is staticmethod else raw
            assert type(fn) is FunctionType
            metadata = function_metadata(fn)
            record.update(metadata, canonical_binding=bindings.canonical(identity, fn))
            code = metadata['function_code']
            record['code_location_matches_expected'] = (Path(code['co_filename']).resolve() == source and code['co_firstlineno'] == expected['code_first_line'] and code['co_qualname'] == expected['qualified_name'])
            assert record['code_location_matches_expected']
    assert len(result['selected_owners']) == 20
    result['in_child_function_instance_groups'] = len({r['canonical_binding'] for r in result['selected_owners'].values()})
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    try:
        result['root_children_preserved'] = root is not None and before is not None and tuple(root.children()) == before
        result['contexts_preserved'] = contexts_before is not None and tuple(pdg.GraphContext.names()) == contexts_before
        result['hip_dirty_after'] = hou.hipFile.hasUnsavedChanges() if 'hou' in globals() else None
    except BaseException as error:
        result['preservation_check_error_type'] = type(error).__name__
        result['complete'] = False
    result['complete'] = result['complete'] and result.get('root_children_preserved', False) and result.get('contexts_preserved', False)
    result['limits'] = 'Twenty own-dictionary Python function records in four explicit classes only; selected methods/constructors, scheduler jobs, subprocesses, polling clients and MQ services are not invoked. Import initializes one TLS default with zero constructor/usage credit. Function groups are within this child only; no code-location identity merge. Partial root-child/context preservation is not full scene proof. Full public unique denominator unknown; three representation contracts retain prior annotation/index dispositions.'
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
