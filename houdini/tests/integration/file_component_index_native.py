"""Observe only four nonnegative File indexes on two owned metadata values."""
from pathlib import Path
import gc
import hashlib
import json
import resource
import signal
import sys
import traceback
import zipfile

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def retain(value, row):
    """Retain bounded primitive observations before testing the hypothesis."""
    row['type'] = type(value).__name__
    if type(value) is str:
        raw = value.encode('utf-8')
        row.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        if len(raw) <= 1024:
            row['value'] = value
        assert len(raw) <= 1024
    elif type(value) in (int, bool):
        assert type(value) is bool or value.bit_length() <= 128
        row['value'] = value
    else:
        raise TypeError('Unexpected nonprimitive component')


def measure(public, owned, root, row):
    file = None
    row.update(complete=False, owned_input=owned, fields={}, tuple_observation={}, indexes=[])
    try:
        row['stage'] = 'construct'
        file = public(str(root / ('uncreated-metadata-' + str(int(owned)))), 'file/component', 1234567, owned)
        row['exact_public_type'] = type(file) is public
        assert row['exact_public_type']
        row['stage'] = 'fields'
        field_values = []
        for name in ('path', 'tag', 'hash', 'owned'):
            observation = {}
            row['fields'][name] = observation
            value = getattr(file, name)
            retain(value, observation)
            field_values.append(value)
        row['stage'] = 'tuple'
        values = file.asTuple()
        row['tuple_observation'].update(type=type(values).__name__)
        assert type(values) is tuple
        row['tuple_observation'].update(length=len(values), values=[])
        assert len(values) <= 8
        for value in values:
            observation = {}
            row['tuple_observation']['values'].append(observation)
            retain(value, observation)
        assert len(values) == 4
        row['stage'] = 'indexes'
        for index in (0, 1, 2, 3):
            observation = {'index': index, 'attempted': True, 'returned': False}
            row['indexes'].append(observation)
            value = file[index]
            observation['returned'] = True
            retain(value, observation)
            observation.update(matches_tuple=value == values[index] and type(value) is type(values[index]),
                               matches_field=value == field_values[index] and type(value) is type(field_values[index]))
            assert observation['matches_tuple'] and observation['matches_field']
            assert type(value) is (str, str, int, bool)[index]
        row['ownership_matches_input'] = field_values[3] is owned
        assert row['ownership_matches_input']
        row.update(complete=True, stage='completed')
    except BaseException as error:
        row.update(error_type=type(error).__name__, traceback=traceback.format_exc())
        raise
    finally:
        file = None
        gc.collect()
        row['owned_metadata_reference_released'] = True


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': sha(__file__), 'plan_sha256': sha(plan_path),
              'actual_providers': {}, 'observations': [], 'cleanup': {'complete': False},
              'target_calls_expected': 8, 'newly_typed_delta': 0, 'public_owner_discoveries': 0}
    primary = None
    before_scene = before_contexts = before_libraries = None
    hou = pdg = None
    def expired(signum, frame):
        raise TimeoutError('File component observation deadline exceeded')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(60)
    try:
        for path, expected in plan['input_files'].items():
            assert sha(path) == expected, path
        assert result['exercise_sha256'] == plan['child_sha256']
        for pin in plan['primary_document_members']:
            with zipfile.ZipFile(pin['archive']) as archive:
                assert hashlib.sha256(archive.read(pin['member'])).hexdigest() == pin['sha256']
        import hou
        import _hou
        import pdg
        import _pdg
        for name, expected in plan['providers'].items():
            path = Path(sys.modules[name].__file__).resolve()
            actual = {'path': str(path), 'sha256': sha(path)}
            result['actual_providers'][name] = actual
            assert actual == expected, name
        assert hou.applicationVersion() == (22, 0, 508)
        result['public_alias'] = vars(pdg)['File'] is vars(_pdg)['File']
        assert result['public_alias']
        result['selected_bindings'] = {}
        for name in ('__getitem__', '__init__', 'asTuple'):
            descriptor = vars(pdg.File)[name]
            binding = {'descriptor_class': type(descriptor).__module__ + '.' + type(descriptor).__qualname__,
                       'module': getattr(descriptor, '__module__', None),
                       'has_python_code': hasattr(descriptor, '__code__'),
                       'public_owner_is_extension_owner': True}
            result['selected_bindings'][name] = binding
            assert not binding['has_python_code']
            assert type(descriptor).__name__ in ('instancemethod', 'method_descriptor')
        before_scene = {path: tuple(hou.node(path).children()) for path in ('/obj', '/img')}
        before_contexts = tuple(sorted(pdg.GraphContext.names()))
        before_libraries = tuple(sorted(hou.hda.loadedFiles()))
        for own in (False, True):
            row = {}
            result['observations'].append(row)
            measure(pdg.File, own, root, row)
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        cleanup = result['cleanup']
        try:
            cleanup['owned_metadata_references_released'] = all(row.get('owned_metadata_reference_released') is True for row in result['observations'])
            if before_scene is not None:
                cleanup['scene_preserved'] = all(tuple(hou.node(path).children()) == prior for path, prior in before_scene.items())
            if before_contexts is not None:
                cleanup['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
            if before_libraries is not None:
                cleanup['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
            cleanup['complete'] = all(cleanup.get(key) is True for key in ('owned_metadata_references_released', 'scene_preserved', 'contexts_preserved', 'libraries_preserved'))
        except BaseException as error:
            cleanup.update(complete=False, error_type=type(error).__name__)
        result['target_calls_attempted'] = sum(len(row.get('indexes', [])) for row in result['observations'])
        result['target_calls_returned'] = sum(item.get('returned') is True for row in result['observations'] for item in row.get('indexes', []))
        result['complete'] = primary is None and result.get('contract_completed') is True and cleanup['complete'] and result['target_calls_returned'] == 8
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_returned': result['target_calls_returned'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
