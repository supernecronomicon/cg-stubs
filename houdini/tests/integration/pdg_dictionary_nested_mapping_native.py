"""Classify nested mappings inside concrete outer PDG dictionary inputs."""
from pathlib import Path
import gc
from collections import UserDict
from types import MappingProxyType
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


class DictSubclass(dict):
    pass


def observe(value, row, depth=0):
    row.update(type=type(value).__module__ + '.' + type(value).__qualname__, depth=depth)
    assert depth <= 3
    if type(value) is dict:
        row.update(count=len(value), entries=[])
        assert len(value) <= 2
        safe = {}
        for key, member in value.items():
            entry = {'key_type': type(key).__module__ + '.' + type(key).__qualname__, 'value': {}}
            row['entries'].append(entry)
            if type(key) is str:
                entry.update(key_prefix=key[:64], key_length=len(key))
            assert type(key) is str and len(key) <= 64
            safe[key] = observe(member, entry['value'], depth + 1)
        return safe
    if type(value) is list:
        row.update(count=len(value), entries=[])
        assert len(value) <= 2
        safe = []
        for member in value:
            entry = {};row['entries'].append(entry)
            safe.append(observe(member, entry, depth + 1))
        return safe
    if type(value) is int:
        row['bits'] = value.bit_length()
        if value.bit_length() <= 64:row['value'] = value
        assert value.bit_length() <= 64
        return value
    if type(value) is str:
        row.update(prefix=value[:64], length=len(value))
        assert len(value) <= 64
        return value
    raise AssertionError('Unsupported bounded readback type')

def snapshot(dictionary, row):
    row.update(attempted=True, stage='asDictionary_call', observation={})
    try:
        value = dictionary.asDictionary()
        row.update(returned=True, stage='bounded_readback')
        safe = observe(value, row['observation'])
        assert type(value) is dict
        row.update(validated_state=safe, complete=True, stage='complete')
        return safe
    except BaseException as error:
        row.update(error_type=type(error).__name__, complete=False)
        raise

def measure(public, method, case, array, root, row):
    dictionary = peer = nested = backing = supplied = outer = returned = None
    row.update(complete=False, method=method, case=case, array=array, skip_invalid=False, attempted=False, returned=False, refused=False)
    try:
        backing = {'answer': 42}
        nested = {'dict': dict, 'subclass': DictSubclass, 'userdict': UserDict, 'proxy': MappingProxyType}[case](backing)
        supplied = [nested] if array else nested
        outer = {'payload': supplied}
        peer = public({'peer': 5})
        assert type(peer) is public
        row['peer_before'] = {};assert snapshot(peer, row['peer_before']) == {'peer': 5}
        if method == 'fromDictionary':
            dictionary = public({'prior': 7})
            assert type(dictionary) is public
            row['before'] = {};assert snapshot(dictionary, row['before']) == {'prior': 7}
        row['attempted'] = True
        try:
            if method == '__init__':dictionary = public(outer)
            else:returned = dictionary.fromDictionary(outer)
            row['returned'] = True
        except (TypeError, KeyError) as error:
            row.update(refused=True, exception_type=type(error).__name__)
            if type(error) is KeyError:row['exception_key_is_zero'] = error.args == (0,)
        assert row['returned'] != row['refused']
        if row['returned']:
            assert type(dictionary) is public
            if method == 'fromDictionary':
                row['exact_none_result'] = returned is None;assert row['exact_none_result']
            row['after'] = {};after = snapshot(dictionary, row['after'])
            expected = {'payload': [{'answer': 42}] if array else {'answer': 42}}
            row['matches_dictionary_payload_interpretation'] = after == expected
        elif method == 'fromDictionary':
            row['after'] = {};row['refusal_preserved_receiver'] = snapshot(dictionary, row['after']) == {'prior': 7}
        if case in ('dict', 'subclass'):
            assert row['returned'] and row['matches_dictionary_payload_interpretation'], 'Concrete nested dictionary control failed'
        row['caller_backing_unchanged'] = backing == {'answer': 42}
        row['caller_mapping_unchanged'] = dict(nested) == {'answer': 42}
        row['caller_outer_unchanged'] = type(outer) is dict and list(outer) == ['payload'] and outer['payload'] is supplied
        row['caller_array_unchanged'] = not array or (type(supplied) is list and len(supplied) == 1 and supplied[0] is nested)
        assert all(row[k] for k in ('caller_backing_unchanged','caller_mapping_unchanged','caller_outer_unchanged','caller_array_unchanged'))
        row['peer_after'] = {};row['peer_preserved'] = snapshot(peer, row['peer_after']) == {'peer': 5};assert row['peer_preserved']
        row['complete'] = True
    except BaseException as error:
        row.update(error_type=type(error).__name__, traceback=traceback.format_exc());raise
    finally:
        dictionary = peer = nested = backing = supplied = outer = returned = None
        gc.collect();row['owned_dictionary_references_released'] = True


def main():
    root, plan_path = map(Path, sys.argv[1:3])
    plan = json.loads(plan_path.read_text())
    result = {'complete': False, 'exercise_sha256': sha(__file__), 'plan_sha256': sha(plan_path),
              'actual_providers': {}, 'observations': [], 'cleanup': {'complete': False},
              'target_calls_expected': 16, 'newly_typed_delta': 0, 'public_owner_discoveries': 0}
    primary = None
    before_scene = before_contexts = before_libraries = None
    hou = pdg = None
    def expired(signum, frame):
        raise TimeoutError('Dictionary mapping observation deadline exceeded')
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
        for name in ('__init__', 'fromDictionary', 'asDictionary'):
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
        for method in ('__init__', 'fromDictionary'):
            for case in ('dict', 'subclass', 'userdict', 'proxy'):
                for array in (False, True):
                    row = {}
                    result['observations'].append(row)
                    measure(pdg.Dictionary, method, case, array, root, row)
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
        result['target_calls_classified'] = sum(row.get('complete') is True for row in result['observations'])
        result['complete'] = primary is None and result.get('contract_completed') is True and cleanup['complete'] and result['target_calls_classified'] == 16
        (root / 'native.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
        print(json.dumps({'complete': result['complete'], 'target_calls_returned': result['target_calls_returned'], 'error_type': result.get('error_type')}), flush=True)
    if primary is not None:
        raise primary
    assert result['complete']


if __name__ == '__main__':
    main()
