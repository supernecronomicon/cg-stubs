"""Observe owned event record getter tuples without starting callback services."""
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
import hou
import pdg.job.callbackserver as events

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
def expired(signum, frame):
    raise TimeoutError('Record getter observations exceeded 90 seconds')
def plain(value):
    if value is None or type(value) in (str, int, float, bool):
        return value
    if type(value) is bytes:
        return {'bytes_hex': value.hex()}
    if type(value) in (list, tuple):
        return {'kind': type(value).__name__, 'items': [plain(item) for item in value]}
    if type(value) is dict and all(type(key) is str for key in value):
        return {'dict': {key: plain(item) for key, item in value.items()}}
    raise TypeError('Input outside reviewed plain shapes')
classes = [
    (events.SuccessEvent, 'pdg.job.callbackserver.SuccessEvent', ['workitem_id', 'index', 'cook_duration', 'jobid'], [101, 102, 3.25, 'sample-4']),
    (events.CanceledEvent, 'pdg.job.callbackserver.CanceledEvent', ['workitem_id', 'index', 'jobid'], [101, 102, 'sample-3']),
    (events.FailedEvent, 'pdg.job.callbackserver.FailedEvent', ['workitem_id', 'index', 'jobid'], [101, 102, 'sample-3']),
    (events.KeepaliveEvent, 'pdg.job.callbackserver.KeepaliveEvent', ['workitem_id', 'jobid'], [101, 'sample-2']),
    (events.StartCookEvent, 'pdg.job.callbackserver.StartCookEvent', ['workitem_id', 'index', 'jobid'], [101, 102, 'sample-3']),
    (events.SharedServerStartedEvent, 'pdg.job.callbackserver.SharedServerStartedEvent', ['info', 'jobid'], [{'key': 'sample-10'}, 'sample-2']),
    (events.IsWorkItemReadyEvent, 'pdg.job.callbackserver.IsWorkItemReadyEvent', ['workitem_id', 'index'], [101, 102]),
    (events.AddSubItemBatchEvent, 'pdg.job.callbackserver.AddSubItemBatchEvent', ['workitem_id'], [101]),
    (events.ReleaseJobSlotsEvent, 'pdg.job.callbackserver.ReleaseJobSlotsEvent', ['workitem_id', 'jobid'], [101, 'sample-2']),
    (events.AcquireJobSlotsEvent, 'pdg.job.callbackserver.AcquireJobSlotsEvent', ['workitem_id', 'jobid'], [101, 'sample-2']),
    (events.GetWorkItemJSONEvent, 'pdg.job.callbackserver.GetWorkItemJSONEvent', ['workitem_id', 'index'], [101, 102]),
    (events.ResultDataEvent, 'pdg.job.callbackserver.ResultDataEvent', ['workitem_id', 'index', 'result_data', 'result_data_tag', 'hash_code', 'jobid'], [101, 102, b'blob-3', 'sample-4', 105, 'sample-6']),
    (events.ResultDataArrayEvent, 'pdg.job.callbackserver.ResultDataArrayEvent', ['workitem_id', 'index', 'result_data_array', 'result_data_tag', 'hash_code_array', 'jobid'], [101, 102, [b'blob-30'], ['sample-40'], [150], 'sample-6']),
    (events.WriteAttrEvent, 'pdg.job.callbackserver.WriteAttrEvent', ['workitem_id', 'attr_name', 'value', 'jobid'], [101, 'sample-2', ['sample-30'], 'sample-4']),
    (events.SetStringAttribArrayEvent, 'pdg.job.callbackserver.SetStringAttribArrayEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', ['sample-40'], 'sample-5']),
    (events.SetIntAttribArrayEvent, 'pdg.job.callbackserver.SetIntAttribArrayEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', [140], 'sample-5']),
    (events.SetFloatAttribArrayEvent, 'pdg.job.callbackserver.SetFloatAttribArrayEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', [40.25], 'sample-5']),
    (events.SetFileAttribArrayEvent, 'pdg.job.callbackserver.SetFileAttribArrayEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', [['sample-400']], 'sample-5']),
    (events.SetDictAttribArrayEvent, 'pdg.job.callbackserver.SetDictAttribArrayEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', ['sample-40'], 'sample-5']),
    (events.SetStringAttribEvent, 'pdg.job.callbackserver.SetStringAttribEvent', ['workitem_id', 'index', 'attr_name', 'attr_index', 'value', 'jobid'], [101, 102, 'sample-3', 'sample-4', 105, 'sample-6']),
    (events.SetIntAttribEvent, 'pdg.job.callbackserver.SetIntAttribEvent', ['workitem_id', 'index', 'attr_name', 'attr_index', 'value', 'jobid'], [101, 102, 'sample-3', 104, 105, 'sample-6']),
    (events.SetFloatAttribEvent, 'pdg.job.callbackserver.SetFloatAttribEvent', ['workitem_id', 'index', 'attr_name', 'attr_index', 'value', 'jobid'], [101, 102, 'sample-3', 4.25, 105, 'sample-6']),
    (events.SetFileAttribEvent, 'pdg.job.callbackserver.SetFileAttribEvent', ['workitem_id', 'index', 'attr_name', 'attr_index', 'value', 'jobid'], [101, 102, 'sample-3', ['sample-40'], 105, 'sample-6']),
    (events.SetDictAttribEvent, 'pdg.job.callbackserver.SetDictAttribEvent', ['workitem_id', 'index', 'attr_name', 'attr_index', 'value', 'jobid'], [101, 102, 'sample-3', 'sample-4', 105, 'sample-6']),
    (events.SetPyObjectAttribEvent, 'pdg.job.callbackserver.SetPyObjectAttribEvent', ['workitem_id', 'index', 'attr_name', 'value', 'jobid'], [101, 102, 'sample-3', 'sample-4', 'sample-5']),
    (events.SetCustomStateEvent, 'pdg.job.callbackserver.SetCustomStateEvent', ['workitem_id', 'index', 'custom_state', 'jobid'], [101, 102, 'sample-3', 'sample-4']),
    (events.SetCookPercentEvent, 'pdg.job.callbackserver.SetCookPercentEvent', ['workitem_id', 'index', 'cook_percent', 'jobid'], [101, 102, 3.25, 'sample-4']),
    (events.AppendLogEvent, 'pdg.job.callbackserver.AppendLogEvent', ['workitem_id', 'index', 'log_data', 'log_type', 'jobid'], [101, 102, 'sample-3', 104, 'sample-5']),
    (events.InvalidateCacheEvent, 'pdg.job.callbackserver.InvalidateCacheEvent', ['workitem_id', 'index', 'jobid'], [101, 102, 'sample-3']),
    (events.WarningEvent, 'pdg.job.callbackserver.WarningEvent', ['workitem_id', 'message', 'jobid'], [101, 'sample-2', 'sample-3'])
]
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'newly_typed': 0}
scene = tuple(hou.node('/obj').children())
try:
    assert hou.applicationVersion() == (22, 0, 508)
    for cls, public, fields, values in classes:
        row = {'historical_identity': public + '.__getnewargs__', 'gate_passed': False}
        result['methods'].append(row)
        try:
            before = plain(values)
            value = cls(*values)
            row['constructed_exact_type'] = type(value) is cls
            row['field_order_matches'] = tuple(cls._fields) == tuple(fields)
            observed = value.__getnewargs__()
            row['plain_tuple_return'] = type(observed) is tuple
            row['field_identities_preserved'] = len(observed) == len(values) and all(item is original and item is value[index] for index, (item, original) in enumerate(zip(observed, values)))
            row['owned_values_preserved'] = plain(values) == before and plain(list(value)) == before
            row['field_names'] = fields
            row['returned'] = plain(observed)
            row['gate_passed'] = all(row[key] for key in ('constructed_exact_type', 'field_order_matches', 'plain_tuple_return', 'field_identities_preserved', 'owned_values_preserved'))
        except TimeoutError:
            raise
        except Exception as error:
            row['failure_type'] = type(error).__name__
    result['complete'] = len(result['methods']) == 30
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['scene_preserved'] = tuple(hou.node('/obj').children()) == scene
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    result['target_invocation_gates_total'] = 30
    result['complete'] = result['complete'] and result['scene_preserved']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
