"""Observe four public dictionary view/iteration owners on one owned dictionary."""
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


def collect(iterator, kind, expected, row, prior=None):
    row.update(attempted=True, returned=False, complete=False, entries=[])
    observed = []
    try:
        for ordinal in range(3):
            try:
                value = next(iterator)
            except StopIteration:
                row['exhausted'] = True
                break
            entry = {'ordinal': ordinal, 'type': type(value).__name__}
            row['entries'].append(entry)
            if kind == 'items':
                assert type(value) is tuple and len(value) == 2
                key, item = value
                entry.update(key_type=type(key).__name__, value_type=type(item).__name__)
                assert type(key) is str and key in ('answer', 'other')
                assert type(item) is int and item in (1, 2, 9)
                entry.update(key=key, value=item)
                observed.append((key, item))
            elif kind == 'values':
                assert type(value) is int and value in (1, 2, 9)
                entry['value'] = value
                observed.append(value)
            else:
                assert type(value) is str and value in ('answer', 'other')
                entry['key'] = value
                observed.append(value)
        row['returned'] = True
        assert row.get('exhausted') is True
        # Check exhaustion a second time without claiming behavior after mutation.
        try:
            next(iterator)
        except StopIteration:
            row['exhaustion_preserved'] = True
        else:
            raise AssertionError('Iterator resumed after exhaustion')
        row['matches_current_dictionary_state'] = sorted(observed) == sorted(expected)
        if prior is not None:
            row['matches_prior_dictionary_state'] = sorted(observed) == sorted(prior)
            assert row['matches_current_dictionary_state'] or row['matches_prior_dictionary_state']
        else:
            assert row['matches_current_dictionary_state']
        row.update(complete=True)
    finally:
        iterator = value = None


def snapshot(dictionary, expected, record):
    record.update(attempted=True, returned=False, complete=False, entries=[])
    actual = dictionary.asDictionary()
    record.update(returned=True, type=type(actual).__name__)
    assert type(actual) is dict and len(actual) <= 2
    safe = {}
    for key, value in actual.items():
        entry = {'key_type': type(key).__name__, 'value_type': type(value).__name__}
        record['entries'].append(entry)
        assert type(key) is str and key in ('answer', 'other')
        assert type(value) is int and value in (1, 2, 9)
        entry.update(key=key, value=value)
        safe[key] = value
    assert safe == expected
    record['complete'] = True


def measure(public, result, extension):
    dictionary = iterator = views = view = None
    result['measurements'] = []
    result['target_calls'] = []
    result['dictionary_states'] = []
    cleanup = result['owned_references'] = {'released': False}
    type_names = {'items': '_DictionaryItemView', 'keys': '_DictionaryKeyView', 'values': '_DictionaryValueView'}
    iterator_names = {'items': '_DictionaryItemIter', 'keys': '_DictionaryKeyIter', 'values': '_DictionaryValueIter', 'dictionary_iterator': '_DictionaryKeyIter'}
    initial = {'answer': 1, 'other': 2}
    changed = {'answer': 9}
    def expected(kind, state):
        return list(state.items()) if kind == 'items' else list(state.values()) if kind == 'values' else list(state)
    try:
        dictionary = public(initial)
        assert type(dictionary) is public
        state = {'phase': 'initial_nonempty'}
        result['dictionary_states'].append(state)
        snapshot(dictionary, initial, state)
        views = {}
        for name in ('items', 'keys', 'values'):
            call = {'owner': '_pdg.Dictionary.' + name, 'phase': 'retained_unconsumed_before_mutation', 'attempted': True, 'returned': False}
            result['target_calls'].append(call)
            view = getattr(dictionary, name)()
            call.update(returned=True, result_type=type(view).__module__ + '.' + type(view).__qualname__)
            call['canonical_result_type_matches'] = type(view) is vars(extension)[type_names[name]]
            assert call['canonical_result_type_matches']
            views[name] = view
        view = None
        for phase in ('initial_nonempty', 'retained_after_mutation', 'fresh_after_mutation'):
            if phase == 'retained_after_mutation':
                dictionary.setInt('answer', 9)
                del dictionary['other']
                state = {'phase': 'after_replace_and_remove_before_view_reads'}
                result['dictionary_states'].append(state)
                snapshot(dictionary, changed, state)
            kinds = ('dictionary_iterator',) if phase == 'initial_nonempty' else ('items', 'keys', 'values') if phase == 'retained_after_mutation' else ('items', 'keys', 'values', 'dictionary_iterator')
            for kind in kinds:
                row = {'phase': phase, 'entry_point': kind, 'iterator_created': False}
                result['measurements'].append(row)
                if kind == 'dictionary_iterator':
                    call = {'owner': '_pdg.Dictionary.__iter__', 'phase': phase, 'attempted': True, 'returned': False}
                    result['target_calls'].append(call)
                    iterator = iter(dictionary)
                    call.update(returned=True, result_type=type(iterator).__module__ + '.' + type(iterator).__qualname__)
                else:
                    if phase == 'retained_after_mutation':
                        view = views[kind]
                    else:
                        call = {'owner': '_pdg.Dictionary.' + kind, 'phase': phase, 'attempted': True, 'returned': False}
                        result['target_calls'].append(call)
                        view = getattr(dictionary, kind)()
                        call.update(returned=True, result_type=type(view).__module__ + '.' + type(view).__qualname__)
                        call['canonical_result_type_matches'] = type(view) is vars(extension)[type_names[kind]]
                        assert call['canonical_result_type_matches']
                        if phase == 'initial_nonempty':
                            views[kind] = view
                    iterator = iter(view)
                row.update(iterator_created=True, iterator_type=type(iterator).__module__ + '.' + type(iterator).__qualname__)
                row['canonical_iterator_type_matches'] = type(iterator) is vars(extension)[iterator_names[kind]]
                assert row['canonical_iterator_type_matches']
                current = initial if phase == 'initial_nonempty' else changed
                prior = expected(kind, initial) if phase == 'retained_after_mutation' else None
                collect(iterator, kind, expected(kind, current), row, prior)
                iterator = None
                view = None
        final_state = {'phase': 'after_all_reads'}
        result['dictionary_states'].append(final_state)
        snapshot(dictionary, changed, final_state)
        result['contract_completed'] = True
    finally:
        iterator = None
        cleanup['iterator_released'] = True
        view = views = None
        cleanup['views_released'] = True
        dictionary = None
        gc.collect()
        cleanup.update(dictionary_released=True, released=True)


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
        raise TimeoutError('Dictionary view observation deadline exceeded')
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
        for name in ('items', 'keys', 'values', '__iter__', '__init__', 'setInt', '__delitem__', 'asDictionary'):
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
        measure(pdg.Dictionary, result, _pdg)
        result['contract_completed'] = True
    except BaseException as error:
        primary = error
        result.update(error_type=type(error).__name__, traceback=traceback.format_exc())
    finally:
        signal.alarm(0)
        cleanup = result['cleanup']
        try:
            cleanup['owned_dictionary_references_released'] = result.get('owned_references', {}).get('released') is True
            if before_scene is not None:
                cleanup['scene_preserved'] = all(tuple(hou.node(path).children()) == prior for path, prior in before_scene.items())
            if before_contexts is not None:
                cleanup['contexts_preserved'] = tuple(sorted(pdg.GraphContext.names())) == before_contexts
            if before_libraries is not None:
                cleanup['libraries_preserved'] = tuple(sorted(hou.hda.loadedFiles())) == before_libraries
            cleanup['complete'] = all(cleanup.get(key) is True for key in ('owned_dictionary_references_released', 'scene_preserved', 'contexts_preserved', 'libraries_preserved'))
        except BaseException as error:
            cleanup.update(complete=False, error_type=type(error).__name__)
        result['target_calls_attempted'] = sum(row.get('attempted') is True for row in result.get('target_calls', []))
        result['target_calls_returned'] = sum(row.get('returned') is True for row in result.get('target_calls', []))
        result['complete'] = primary is None and result.get('contract_completed') is True and cleanup['complete'] and result['target_calls_returned'] == 8 and len(result.get('measurements', [])) == 8 and all(row.get('complete') for row in result['measurements'])
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_returned': result['target_calls_returned'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
