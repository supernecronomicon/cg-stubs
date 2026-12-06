"""Observe owned Future and Task results without subprocess or external services."""
import asyncio
import hashlib
import json
from pathlib import Path
import resource
import signal
import sys
import traceback
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import hou
import pdg
import haio

def expired(signum,frame):
    raise TimeoutError('Owned generic result exercise exceeded90seconds')
signal.signal(signal.SIGALRM,expired)
signal.alarm(90)
out=Path(sys.argv[1])
r={'complete':False,'runtime_version':hou.applicationVersionString(),'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'observations':[],'newly_typed':0}
scene=tuple(hou.node('/obj').children())
contexts=tuple(sorted(pdg.GraphContext.names()))
loop=None
owned_loop=False
futures=[]
tasks=[]
class ProbeValue:
    pass
try:
    assert hou.applicationVersion()==(22,0,508) and not hou.isUIAvailable()
    assert haio.HoudiniEventLoop._HoudiniEventLoop__instance is None,'Do not mutate an existing loop'
    loop=haio.get_event_loop()
    owned_loop=True
    values=[23,'owned',{'answer':23},ProbeValue()]
    for value in values:
        future=loop.create_future()
        futures.append(future)
        assert isinstance(future,asyncio.Future) and future.get_loop() is loop and not future.done()
        try:
            future.result()
        except asyncio.InvalidStateError:
            pass
        else:
            raise AssertionError('Pending Future returned a result')
        assert future.set_result(value) is None
        assert future.done() and future.result() is value
        r['observations'].append({'case':'future','result_class':type(value).__name__,'identity_preserved':True,'pending_result_rejected':True,'owned_loop':True})
    async def returned(value):
        await asyncio.sleep(0)
        return value
    async def exercise():
        for value in values:
            task=loop.create_task(returned(value),name='owned_result')
            tasks.append(task)
            assert isinstance(task,asyncio.Task) and task.get_loop() is loop
            assert await asyncio.wait_for(asyncio.shield(task),5) is value
            r['observations'].append({'case':'task','result_class':type(value).__name__,'identity_preserved':True,'owned_loop':True})
    loop.run_until_complete(asyncio.wait_for(exercise(),15))
    assert all(t.done() and not t.cancelled() for t in tasks)
    assert not asyncio.all_tasks(loop)
    r['implementation_sha256']=hashlib.sha256(Path(haio.__file__).read_bytes()).hexdigest()
    r['complete']=True
except BaseException as error:
    r['fatal_type']=type(error).__name__
    r['fatal_traceback']=traceback.format_exc()
    traceback.print_exc()
finally:
    signal.alarm(0)
    errors=[]
    for future in futures:
        if not future.done():
            future.cancel()
    if owned_loop and loop is not None and not loop.is_running():
        try:
            async def drain():
                current=asyncio.current_task()
                pending={t for t in asyncio.all_tasks() if t is not current}
                for task in pending:
                    task.cancel()
                if pending:
                    done,pending=await asyncio.wait(pending,timeout=1)
                    for task in done:
                        if not task.cancelled():
                            task.exception()
                r['remaining_owned_tasks']=len(pending)
                if pending:
                    errors.append('Owned tasks remain after bounded drain')
            loop.run_until_complete(drain())
        except BaseException as error:
            errors.append(type(error).__name__)
        finally:
            try:
                loop.close()
                r['owned_loop_close_returned']=True
                r['owned_loop_not_running']=not loop.is_running()
                r['sdk_is_closed_flag_after_close']=loop.is_closed()
            except BaseException as error:
                errors.append(type(error).__name__)
    r['cleanup_errors']=errors
    r['owned_futures_finished']=all(f.done() for f in futures)
    r['owned_tasks_finished']=all(t.done() for t in tasks)
    r['cleanup_preserved_scene']=tuple(hou.node('/obj').children())==scene
    r['cleanup_preserved_contexts']=tuple(sorted(pdg.GraphContext.names()))==contexts
    r['complete']=r['complete'] and not errors and r.get('remaining_owned_tasks')==0 and all(r.get(k,False) for k in ['owned_loop_close_returned','owned_loop_not_running','owned_futures_finished','owned_tasks_finished','cleanup_preserved_scene','cleanup_preserved_contexts'])
    r['limits']=['Four Future and four ordinary Task results only; generic parameter inference is static evidence, not runtime type enforcement.','No cancellation/exception/custom Coroutine execution guarantee or subprocess retry. Explicit Coroutine yield/send compatibility is static only.','SDK loop close returns/stops but closed flag remains false; normal isolated child disposal closes finite lifetime boundary.']
    (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
