"""SDK-free interruption controls for the exact package-import fence."""
from pathlib import Path
import hashlib,json,pkgutil,runpy,types
P=Path(__file__).parent
child=P/'qt_package_boundary_native.py'
fn=runpy.run_path(str(child))['observe_extension_prefix']
names=['Qt3DAnimation','Qt3DCore','Qt3DExtras','Qt3DInput','Qt3DLogic','Qt3DRender']
rows=[]
def exercise(case,change=None,fail_resolve=None,fail_import=None,bad_verify=None,expected_error=None):
    events=[];state={};snapshots=[];finder=object()
    infos=[pkgutil.ModuleInfo(finder,n,False) for n in names]+[pkgutil.ModuleInfo(finder,'QtAsyncio',True)]
    if change:change(infos)
    def iterator():
        for info in infos:
            events.append(('yield',info.name));yield info
        if len(infos)==7:
            events.append(('RESUMED_AFTER_PACKAGE',None));raise AssertionError('Package fence crossed')
    def persist():snapshots.append(json.loads(json.dumps(state)))
    def resolve(info,qualified,stage):
        events.append(('resolve',qualified))
        if info.name==fail_resolve:raise RuntimeError('injected resolver refusal')
        return {'path':qualified,'sha256':'test'}
    def load(qualified):
        events.append(('import',qualified))
        if qualified.endswith('.'+str(fail_import)):raise ImportError('injected import refusal')
        return types.ModuleType(qualified)
    def verify(qualified,pin,module):
        events.append(('verify',qualified));return pin,not qualified.endswith('.'+str(bad_verify))
    try:ret=fn(iterator(),names,'QtAsyncio',resolve,load,verify,state,persist)
    except BaseException as error:
        assert expected_error and type(error).__name__==expected_error,(case,type(error).__name__)
        outcome=type(error).__name__
    else:
        assert expected_error is None and ret.name=='QtAsyncio';outcome='return'
    assert not any(e[0]=='RESUMED_AFTER_PACKAGE' for e in events)
    assert not any(e[0]=='import' and e[1]=='PySide6.QtAsyncio' for e in events)
    assert snapshots and sum(e[0]=='yield' for e in events)<=7 and sum(e[0]=='import' for e in events)<=6
    attempts = len(state.get('extension_prefix',[])) + int('first_package_yield' in state)
    assert state['generator_resumptions_after_first_yield'] == max(attempts-1,0)
    rows.append(dict(case=case,passed=True,outcome=outcome,events=events,last_snapshot=snapshots[-1]))
exercise('six_extensions_then_package_fence')
exercise('unexpected_first_name',lambda x:x.__setitem__(0,pkgutil.ModuleInfo(object(),'Unexpected',False)),expected_error='AssertionError')
exercise('unexpected_mid_prefix_name',lambda x:x.__setitem__(3,pkgutil.ModuleInfo(object(),'Unexpected',False)),expected_error='AssertionError')
exercise('package_inside_extension_prefix',lambda x:x.__setitem__(2,pkgutil.ModuleInfo(object(),names[2],True)),expected_error='AssertionError')
exercise('unexpected_first_package',lambda x:x.__setitem__(6,pkgutil.ModuleInfo(object(),'OtherPackage',True)),expected_error='AssertionError')
exercise('nonpackage_at_fence',lambda x:x.__setitem__(6,pkgutil.ModuleInfo(object(),'QtAsyncio',False)),expected_error='AssertionError')
exercise('resolver_refuses_second',fail_resolve=names[1],expected_error='RuntimeError')
exercise('qualified_import_refuses_third',fail_import=names[2],expected_error='ImportError')
exercise('loaded_provider_mismatch',bad_verify=names[4],expected_error='AssertionError')
exercise('early_exhaustion',lambda x:x.__delitem__(slice(2,None)),expected_error='StopIteration')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(actor='root',role='pilot',passed=True,controlled_cases=len(rows),child_sha256=sha(child),controls_sha256=sha(__file__),rows=rows,limits='SDK-free injected iteration/import boundaries only;no SDK/native execution,initializer safety or public-owner proof.')
(P/'qt-package-boundary-controls-20261210.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(passed=True,controlled_cases=len(rows))))
