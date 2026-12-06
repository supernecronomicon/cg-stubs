"""Observe fixed constructor dispatch pointers; never invoke a returned pointer."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
output = Path(sys.argv[1]).resolve()
planfile = Path(__file__).with_name('pdg-constructor-slot-paths-inputs-20261207.json')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
result = {'complete': False, 'phase': 'preflight', 'constructors_called': 0,
          'returned_pointers_invoked': 0, 'newly_typed': 0,
          'existing_signature_improvements': 0, 'property_annotation_improvements': 0,
          'native_usage_delta': 0, 'public_owner_discoveries': 0,
          'exercise_sha256': sha(Path(__file__)), 'records': []}

def timeout(signum, frame):
    raise TimeoutError('PDG slot metadata deadline')

signal.signal(signal.SIGALRM, timeout)
try:
    signal.alarm(90)
    assert output.is_dir()
    assert sha(planfile) == '4aa65eccdaefd317b740ff6893f8910b512b8b15cc6b0f4ae3f7a43c0c007a19'
    plan = json.loads(planfile.read_text())
    result['plan_sha256'] = sha(planfile)
    for name, expected in plan['inputs'].items():
        assert sha(Path(name)) == expected, name
    assert sys.version_info[:2] == (3, 13)
    assert ctypes.sizeof(ctypes.c_void_p) == 8
    assert sorted(os.sched_getaffinity(0)) == [2, 3]
    import hou
    assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
    import _pdg
    assert str(Path(_pdg.__file__).resolve()) == plan['binary']
    result['binary_sha256'] = sha(Path(_pdg.__file__))
    result['python_executable'] = sys.executable
    result['ctypes_provider'] = str(Path(ctypes.__file__).resolve())

    # This layout is the installed glibc dlfcn.h declaration, not a Python object layout.
    class DlInfo(ctypes.Structure):
        _fields_ = [('dli_fname', ctypes.c_char_p), ('dli_fbase', ctypes.c_void_p),
                    ('dli_sname', ctypes.c_char_p), ('dli_saddr', ctypes.c_void_p)]

    assert ctypes.sizeof(DlInfo) == 4 * ctypes.sizeof(ctypes.c_void_p)
    loader = ctypes.CDLL(None)
    locate = loader.dladdr
    locate.argtypes = [ctypes.c_void_p, ctypes.POINTER(DlInfo)]
    locate.restype = ctypes.c_int
    getslot = ctypes.pythonapi.PyType_GetSlot
    getslot.argtypes = [ctypes.py_object, ctypes.c_int]
    getslot.restype = ctypes.c_void_p
    vector = ctypes.pythonapi.PyVectorcall_Function
    vector.argtypes = [ctypes.py_object]
    vector.restype = ctypes.c_void_p

    provider_hashes = {}

    def pointer_record(pointer):
        if pointer is None:
            return {'state': 'null'}
        info = DlInfo()
        if locate(pointer, ctypes.byref(info)) == 0:
            return {'state': 'unresolved'}
        if not info.dli_fname or info.dli_fbase is None:
            return {'state': 'unresolved'}
        provider = Path(os.fsdecode(info.dli_fname)).resolve()
        assert provider.is_file()
        offset = pointer - info.dli_fbase
        assert offset >= 0
        if str(provider) not in provider_hashes:
            provider_hashes[str(provider)] = sha(provider)
        return {'state': 'located', 'provider': str(provider),
                'provider_sha256': provider_hashes[str(provider)], 'relative_offset': offset,
                'nearest_exported_symbol': os.fsdecode(info.dli_sname) if info.dli_sname else None,
                'exact_local_symbol_matches': [name for name, value in plan['symbols'].items()
                                               if provider == Path(plan['binary']) and value == offset]}

    # Query-function providers must be the pinned interpreter library, never _pdg or a shim.
    result['API_providers'] = {}
    for name, function in [('PyType_GetSlot', getslot), ('PyVectorcall_Function', vector)]:
        record = pointer_record(ctypes.cast(function, ctypes.c_void_p).value)
        result['API_providers'][name] = record
        assert record['state'] == 'located' and record['provider'] == plan['libpython']
        assert record['provider_sha256'] == plan['inputs'][plan['libpython']]
    result['loader_API_provider'] = pointer_record(ctypes.cast(locate, ctypes.c_void_p).value)
    assert result['loader_API_provider']['state'] == 'located'

    # Independent CPython controls verify argument/return binding without calling any slot.
    alloc = getslot(object, plan['slots']['alloc'])
    generic_alloc = ctypes.cast(ctypes.pythonapi.PyType_GenericAlloc, ctypes.c_void_p).value
    assert alloc is not None and alloc == generic_alloc
    assert getslot(object, plan['slots']['finalize']) is None
    assert vector(None) is None and vector(len) is not None
    result['controls'] = {'object_alloc_matches_export': True, 'object_finalize_null': True,
                          'None_vectorcall_null': True, 'len_vectorcall_present': True,
                          'object_alloc': pointer_record(alloc)}
    result['phase'] = 'fixed_candidate_metadata'
    module_dict = vars(_pdg)
    assert len(plan['candidates']) == len(set(plan['candidates'])) == 104
    for name in plan['candidates']:
        cls = module_dict[name]
        assert isinstance(cls, type)
        namespace = type.__getattribute__(cls, '__dict__')
        assert namespace.get('__module__') == '_pdg'
        metadata = {'class': name, 'slots': {}, 'metaclass_call': None,
                    'class_vectorcall': None, 'constructors_called': 0}
        result['records'].append(metadata)
        for slot, identifier in plan['slots'].items():
            metadata['slots'][slot] = pointer_record(getslot(cls, identifier))
        metadata['metaclass_call'] = pointer_record(getslot(type(cls), plan['metaclass_call_slot']))
        metadata['class_vectorcall'] = pointer_record(vector(cls))
        mro = type.__getattribute__(cls, '__mro__')
        metadata['MRO_hook_presence'] = [
            {'name': type.__getattribute__(base, '__name__'),
             'own_del': '__del__' in type.__getattribute__(base, '__dict__')}
            for base in mro]
        metadata['expected_initializer_matches'] = (
            'pybind11_object_init' in metadata['slots']['init'].get('exact_local_symbol_matches', []))
        # A mismatch remains unresolved; no fallback traversal, pointer invocation or inference.
        metadata['constructor_safety_cleared'] = False
    for name, expected in plan['inputs'].items():
        assert sha(Path(name)) == expected, name
    result['input_hashes_unchanged'] = True
    result['initializer_matches'] = sum(x['expected_initializer_matches'] for x in result['records'])
    result['constructor_safety_cleared'] = False
    result['full_public_denominator_known'] = False
    result['complete'] = True
    result['phase'] = 'complete_metadata_only'
except BaseException as error:
    result['error_type'] = type(error).__name__
    result['traceback'] = traceback.format_exc()
finally:
    signal.alarm(0)
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
if not result['complete']:
    raise SystemExit(1)
