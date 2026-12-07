"""Observe dirty-handler Python arguments on owned committed work items."""
from pathlib import Path
import hashlib
import json
import os
import sys
import traceback


def primitive_observation(value):
    result = {'class': type_label(value)}
    if value is None or type(value) in (bool, int, float, str):
        if type(value) is str:
            result.update(value=value[:4096], truncated=len(value) > 4096)
        elif type(value) is float:
            result['value_repr'] = repr(value)
        else:
            result['value'] = value
    return result


def retain_post_dirty(operation, returned, remaining, paths, snapshot, persist):
    operation['returned_none'] = returned is None
    operation['return_observation'] = primitive_observation(returned)
    persist()
    operation['remaining_owned_items'] = remaining()
    persist()
    operation['files_after'] = {}
    persist()
    for path in paths:
        operation['files_after'][str(path)] = snapshot(path)
        persist()


def create_owned_file(path, payload, handles, seals, snapshot, persist):
    stream = path.open('xb')
    handles[path] = stream
    persist()
    stream.write(payload)
    stream.flush()
    persist()
    seals[path] = snapshot(path)
    persist()


def release_owned_file(path, stream):
    # The still-open exclusive creation handle proves identity even after partial writes.
    try:
        identity = os.fstat(stream.fileno())
        current = path.lstat() if path.exists() else None
        if current is not None:
            assert not path.is_symlink() and (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino)
            path.unlink()
        return not path.exists()
    finally:
        stream.close()


def type_label(value):
    cls = type(value)
    return (cls.__module__ + '.' + cls.__qualname__)[:256]


class CallbackJournal:
    """Retain primitive observations before imposing the selected contract."""
    def __init__(self, item_type, file_type, owned_paths, persist):
        self.item_type = item_type
        self.file_type = file_type
        self.owned_paths = set(owned_paths)
        self.persist = persist
        self.phase = 'registration'
        self.records = []
        self.overflow = 0

    def callback(self, mode):
        def observed(*args, **kwargs):
            if len(self.records) >= 64:
                self.overflow += 1
                return None
            row = {'mode': mode, 'phase': self.phase, 'positional_count': len(args),
                   'keyword_count': len(kwargs), 'argument_classes': [type_label(a) for a in args[:4]],
                   'callback_returns_none': False}
            self.records.append(row)
            try:
                if args:
                    item = args[0]
                    row['item_is_none'] = item is None
                    row['item_is_work_item'] = isinstance(item, self.item_type)
                    if row['item_is_work_item']:
                        item_id = item.id
                        row['item_id_observation'] = primitive_observation(item_id)
                        assert type(item_id) is int
                        row['item_id'] = item_id
                if len(args) > 1:
                    files = args[1]
                    row['files_class'] = type_label(files)
                    row['files_is_none'] = files is None
                    if type(files) in (list, tuple, set, frozenset):
                        row['files_count'] = len(files)
                        assert len(files) <= 16
                        elements = row['file_elements'] = []
                        for value in files:
                            entry = {'class': type_label(value), 'is_file': isinstance(value, self.file_type),
                                     'is_string': type(value) is str}
                            elements.append(entry)
                            path = value.path if entry['is_file'] else value if entry['is_string'] else None
                            entry['path_observation'] = primitive_observation(path)
                            if path is not None:
                                assert type(path) is str and len(path) <= 4096
                                entry.update(path=path, is_owned_path=path in self.owned_paths)
            except BaseException as error:
                row['capture_error_type'] = type_label(error)
                row['capture_error_is_fatal'] = not isinstance(error, Exception)
                if not isinstance(error, Exception):
                    raise
            else:
                row['capture_completed'] = True
            finally:
                self.persist()
            row['callback_returns_none'] = True
            return None
        return observed


def main():
    import resource
    import signal
    import uuid
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    class Deadline(BaseException):
        pass
    def expired(signum, frame):
        raise Deadline('Owned dirty-handler observation exceeded 90 seconds')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(90)
    out = Path(sys.argv[1])
    plan = json.loads(Path(sys.argv[2]).read_text())
    result = {'complete': False, 'native_accepted': False, 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'observations': [], 'operations': [], 'cleanup': {}, 'newly_typed_delta': 0,
              'limits': ['Finite owned no-cook dirty notifications only; callback None acceptance cannot narrow the return to None.',
                         'Registry definitions and handlers persist until normal isolated-child disposal; no in-process registry restoration.']}
    journal = None
    network = None
    parent = None
    original_children = None
    original_contexts = None
    original_libraries = None
    registry = None
    original_definitions = []
    registered = []
    owned_files = {}
    owned_handles = {}
    local = None
    def persist():
        result['owned_file_custody'] = [{'path': str(path), 'snapshot_sealed': path in owned_files, 'handle_closed': stream.closed} for path, stream in owned_handles.items()]
        if journal is not None:
            result['observations'] = journal.records
            result['callback_overflow'] = journal.overflow
        temporary = out / 'native.json.tmp'
        temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
        os.replace(temporary, out / 'native.json')
    def file_state(path):
        if not path.exists():
            return {'exists': False}
        assert not path.is_symlink() and path.is_file()
        stat = path.stat()
        return {'exists': True, 'device': stat.st_dev, 'inode': stat.st_ino,
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    persist()
    try:
        import hou
        import pdg
        import _hou
        import _pdg
        import _struct
        import pdg.node
        import pdg.processor
        from pdg.processor import PyProcessor
        result['runtime_version'] = hou.applicationVersionString()
        assert hou.applicationVersion() == (22, 0, 508)
        result['providers'] = {}
        for name, pin in plan['providers'].items():
            module = sys.modules[name]
            actual = Path(module.__file__).resolve()
            result['providers'][name] = {'file': str(actual), 'sha256': hashlib.sha256(actual.read_bytes()).hexdigest()}
            assert str(actual) == pin['path'] and result['providers'][name]['sha256'] == pin['sha256']
        assert pdg.TypeRegistry is _pdg.TypeRegistry and pdg.WorkItem is _pdg.WorkItem and pdg.File is _pdg.File
        descriptor = pdg.TypeRegistry.__dict__['registerDirtyHandler']
        result['selected_binding'] = {'descriptor_class': type_label(descriptor), 'module': getattr(descriptor, '__module__', None),
                                      'has_python_code': hasattr(descriptor, '__code__'), 'public_owner_is_extension_owner': True}
        persist()
        assert not result['selected_binding']['has_python_code']
        assert type(descriptor).__name__ in ('instancemethod', 'method_descriptor')
        parent = hou.node('/obj')
        assert parent is not None
        original_children = tuple(parent.children())
        original_contexts = tuple(sorted(pdg.GraphContext.names()))
        original_libraries = tuple(hou.hda.loadedFiles())
        registry = pdg.TypeRegistry.types()
        original_definitions = [(kind, name, registry.registeredType(kind, name)) for kind, name in
                                [(pdg.registeredType.Node, 'pythonprocessor'), (pdg.registeredType.Scheduler, 'localscheduler')]]
        name = 'typing_dirty_' + uuid.uuid4().hex
        node_type = name + '_processor'
        assert registry.registeredType(pdg.registeredType.Node, node_type) is None
        class OwnedProcessor(PyProcessor):
            @classmethod
            def templateName(cls):
                return node_type + '_template'
            @classmethod
            def templateBody(cls):
                return json.dumps({'name': cls.templateName(), 'dataType': 'genericdata', 'parameters': []})
        definition = registry.registerNode(OwnedProcessor, pdg.nodeType.Processor, name=node_type, label='Owned dirty observation')
        registered.append((node_type, definition))
        network = parent.createNode('topnet', name)
        local_top = network.node('localscheduler')
        assert local_top is not None
        local_top.parm('pdg_workingdir').set(str(out / 'unused-local-work'))
        local = local_top.getPDGNode()
        assert not local.isCallbackServerRunning()
        wrapper = local.context.addNode(node_type, name + '_instance')
        assert isinstance(wrapper, OwnedProcessor)
        processor = wrapper._cpp_object
        assert isinstance(processor, pdg.Processor)
        private = out / 'owned-dirty-files'
        private.mkdir()
        for filename in ('registered-a.txt', 'registered-b.txt', 'unregistered-control.txt'):
            path = private / filename
            create_owned_file(path, ('Owned dirty-handler fixture ' + filename + '\n').encode(),
                              owned_handles, owned_files, file_state, persist)
        output_paths = [str(path) for path in owned_files if path.name.startswith('registered-')]
        control = private / 'unregistered-control.txt'
        journal = CallbackJournal(pdg.WorkItem, pdg.File, output_paths, persist)
        result['registration_returns'] = []
        for mode, global_flag in [('per_item', False), ('global', True)]:
            callback = journal.callback(mode)
            returned = registry.registerDirtyHandler(callback, handler_type=pdg.dirtyHandlerType.Any,
                                                     node_filter=[node_type], requires_outputs=False, is_global=global_flag)
            result['registration_returns'].append({'mode': mode, 'returned_none': returned is None})
            persist()
            assert returned is None
        for case, remove_outputs in [('empty_outputs', False), ('owned_nonempty_outputs', True)]:
            journal.phase = 'setup:' + case
            persist()
            with processor.injectStaticItems() as holder:
                items = [holder.addWorkItem(name=case + '_' + str(i), index=i) for i in range(2)]
                if remove_outputs:
                    for item, path in zip(items, output_paths):
                        item.addOutputFile(path, tag='file/txt', own=True)
            committed = list(processor.workItems)
            expected_ids = sorted(item.id for item in items)
            operation = {'case': case, 'remove_outputs': remove_outputs, 'expected_owned_item_ids': expected_ids,
                         'committed_item_ids': sorted(item.id for item in committed),
                         'files_before': {str(path): file_state(path) for path in owned_files}, 'completed': False}
            result['operations'].append(operation)
            persist()
            assert len(committed) == 2 and operation['committed_item_ids'] == expected_ids
            assert operation['files_before'][str(control)] == owned_files[control]
            journal.phase = 'intended:' + case
            persist()
            returned = processor.dirty(remove_outputs)
            retain_post_dirty(operation, returned, lambda: len(processor.workItems), owned_files, file_state, persist)
            records = [row for row in journal.records if row['phase'] == journal.phase]
            operation['observed_per_item_notifications'] = sum(row['mode'] == 'per_item' for row in records)
            operation['observed_global_notifications'] = sum(row['mode'] == 'global' for row in records)
            persist()
            assert returned is None and operation['remaining_owned_items'] == 0
            assert operation['observed_per_item_notifications'] == 2 and operation['observed_global_notifications'] == 1
            assert all(row['positional_count'] == 2 and row['keyword_count'] == 0 and 'capture_error_type' not in row for row in records)
            assert sorted(row['item_id'] for row in records if row['mode'] == 'per_item' and row['item_is_work_item']) == expected_ids
            assert operation['files_after'][str(control)] == owned_files[control]
            if remove_outputs:
                assert any(row.get('files_count', 0) > 0 for row in records)
                assert all(entry.get('is_owned_path', False) for row in records for entry in row.get('file_elements', []))
            else:
                assert operation['files_after'] == operation['files_before']
            operation['completed'] = True
            persist()
        assert not local.isCallbackServerRunning() and not journal.overflow
        result['no_graph_cook_jobs_services_or_callback_server'] = True
        result['measurement_completed'] = True
    except BaseException as error:
        result.update(fatal_type=type_label(error), fatal_traceback=traceback.format_exc())
        traceback.print_exc()
    finally:
        if journal is not None:
            journal.phase = 'cleanup'
        persist()
        checks = result['cleanup']
        try:
            checks['callback_server_absent_before_destroy'] = local is None or not local.isCallbackServerRunning()
        except BaseException as error:
            checks['server_check_error_type'] = type_label(error)
        try:
            if network is not None:
                network.destroy()
            checks['owned_network_destroyed'] = True
        except BaseException as error:
            checks['network_error_type'] = type_label(error)
        checks['file_attempts'] = []
        for path, stream in owned_handles.items():
            record = {'path': str(path), 'released': False}
            checks['file_attempts'].append(record)
            try:
                record['released'] = release_owned_file(path, stream)
            except BaseException as error:
                record['error_type'] = type_label(error)
        for key, observe in [('scene_preserved', lambda: original_children is None or tuple(parent.children()) == original_children),
                             ('contexts_preserved', lambda: original_contexts is None or tuple(sorted(pdg.GraphContext.names())) == original_contexts),
                             ('libraries_preserved', lambda: original_libraries is None or tuple(hou.hda.loadedFiles()) == original_libraries),
                             ('builtin_registry_definitions_preserved', lambda: all(registry.registeredType(kind, name) is old for kind, name, old in original_definitions)),
                             ('owned_registry_entries_unchanged', lambda: all(registry.registeredType(pdg.registeredType.Node, name) is value for name, value in registered))]:
            try:
                checks[key] = observe()
            except BaseException as error:
                checks[key + '_error_type'] = type_label(error)
        checks['registry_restored_in_place'] = False
        checks['registry_lifetime_boundary'] = 'Only UUID definitions/filtered handlers added; retained until normal isolated-child disposal.'
        required = ['callback_server_absent_before_destroy', 'owned_network_destroyed', 'scene_preserved', 'contexts_preserved',
                    'libraries_preserved', 'builtin_registry_definitions_preserved', 'owned_registry_entries_unchanged']
        checks['complete'] = all(checks.get(key) is True for key in required) and all(row['released'] for row in checks['file_attempts'])
        result['complete'] = bool(result.get('measurement_completed')) and checks['complete'] and journal is not None and not journal.overflow
        result['native_accepted'] = result['complete']
        signal.alarm(0)
        persist()
    assert result['complete']


if __name__ == '__main__':
    main()
