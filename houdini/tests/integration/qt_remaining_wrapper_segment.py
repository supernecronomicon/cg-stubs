"""Observe the finite remaining wrapper extension attempts, without wrapper aliases."""
import pkgutil
import traceback


def observe_segment(info, iterator, expected, fence_name, finder, modules,
                    resolve_provider, import_module, verify_module, guard, result, persist, fence_is_package=True, result_key='remaining_extension_segment'):
    stage = result[result_key] = dict(entries=[], complete=False,
        explicit_import_attempts=0, explicit_import_returns=0, deferred_skips=0,
        next_attempts=0, fence_import_requested=False,
        fence_scope='This segment only;later separately recorded segments may import that boundary.')
    group_start = {row['name']: 'PySide6.' + row['name'] in modules for row in expected}
    start_names = set(modules)
    original_error = None

    def additions(names_before):
        added = set(modules) - names_before
        names = sorted(name for name in added if type(name) is str)
        return dict(count=len(added), names=[name[:256] for name in names[:1024]],
            nonstring_key_count=len(added)-len(names),
            complete=len(added)==len(names) and len(names)<=1024 and all(len(name)<=256 for name in names),
            limit='Names only; not complete transitive provider or native effect proof.')

    try:
        for index, pin in enumerate(expected):
            row = dict(expected_name=pin['name'], yield_type=type(info).__name__,
                import_attempted=False, import_returned=False,
                group_start_present=group_start[pin['name']])
            stage['entries'].append(row)
            if type(info) is pkgutil.ModuleInfo:
                row.update(name=info.name, is_package=info.ispkg,
                    finder_type=type(info.module_finder).__name__, finder_matches=info.module_finder is finder)
            persist()
            assert type(info) is pkgutil.ModuleInfo and info.name==pin['name']
            assert info.ispkg is False and info.module_finder is finder
            qualified = 'PySide6.'+info.name
            row['qualified_name'] = qualified
            guard()
            row['provider'] = resolve_provider(info, qualified, row)
            persist()
            assert row['provider']==dict(path=pin['path'],sha256=pin['sha256'])
            row['present_immediately_before_import'] = qualified in modules
            prior = modules.get(qualified)
            if info.name=='QtWebView':
                row['deferred_skip']=True
                stage['deferred_skips']+=1
                persist()
            else:
                before_names=set(modules)
                import_error=None
                try:
                    guard()
                    row['import_attempted']=True
                    if index==0 and 'resumption' in result:
                        result['resumption']['next_yield_import_attempted_by_later_segment']=True
                    stage['explicit_import_attempts']+=1
                    persist()
                    try:
                        module=import_module(qualified)
                    except BaseException as error:
                        row.update(exception_type=type(error).__name__,exception_text=str(error),
                            exception_traceback=traceback.format_exc())
                        persist()
                        raise
                    row['import_returned']=True
                    stage['explicit_import_returns']+=1
                    row['returned_module_is_registered']=modules.get(qualified) is module
                    row['preexisting_identity_preserved']=not row['present_immediately_before_import'] or prior is module
                    persist()
                    actual,passed=verify_module(qualified,row['provider'],module)
                    row.update(actual_provider=actual,provider_matches=passed)
                    persist()
                    assert passed and row['returned_module_is_registered'] and row['preexisting_identity_preserved']
                except BaseException as error:
                    import_error=error
                    raise
                finally:
                    row['module_additions']=additions(before_names)
                    persist()
                    if import_error is None:assert row['module_additions']['complete']
            guard()
            row['next_attempted']=True
            stage['next_attempts']+=1
            result['generator_resumptions_after_first_yield']=result.get('generator_resumptions_after_first_yield',0)+1
            persist()
            info=next(iterator)
            row['next_yield']=dict(type=type(info).__name__)
            if type(info) is pkgutil.ModuleInfo:
                row['next_yield'].update(name=info.name,is_package=info.ispkg,
                    finder_type=type(info.module_finder).__name__,finder_matches=info.module_finder is finder)
            persist()
            wanted=expected[index+1]['name'] if index+1<len(expected) else fence_name
            assert type(info) is pkgutil.ModuleInfo and info.name==wanted and info.module_finder is finder
            assert info.ispkg is (index+1==len(expected) and fence_is_package)
        stage['fence']=dict(name=info.name,is_package=info.ispkg,import_requested=False,resumed_after_fence=False)
        stage['complete']=True
        persist()
        return info
    except BaseException as error:
        original_error=error
        stage.update(exception_type=type(error).__name__,exception_text=str(error),exception_traceback=traceback.format_exc())
        persist()
        raise
    finally:
        stage['module_additions']=additions(start_names)
        persist()
        if original_error is None:assert stage['module_additions']['complete']
