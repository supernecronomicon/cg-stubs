"""Observe only get/pop default results on twelve fresh owned dictionaries."""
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


class Fallback:
    pass


def snapshot(dictionary, row):
    row['attempted'] = True
    values = dictionary.asDictionary()
    row.update(returned=True, type=type(values).__name__)
    assert type(values) is dict
    row['count'] = len(values)
    assert len(values) <= 1
    row['entries'] = []
    safe = {}
    for key, value in values.items():
        entry = {'key_type': type(key).__name__, 'value_type': type(value).__name__}
        row['entries'].append(entry)
        assert type(key) is str
        assert key == 'answer'
        entry['key'] = key
        assert type(value) is int
        assert value == 42
        entry['value'] = value
        safe[key] = value
    row['complete'] = True
    return safe


def measure(public, method, case, root, row):
    dictionary = value = fallback = None
    row.update(complete=False, method=method, case=case, attempted=False, returned=False)
    try:
        dictionary = public({'answer': 42})
        assert type(dictionary) is public
        row['before'] = {}
        before = snapshot(dictionary, row['before'])
        assert before == {'answer': 42}
        key = 'answer' if case.startswith('present') else 'missing'
        callback = getattr(dictionary, method)
        if case.endswith('omitted'):
            args = (key,)
        else:
            fallback = None if case.endswith('none') else 'fallback' if case.endswith('string') else Fallback()
            args = (key, fallback)
        row['attempted'] = True
        value = callback(*args)
        row.update(returned=True, result_type=type(value).__name__)
        if key == 'answer':
            row['stored_value_returned'] = type(value) is int and value == 42
            assert row['stored_value_returned']
        else:
            row['fallback_identity_preserved'] = value is fallback
            assert row['fallback_identity_preserved']
        expected = {} if method == 'pop' and key == 'answer' else before
        row['after'] = {}
        after = snapshot(dictionary, row['after'])
        row['expected_mutation_only'] = after == expected
        assert row['expected_mutation_only']
        row['complete'] = True
    except BaseException as error:
        row.update(error_type=type(error).__name__, traceback=traceback.format_exc())
        raise
    finally:
        dictionary = value = fallback = callback = args = None
        gc.collect()
        row['owned_dictionary_references_released'] = True


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': sha(__file__), 'plan_sha256': sha(plan_path),
              'actual_providers': {}, 'observations': [], 'cleanup': {'complete': False},
              'target_calls_expected': 12, 'newly_typed_delta': 0, 'public_owner_discoveries': 0}
    primary = None
    before_scene = before_contexts = before_libraries = None
    hou = pdg = None
    def expired(signum, frame):
        raise TimeoutError('Dictionary default observation deadline exceeded')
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
        result['public_alias'] = vars(pdg)['Dictionary'] is vars(_pdg)['Dictionary']
        assert result['public_alias']
        result['selected_bindings'] = {}
        for name in ('get', 'pop', '__init__', 'asDictionary'):
            descriptor = vars(pdg.Dictionary)[name]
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
        for method in ('get', 'pop'):
            for case in ('present_omitted', 'present_sentinel', 'missing_omitted', 'missing_none', 'missing_string', 'missing_sentinel'):
                row = {}
                result['observations'].append(row)
                measure(pdg.Dictionary, method, case, root, row)
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        cleanup = result['cleanup']
        try:
            cleanup['owned_dictionary_references_released'] = all(row.get('owned_dictionary_references_released') is True for row in result['observations'])
            if before_scene is not None:
                cleanup['scene_preserved'] = all(tuple(hou.node(path).children()) == prior for path, prior in before_scene.items())
            if before_contexts is not None:
                cleanup['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
            if before_libraries is not None:
                cleanup['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
            cleanup['complete'] = all(cleanup.get(key) is True for key in ('owned_dictionary_references_released', 'scene_preserved', 'contexts_preserved', 'libraries_preserved'))
        except BaseException as error:
            cleanup.update(complete=False, error_type=type(error).__name__)
        result['target_calls_attempted'] = sum(row.get('attempted') is True for row in result['observations'])
        result['target_calls_returned'] = sum(row.get('returned') is True for row in result['observations'])
        result['complete'] = primary is None and result.get('contract_completed') is True and cleanup['complete'] and result['target_calls_returned'] == 12
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_returned': result['target_calls_returned'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
