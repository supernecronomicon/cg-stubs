"""Observe owned enum state only; never mutate an exported constant or load pickle data."""
import json
import hashlib
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import _pdg


def expired(signum, frame):
    raise TimeoutError('Enum state observations exceeded 90 seconds')


def plain(value):
    if value is None or type(value) in (str, int, bool, float):
        return {'kind': type(value).__name__, 'value': value}
    if type(value) is tuple and all(item is None or type(item) in (str, int, bool, float) for item in value):
        return {'kind': 'tuple', 'items': [plain(item) for item in value]}
    return {'kind': type(value).__module__ + '.' + type(value).__qualname__, 'supported_plain_shape': False}


classes = [
    (_pdg.EventType, 'All', 'pdg.EventType'),
    (_pdg.acceptResult, 'Accept', 'pdg.acceptResult'),
    (_pdg.argType, 'Automatic', 'pdg.argType'),
    (_pdg.attribCollisionStrategy, 'Error', 'pdg.attribCollisionStrategy'),
    (_pdg.attribCopyType, 'Append', 'pdg.attribCopyType'),
    (_pdg.attribErrorLevel, 'Error', 'pdg.attribErrorLevel'),
    (_pdg.attribFlag, 'All', 'pdg.attribFlag'),
    (_pdg.attribMatchType, 'Both', 'pdg.attribMatchType'),
    (_pdg.attribMergeType, 'AppendArray', 'pdg.attribMergeType'),
    (_pdg.attribOrigin, 'Cook', 'pdg.attribOrigin'),
    (_pdg.attribOverwrite, 'Always', 'pdg.attribOverwrite'),
    (_pdg.attribSaveType, 'Dynamic', 'pdg.attribSaveType'),
    (_pdg.attribType, 'Dict', 'pdg.attribType'),
    (_pdg.batchActivation, 'All', 'pdg.batchActivation'),
    (_pdg.cacheMode, 'AlwaysRead', 'pdg.cacheMode'),
    (_pdg.cacheResult, 'Hit', 'pdg.cacheResult'),
    (_pdg.cloneMode, 'Always', 'pdg.cloneMode'),
    (_pdg.cookType, 'Full', 'pdg.cookType'),
    (_pdg.dataType, 'Float', 'pdg.dataType'),
    (_pdg.debugLevelCache, 'Handler', 'pdg.debugLevelCache'),
    (_pdg.debugLevelExpression, 'Attributes', 'pdg.debugLevelExpression'),
    (_pdg.debugLevelNode, 'Callback', 'pdg.debugLevelNode'),
    (_pdg.debugLevelScheduler, 'Off', 'pdg.debugLevelScheduler'),
    (_pdg.debugLevelService, 'ClientDefer', 'pdg.debugLevelService'),
    (_pdg.debugLevelTransfer, 'All', 'pdg.debugLevelTransfer'),
    (_pdg.debugLevelTypeRegistration, 'Failure', 'pdg.debugLevelTypeRegistration'),
    (_pdg.debugLevelWorkItem, 'All', 'pdg.debugLevelWorkItem'),
    (_pdg.debugLogType, 'Cache', 'pdg.debugLogType'),
    (_pdg.dirtyHandlerType, 'Any', 'pdg.dirtyHandlerType'),
    (_pdg.fileTransferType, 'AssetDir', 'pdg.fileTransferType'),
    (_pdg.fileType, 'Expected', 'pdg.fileType'),
    (_pdg.generateWhen, 'AllUpstreamCooked', 'pdg.generateWhen'),
    (_pdg.generationType, 'Dynamic', 'pdg.generationType'),
    (_pdg.language, 'Cpp', 'pdg.language'),
    (_pdg.nodeStatType, 'FirstCookTime', 'pdg.nodeStatType'),
    (_pdg.nodeSubtype, 'FeedbackBegin', 'pdg.nodeSubtype'),
    (_pdg.nodeType, 'Mapper', 'pdg.nodeType'),
    (_pdg.pathMapMatchType, 'Contains', 'pdg.pathMapMatchType'),
    (_pdg.platform, 'Linux', 'pdg.platform'),
    (_pdg.portType, 'Input', 'pdg.portType'),
    (_pdg.regenerateReason, 'Always', 'pdg.regenerateReason'),
    (_pdg.regenerateResult, 'All', 'pdg.regenerateResult'),
    (_pdg.registeredType, 'Dependency', 'pdg.registeredType'),
    (_pdg.result, 'All', 'pdg.result'),
    (_pdg.scheduleResult, 'CookCanceled', 'pdg.scheduleResult'),
    (_pdg.serviceBlockCookType, 'Always', 'pdg.serviceBlockCookType'),
    (_pdg.serviceClientLogType, 'File', 'pdg.serviceClientLogType'),
    (_pdg.serviceOwner, 'Scheduler', 'pdg.serviceOwner'),
    (_pdg.serviceResetType, 'Off', 'pdg.serviceResetType'),
    (_pdg.serviceSchedulerType, 'Default', 'pdg.serviceSchedulerType'),
    (_pdg.serviceState, 'Running', 'pdg.serviceState'),
    (_pdg.tickResult, 'SchedulerBusy', 'pdg.tickResult'),
    (_pdg.transferResult, 'Cached', 'pdg.transferResult'),
    (_pdg.workItemCacheState, 'Clean', 'pdg.workItemCacheState'),
    (_pdg.workItemCookType, 'Automatic', 'pdg.workItemCookType'),
    (_pdg.workItemDataSource, 'JSONFile', 'pdg.workItemDataSource'),
    (_pdg.workItemDirtyType, 'Graph', 'pdg.workItemDirtyType'),
    (_pdg.workItemExecutionType, 'Cleanup', 'pdg.workItemExecutionType'),
    (_pdg.workItemLogType, 'Error', 'pdg.workItemLogType'),
    (_pdg.workItemReadyResult, 'WorkItemBlocked', 'pdg.workItemReadyResult'),
    (_pdg.workItemStatType, 'CookEndTime', 'pdg.workItemStatType'),
    (_pdg.workItemState, 'CookedCache', 'pdg.workItemState'),
    (_pdg.workItemType, 'Batch', 'pdg.workItemType')
]

expected_constant_names = {'EventType': ['All', 'CookComplete', 'CookError', 'CookStart', 'CookWarning', 'DirtyAll', 'DirtyStart', 'DirtyStop', 'Log', 'NodeClear', 'NodeConnect', 'NodeCooked', 'NodeCreate', 'NodeDisconnect', 'NodeFirstCook', 'NodeGenerated', 'NodeProgressUpdate', 'NodeRemove', 'NodeRename', 'NodeSetScheduler', 'Null', 'SchedulerAdded', 'SchedulerRemoved', 'ServiceClientChanged', 'ServiceClientStarted', 'ServiceManagerAll', 'ServiceStartBegin', 'ServiceStartEnd', 'UISelect', 'WorkItemAdd', 'WorkItemAddDep', 'WorkItemAddList', 'WorkItemAddParent', 'WorkItemAddStaticAncestor', 'WorkItemCookPercentUpdate', 'WorkItemFrame', 'WorkItemMerge', 'WorkItemOutputFiles', 'WorkItemPriority', 'WorkItemRemove', 'WorkItemRemoveDep', 'WorkItemRemoveList', 'WorkItemRemoveParent', 'WorkItemRemoveStaticAncestor', 'WorkItemResult', 'WorkItemSetDict', 'WorkItemSetFile', 'WorkItemSetFloat', 'WorkItemSetGeometry', 'WorkItemSetInt', 'WorkItemSetPyObject', 'WorkItemSetString', 'WorkItemStateChange'], 'acceptResult': ['Accept', 'Default', 'Reject'], 'argType': ['Automatic', 'Expression', 'Value'], 'attribCollisionStrategy': ['Error', 'Keep', 'Replace'], 'attribCopyType': ['Append', 'New', 'Overwrite', 'OverwriteType', 'Prepend', 'Update'], 'attribErrorLevel': ['Error', 'Quiet', 'Warn'], 'attribFlag': ['All', 'Bound', 'Dependent', 'EnvExport', 'InputFile', 'Internal', 'MemoryValue', 'NoCopy', 'NoDirty', 'NoFlags', 'Operator', 'ReadOnly', 'Timestamp', 'Transfer', 'Transient'], 'attribMatchType': ['Both', 'Plain', 'Prefix', 'Suffix'], 'attribMergeType': ['AppendArray', 'Average', 'FirstValue', 'Ignore', 'LastValue', 'Maximum', 'Median', 'Minimum', 'Mode', 'Sorted', 'SortedUnique', 'Sum', 'UniqueValues'], 'attribOrigin': ['Cook', 'Expected', 'Generate', 'GenerateExpected', 'Undefined'], 'attribOverwrite': ['Always', 'Match', 'Never'], 'attribSaveType': ['Dynamic', 'Flatten', 'Static'], 'attribType': ['Dict', 'File', 'Float', 'Geometry', 'Int', 'PyObject', 'String', 'Undefined'], 'batchActivation': ['All', 'Any', 'First', 'Fixed'], 'cacheMode': ['AlwaysRead', 'AlwaysWrite', 'Automatic', 'AutomaticIgnore'], 'cacheResult': ['Hit', 'Miss', 'Skip'], 'cloneMode': ['Always', 'Default', 'Never'], 'cookType': ['Full', 'GenerateFull', 'GenerateNode', 'GenerateStatic', 'Node', 'StaticDepsFull', 'StaticDepsGen', 'StaticDepsNode'], 'dataType': ['Float', 'Integer', 'Invalid', 'String'], 'debugLevelCache': ['Handler', 'Hit', 'Id', 'Miss', 'Off'], 'debugLevelExpression': ['Attributes', 'Off', 'TimeDependent'], 'debugLevelNode': ['Callback', 'Error', 'Off', 'Status', 'Warning'], 'debugLevelScheduler': ['Off', 'Scheduling', 'WorkItem'], 'debugLevelService': ['ClientDefer', 'ClientUsage', 'Job', 'Off', 'Startup'], 'debugLevelTransfer': ['All', 'Failure', 'Handler', 'Off', 'Success'], 'debugLevelTypeRegistration': ['Failure', 'Info', 'Off', 'Success'], 'debugLevelWorkItem': ['All', 'Off', 'Scheduled'], 'debugLogType': ['Cache', 'Expression', 'Node', 'Scheduler', 'Service', 'Transfer', 'TypeRegistration', 'WorkItem'], 'dirtyHandlerType': ['Any', 'Delete', 'Files'], 'fileTransferType': ['AssetDir', 'ScriptDir', 'TempDir', 'WorkingDir'], 'fileType': ['Expected', 'Generated', 'Runtime', 'RuntimeExpected'], 'generateWhen': ['AllUpstreamCooked', 'AllUpstreamGenerated', 'Automatic', 'EachUpstreamCooked'], 'generationType': ['Dynamic', 'DynamicGenerate', 'DynamicRegenerate', 'Regenerate', 'Static', 'StaticGenerate', 'StaticRegenerate'], 'language': ['Cpp', 'Python'], 'nodeStatType': ['FirstCookTime', 'FirstGenerateTime', 'LastCookTime', 'LastGenerateTime', 'TotalCookTime', 'TotalGenerateTime'], 'nodeSubtype': ['FeedbackBegin', 'FeedbackEnd', 'Normal'], 'nodeType': ['Mapper', 'Partitioner', 'Processor'], 'pathMapMatchType': ['Contains', 'Prefix', 'Suffix'], 'platform': ['Linux', 'Mac', 'Undefined', 'Windows'], 'portType': ['Input', 'Output', 'Parameter'], 'regenerateReason': ['Always', 'Dirty', 'DirtyInvalidate', 'Full', 'Propagate'], 'regenerateResult': ['All', 'Attributes', 'Never', 'Skip'], 'registeredType': ['Dependency', 'Node', 'Scheduler', 'Service', 'WorkItem'], 'result': ['All', 'Failure', 'Missing', 'Success'], 'scheduleResult': ['CookCanceled', 'CookFailed', 'CookSucceeded', 'Deferred', 'Failed', 'FullDeferred', 'Succeeded'], 'serviceBlockCookType': ['Always', 'Match', 'Never'], 'serviceClientLogType': ['File', 'Off', 'Stdout'], 'serviceOwner': ['Scheduler', 'Session'], 'serviceResetType': ['Off', 'Reset', 'Restart'], 'serviceSchedulerType': ['Default', 'FirstType', 'Instance'], 'serviceState': ['Running', 'Starting', 'Stopped'], 'tickResult': ['SchedulerBusy', 'SchedulerCancelCook', 'SchedulerReady'], 'transferResult': ['Cached', 'Failure', 'Skip', 'Success'], 'workItemCacheState': ['Clean', 'CleanPending', 'DirtyAlways', 'DirtyEmpty', 'DirtyMissing', 'DirtyNew', 'DirtyStale', 'Undefined'], 'workItemCookType': ['Automatic', 'Generate', 'InProcess', 'OutOfProcess', 'Service'], 'workItemDataSource': ['JSONFile', 'RPCMessage'], 'workItemDirtyType': ['Graph', 'Invalid', 'Node', 'WorkItem'], 'workItemExecutionType': ['Cleanup', 'LongRunning', 'Regular'], 'workItemLogType': ['Error', 'Message', 'Raw', 'Warning'], 'workItemReadyResult': ['WorkItemBlocked', 'WorkItemFailed', 'WorkItemReady'], 'workItemStatType': ['CookEndTime', 'CookStartTime', 'FileSize', 'QueueTime', 'ScheduleTime'], 'workItemState': ['CookedCache', 'CookedCancel', 'CookedFail', 'CookedSuccess', 'Cooking', 'Dirty', 'Scheduled', 'Uncooked', 'Undefined', 'Waiting'], 'workItemType': ['Batch', 'DynamicPartition', 'Partition', 'Regular', 'StaticPartition', 'StaticWrapper']}


def snapshot():
    return {cls.__name__: {name: {'binding': id(value), 'integer': int(value)}
                          for name, value in vars(cls).items() if type(value) is cls}
            for cls, _, _ in classes}


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'classes': [], 'newly_typed': 0}
before_scene = tuple(hou.node('/obj').children())
before_constants = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    before_constants = snapshot()
    assert all(set(names) <= set(before_constants[name])
               for name, names in expected_constant_names.items())
    all_constants = [value for enum_class, _, _ in classes
                     for value in vars(enum_class).values() if type(value) is enum_class]
    result['constant_bindings_checked'] = len(all_constants)
    assert len(all_constants) == sum(len(items) for items in before_constants.values())
    for cls, constant_name, public in classes:
        group = {'public_class': public, 'canonical_class': cls.__module__ + '.' + cls.__qualname__,
                 'constructed_from': constant_name, 'aliases_no_public_constant': False,
                 'alternative_inputs': [], 'owned_state_restored': False}
        result['classes'].append(group)
        try:
            constants = [value for value in vars(cls).values() if type(value) is cls]
            constant = vars(cls)[constant_name]
            value = cls(int(constant))
            owned = type(value) is cls and all(value is not item for item in all_constants)
            group['aliases_no_public_constant'] = owned
        except TimeoutError:
            raise
        except Exception as error:
            group['constructor_failure_type'] = type(error).__name__
            result['methods'].extend({'historical_identity':public+'.'+name, 'gate_passed':False,
                                      'unsupported':'Construction failed before target call'}
                                     for name in ('__repr__','__str__','__getstate__','__setstate__'))
            continue
        state = None
        state_record = None
        for name, call in [('__repr__', lambda: repr(value)), ('__str__', lambda: str(value)),
                           ('__getstate__', lambda: value.__getstate__())]:
            row = {'historical_identity': public + '.' + name, 'gate_passed': False}
            try:
                observed = call()
                row['observed'] = plain(observed)
                if name == '__getstate__':
                    state = observed
                    state_record = plain(state)
                    row['gate_passed'] = True
                else:
                    row['gate_passed'] = type(observed) is str
            except TimeoutError:
                raise
            except Exception as error:
                row['failure_type'] = type(error).__name__
            result['methods'].append(row)
        setter = {'historical_identity': public + '.__setstate__', 'gate_passed': False}
        result['methods'].append(setter)
        if not owned:
            setter['unsupported'] = 'Constructed value aliases an exported constant; mutation refused'
            continue
        if state_record is None or state_record.get('supported_plain_shape') is False:
            setter['unsupported'] = 'Initial state unavailable or outside reviewed plain shape; mutation refused'
            continue
        initial_integer = int(value)
        try:
            returned = value.__setstate__(state)
            setter['roundtrip_result'] = plain(returned)
            setter['roundtrip_state'] = plain(value.__getstate__())
            setter['roundtrip_preserved'] = setter['roundtrip_state'] == state_record and int(value) == initial_integer
            setter['gate_passed'] = returned is None and setter['roundtrip_preserved']
            if setter['roundtrip_preserved']:
                for alternative in (None, 'invalid', ()):
                    observation = {'input': plain(alternative)}
                    try:
                        observation['result'] = plain(value.__setstate__(alternative))
                        observation['accepted'] = True
                    except TimeoutError:
                        raise
                    except Exception as error:
                        observation.update(accepted=False, failure_type=type(error).__name__)
                    finally:
                        value.__setstate__(state)
                    observation['owned_state_restored'] = plain(value.__getstate__()) == state_record and int(value) == initial_integer
                    group['alternative_inputs'].append(observation)
        except TimeoutError:
            raise
        except Exception as error:
            setter['failure_type'] = type(error).__name__
        finally:
            try:
                value.__setstate__(state)
                group['owned_state_restored'] = plain(value.__getstate__()) == state_record and int(value) == initial_integer
            except TimeoutError:
                raise
            except Exception as error:
                group['cleanup_failure_type'] = type(error).__name__
        setter['gate_passed'] = setter['gate_passed'] and group['owned_state_restored']
    assert len(result['methods']) == 252
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['constants_before'] = before_constants
    try:
        result['constants_after'] = snapshot()
        result['constants_preserved'] = result['constants_after'] == before_constants
    except Exception as error:
        result['constants_preserved'] = False
        result['constant_check_failure_type'] = type(error).__name__
    result['scene_preserved'] = tuple(hou.node('/obj').children()) == before_scene
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    result['target_invocation_gates_total'] = 252
    result['complete'] = result['complete'] and result['constants_preserved'] and result['scene_preserved']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
