"""Finite feature/lazy-chain observation; native slots remain trusted SDK state."""
import hashlib
import json
import sys
import types
import ctypes
import pkgutil
import traceback
from pathlib import Path


def capture_import_identities(stage,original,builtins_module,label,persist):
    """Read metadata only; never invoke a described import callable."""
    namespace=vars(builtins_module)
    names=('__import__','__orig_import__','__feature_import__')
    row={'stage':label,'presence':{n:n in namespace for n in names},'callables':{},'relations':{}}
    stage.append(row);persist()
    values={n:namespace[n] for n in names if n in namespace}
    for n,value in dict(saved_startup_import=original,**values).items():
        item={'type':type(value).__name__};row['callables'][n]=item
        if type(value) is types.BuiltinFunctionType:
            item.update(name=value.__name__,module=value.__module__,self_type=type(value.__self__).__name__)
            accessor=ctypes.pythonapi.PyCFunction_GetFunction
            accessor.argtypes=[ctypes.py_object];accessor.restype=ctypes.c_void_p
            address=accessor(value)
            class DlInfo(ctypes.Structure):
                _fields_=[('filename',ctypes.c_char_p),('base',ctypes.c_void_p),('symbol',ctypes.c_char_p),('symbol_address',ctypes.c_void_p)]
            dladdr=ctypes.CDLL(None).dladdr
            dladdr.argtypes=[ctypes.c_void_p,ctypes.POINTER(DlInfo)];dladdr.restype=ctypes.c_int
            info=DlInfo();item['dladdr_return']=dladdr(address,ctypes.byref(info))
            if info.filename and info.base:
                path=Path(info.filename.decode()).resolve()
                item.update(provider_path=str(path),provider_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),entry_offset=hex(address-info.base))
        elif type(value) is types.FunctionType:
            code=value.__code__
            item.update(name=value.__name__,module=value.__module__,code_file=code.co_filename,
                code_name=code.co_name,code_bytes_sha256=hashlib.sha256(code.co_code).hexdigest(),globals_module=value.__globals__.get('__name__'))
        row['relations'][n+'_is_saved_startup_import']=value is original;persist()
    for a,b in (('__orig_import__','__import__'),('__orig_import__','__feature_import__'),('__import__','__feature_import__')):
        row['relations'][a+'_is_'+b]=a in values and b in values and values[a] is values[b]
    row['complete']=True;persist()


def bind_native_hook(original,builtins_module,pin,stage,persist):
    """Bind the actual feature/lazy chain; stored native fallback remains trusted SDK state."""
    namespace=vars(builtins_module)
    current=namespace['__import__'];lazy=namespace.get('__orig_import__')
    stage['hook_binding']=dict(original_retained=lazy is original,current_is_export=namespace.get('__feature_import__') is current,
        lazy_type=type(lazy).__name__,lazy_name=lazy.__name__ if type(lazy) is types.BuiltinFunctionType else None)
    persist()
    assert type(original) is types.BuiltinFunctionType and original.__name__=='__import__' and original.__self__ is builtins_module
    assert type(current) is types.BuiltinFunctionType and current.__name__=='__feature_import__' and current.__self__ is None
    assert type(lazy) is types.BuiltinFunctionType and lazy.__name__=='__lazy_import__' and lazy.__self__ is None
    assert current is namespace['__feature_import__'] and lazy is not current and lazy is not original
    stage['binding_metadata']=[]
    capture_import_identities(stage['binding_metadata'],original,builtins_module,'before_one_resumption',persist)
    actual=stage['binding_metadata'][0]['callables']
    for name,expected in (('saved_startup_import',pin['ordinary']),('__import__',pin['feature']),('__orig_import__',pin['lazy']),('__feature_import__',pin['feature'])):
        row=actual[name]
        assert row['provider_path']==expected['path'] and row['provider_sha256']==expected['sha256'] and row['entry_offset']==hex(expected['entry_offset'])
    stage['hook_binding'].update(exact_feature_and_lazy_entries_bound=True,
        limit='Exact native feature/lazy entries and retained startupordinary object. Native storedordinary pointer and callback slots remain trusted SDK state;no private slot reads or generic safety claim.')
    persist()



def code_digest(code):
    assert all(type(value) in (type(None), bool, int, float, str, bytes) for value in code.co_consts)
    constants=[dict(type=type(v).__name__,value=v.hex() if type(v) is bytes else v) for v in code.co_consts]
    payload=dict(bytes=code.co_code.hex(),constants=constants,names=code.co_names,
                 varnames=code.co_varnames,freevars=code.co_freevars,cellvars=code.co_cellvars)
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def make_entry_observer(stage, loader_globals, feature_globals, pins, allowed_direct_codes,
                        walker_code, persist, limit=4096):
    """Check observed Python bodies at entry; do not claim opaque C visibility."""
    stage.update(profile_events=0,python_entries=[],python_returns=[],profile_limit=limit)
    active={}
    def observer(frame,event,arg):
        stage['profile_events']+=1
        assert stage['profile_events']<=limit,'Profile event bound exceeded'
        if event not in ('call','return'):return
        code=frame.f_code
        namespace=frame.f_globals
        is_feature_name=code.co_name in ('feature_import','feature_imported')
        direct=frame.f_back is not None and frame.f_back.f_code is walker_code
        if event=='call' and (is_feature_name or direct and code not in allowed_direct_codes):
            row=dict(name=code.co_name,module=namespace.get('__name__'),file=code.co_filename,
                     globals_owner='loader' if namespace is loader_globals else 'feature' if namespace is feature_globals else 'unexpected')
            stage['python_entries'].append(row)
            persist()
            assert len(stage['python_entries'])<=8
            assert code.co_name=='feature_import','Unexpected Python callback before body'
            owner=row['globals_owner']
            assert owner in ('loader','feature')
            row['code_sha256']=code_digest(code)
            persist()
            assert row['code_sha256']==pins[owner]
            if owner=='loader':
                args=frame.f_locals['args']
                row['observed_name']=args[0] if type(args) is tuple and args and type(args[0]) is str else None
                persist()
                assert type(args) is tuple and args and args[0]=='QtAsyncio'
                # The bound wrapper overwrites this global before using it.
                # A native retained wrapper may outlive that global's first rebind.
                assert type(namespace['feature']) is types.ModuleType
                assert namespace['feature'].__dict__ is feature_globals
                target=feature_globals['feature_import']
                assert type(target) is types.FunctionType and target.__globals__ is feature_globals
                assert code_digest(target.__code__)==pins['feature']
            else:
                row['observed_name']=frame.f_locals.get('name') if type(frame.f_locals.get('name')) is str else None
                persist()
                assert frame.f_locals['name']=='QtAsyncio'
                assert type(namespace['pyside_feature_dict']) is dict
                assert namespace['sys'] is sys
                assert type(sys._getframe) is types.BuiltinFunctionType and sys._getframe.__name__=='_getframe'
            row['ordinary_name']='QtAsyncio'
            row['entry_checks_passed']=True
            active[id(frame)]=(code,row)
            persist()
        elif event=='return' and id(frame) in active:
            saved_code,row=active.pop(id(frame))
            assert saved_code is code
            stage['python_returns'].append(dict(name=code.co_name,owner=row['globals_owner'],
                                                returned_none=arg is None))
            persist()
            assert arg is None
    return observer


def make_import_error_callback(stage, observer_box, namespaces, persist):
    def onerror(name):
        error=sys.exception()
        current=sys.getprofile()
        owned=current is observer_box.get('observer') and current is not None
        if owned:sys.setprofile(None)
        stage['profile_disabled_at_error_callback']=owned
        row=dict(name=name,exception_type=type(error).__name__,exception_name=getattr(error,'name',None),
                 exception_text=str(error),exception_traceback=traceback.format_exc())
        stage.setdefault('handled_errors',[]).append(row)
        persist()
        if error is not None and not isinstance(error,ImportError):raise error
        assert owned and stage['resumption_attempted'] and len(stage['handled_errors'])==1
        assert name=='QtAsyncio' and type(error) is ModuleNotFoundError and error.name==name
        frames=[]
        tb=error.__traceback__
        while tb is not None and len(frames)<32:
            frames.append(dict(name=tb.tb_frame.f_code.co_name,module=tb.tb_frame.f_globals.get('__name__')))
            assert not any(tb.tb_frame.f_globals is namespace for namespace in namespaces)
            tb=tb.tb_next
        row.update(traceback_frames=frames,traceback_complete=tb is None,
                   no_feature_python_error_frames=True)
        persist()
        assert tb is None
    return onerror


def observe_resumption(iterator,finder,observer,onerror,guard_again,result,persist,capture_effects):
    stage=result['resumption']
    original_error=None
    try:
        assert sys.getprofile() is None,'Existing profile must not be replaced'
        guard_again()
        stage['resumption_attempted']=True
        result['generator_resumptions_after_first_yield']+=1
        for key in ('first_package_yield','qualified_package'):
            result[key]['generator_resumed_after_package']=True
        persist()
        guard_again()
        sys.setprofile(observer)
        info=next(iterator)
        # The expected ImportError callback removes only our own observer before
        # persisting diagnostics. No more import is attempted before next yield.
        stage['next_yield']=dict(type=type(info).__name__)
        if type(info) is pkgutil.ModuleInfo:
            stage['next_yield'].update(name=info.name,is_package=info.ispkg,
                finder_type=type(info.module_finder).__name__,finder_matches=info.module_finder is finder)
        persist()
        assert type(info) is pkgutil.ModuleInfo and info.name=='QtBluetooth' and info.ispkg is False and info.module_finder is finder
        assert len(stage['handled_errors'])==1 and stage['profile_disabled_at_error_callback']
        entries=stage['python_entries']
        assert sum(row['globals_owner']=='feature' for row in entries)==1
        assert 1<=len(entries)<=2 and all(row['entry_checks_passed'] for row in entries)
        assert len(stage['python_returns'])==len(entries) and all(row['returned_none'] for row in stage['python_returns'])
        stage['outcome']='observed_python_fallback_and_one_next_yield'
        persist()
    except BaseException as error:
        original_error=error
        stage.update(exception_type=type(error).__name__,exception_text=str(error),exception_traceback=traceback.format_exc())
        persist()
        raise
    finally:
        try:
            current=sys.getprofile()
            if current is observer:sys.setprofile(None)
            assert sys.getprofile() is None,'Unexpected profile replacement;not overwritten'
            stage['profile_restored']=True
            stage['module_additions']=capture_effects()
            persist()
            assert stage['module_additions']['complete']
        except BaseException as error:
            stage.update(finalization_error_type=type(error).__name__,original_error_preserved=original_error is not None)
            persist()
            if original_error is None:raise
