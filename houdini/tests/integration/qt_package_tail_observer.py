"""Bound the final two required wrapper packages and actual walker exhaustion."""
import pkgutil
import sys
import traceback


def resume_profiled(iterator,wanted,finder,observer,guard,result,persist,stage,capture_effects):
    original_error=None
    try:
        assert sys.getprofile() is None
        guard()
        stage['resumption_attempted']=True
        result['generator_resumptions_after_first_yield']+=1
        stage['iterator_exhausted']=False
        persist()
        sys.setprofile(observer)
        try:
            info=next(iterator)
        except StopIteration:
            stage['iterator_exhausted']=True
            persist()
        else:
            stage['next_yield']=dict(type=type(info).__name__)
            if type(info) is pkgutil.ModuleInfo:
                stage['next_yield'].update(name=info.name,is_package=info.ispkg,
                    finder_type=type(info.module_finder).__name__,finder_matches=info.module_finder is finder)
            persist()
        assert stage.get('profile_disabled_at_error_callback')
        assert len(stage.get('handled_errors',[]))==1
        assert len(stage.get('python_entries',[])) in (1,2)
        assert sum(row['globals_owner']=='feature' for row in stage['python_entries'])==1
        assert all(row['entry_checks_passed'] for row in stage['python_entries'])
        assert len(stage['python_returns'])==len(stage['python_entries'])
        assert all(row['returned_none'] for row in stage['python_returns'])
        if wanted is None:
            assert stage['iterator_exhausted'] and 'next_yield' not in stage
            return None
        assert not stage['iterator_exhausted']
        assert type(info) is pkgutil.ModuleInfo and info.name==wanted
        assert info.ispkg is True and info.module_finder is finder
        return info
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


def observe_tail(info,iterator,expected,finder,modules,resolve_provider,import_module,
                 verify_module,guard,find_spec,resume,result,persist):
    stage=result['final_package_tail']=dict(entries=[],complete=False,iterator_exhausted=False)
    initial_presence={pin['name']:'PySide6.'+pin['name'] in modules for pin in expected}
    for index,pin in enumerate(expected):
        row=dict(expected_name=pin['name'],yield_type=type(info).__name__,
            group_start_present=initial_presence[pin['name']],import_attempted=False,import_returned=False)
        stage['entries'].append(row)
        if type(info) is pkgutil.ModuleInfo:
            row.update(name=info.name,is_package=info.ispkg,finder_matches=info.module_finder is finder)
        persist()
        assert type(info) is pkgutil.ModuleInfo and info.name==pin['name']
        assert info.ispkg is True and info.module_finder is finder
        qualified='PySide6.'+info.name
        row['qualified_name']=qualified
        before_names=set(modules)
        original_error=None
        try:
            guard()
            row['provider']=resolve_provider(info,qualified,row)
            persist()
            assert row['provider']==dict(path=pin['path'],sha256=pin['sha256'])
            row['present_immediately_before_import']=qualified in modules
            prior=modules.get(qualified)
            guard()
            row['import_attempted']=True
            persist()
            module=import_module(qualified)
            row['import_returned']=True
            row['returned_module_is_registered']=modules.get(qualified) is module
            row['preexisting_identity_preserved']=not row['present_immediately_before_import'] or prior is module
            persist()
            actual,passed=verify_module(qualified,row['provider'],module,row)
            row.update(actual_provider=actual,provider_matches=passed)
            persist()
            assert passed and row['returned_module_is_registered'] and row['preexisting_identity_preserved']
            lookup=row['unqualified_resolution']=dict(name=info.name,module_present=info.name in modules,
                lookup_attempted=False,lookup_returned=False)
            persist()
            assert not lookup['module_present'],'Unexpected existing unqualified module;not executed'
            guard()
            lookup['lookup_attempted']=True
            persist()
            spec=find_spec(info.name)
            lookup.update(lookup_returned=True,spec_present=spec is not None)
            if spec is not None:
                lookup.update(loader_type=type(spec.loader).__name__,origin=spec.origin if type(spec.origin) is str else None)
            persist()
            assert spec is None,'Unexpected unqualified provider;not executed'
            row['resumption']={}
            wanted=expected[index+1]['name'] if index+1<len(expected) else None
            info=resume(iterator,pin['name'],wanted,row['resumption'])
        except BaseException as error:
            original_error=error
            row.update(exception_type=type(error).__name__,exception_text=str(error),exception_traceback=traceback.format_exc())
            persist()
            raise
        finally:
            added=set(modules)-before_names
            names=sorted(name for name in added if type(name) is str)
            row['module_additions']=dict(count=len(added),names=[name[:256] for name in names[:1024]],
                complete=len(added)==len(names) and len(names)<=1024 and all(len(name)<=256 for name in names),
                limit='Names only;not full transitive provider or native effect proof.')
            persist()
            if original_error is None:assert row['module_additions']['complete']
    assert info is None
    stage.update(complete=True,iterator_exhausted=True,child_tools_explicitly_requested=False,
        normal_wrapper_aliases_written=False,public_hou_qt_registration_observed=False)
    persist()


def retain_voidptr(modules,pin,verify_provider,namespace,record,persist):
    """Bind the existing native export before the support initializer executes."""
    module=modules['shiboken6.Shiboken']
    actual,passed=verify_provider('shiboken6.Shiboken',pin)
    record.update(provider=actual,provider_matches=passed,captured_before_support_import=True)
    persist()
    assert passed
    fields=namespace(module)
    record['export_present']='VoidPtr' in fields
    persist()
    assert record['export_present']
    export=fields['VoidPtr']
    record['export_type']=type(export).__name__
    record['export_invoked']=False
    persist()
    return module,export


def verify_voidptr(modules,support_module,retained,pin,verify_provider,namespace,record,persist):
    """Compare both current exports to the retained pre-import object."""
    assert retained is not None
    module,export=retained
    record['source_module_identity_preserved']=modules.get('shiboken6.Shiboken') is module
    persist()
    assert record['source_module_identity_preserved']
    actual,passed=verify_provider('shiboken6.Shiboken',pin)
    record.update(provider=actual,provider_matches=passed,
        original_export_preserved=namespace(module).get('VoidPtr') is export,
        support_export_is_retained=namespace(support_module).get('VoidPtr') is export,
        export_invoked=False)
    persist()
    return passed and record['original_export_preserved'] and record['support_export_is_retained']
