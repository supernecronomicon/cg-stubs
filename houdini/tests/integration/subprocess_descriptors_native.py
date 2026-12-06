"""Exercise actual owned subprocesses through haio's constructor chain."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import sys
import traceback
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg
import haio

def expired(signum, frame):
    raise TimeoutError('Owned subprocess exercise exceeded90seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete':False,'runtime_version':hou.applicationVersionString(),'exercise_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'observations':[],'newly_typed':0}
scene = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))
loop = None
owned_loop = False
handles = []
transports = []
protocols = []
processes = []
previous_profile = sys.getprofile()
counts = {'BaseSubprocessTransport.__init__':0,'AsyncioSubprocessTransport.__init__':0,'HoudiniEventLoop.subprocess_exec':0,'HoudiniEventLoop.subprocess_shell':0}
codes = {getattr(getattr(haio,c),m).__code__:c+'.'+m for c,m in [('BaseSubprocessTransport','__init__'),('AsyncioSubprocessTransport','__init__'),('HoudiniEventLoop','subprocess_exec'),('HoudiniEventLoop','subprocess_shell')]}
def profile(frame, event, arg):
    if event == 'call' and frame.f_code in codes:
        counts[codes[frame.f_code]] += 1
    if event == 'return' and frame.f_code in codes and codes[frame.f_code].endswith('.__init__'):
        owner = frame.f_locals.get('self')
        process = vars(owner).get('_proc') if owner is not None else None
        if process is not None and not any(p is process for p in processes):
            processes.append(process)
            r.setdefault('owned_pids',[]).append(process.pid)
class OwnedProtocol(asyncio.SubprocessProtocol):
    def __init__(self):
        self.exited = loop.create_future()
        self.lost = loop.create_future()
        self.transport = None
    def connection_made(self, transport):
        self.transport = transport
    def process_exited(self):
        if not self.exited.done():
            self.exited.set_result(self.transport.get_returncode())
    def connection_lost(self, error):
        if not self.lost.done():
            self.lost.set_result(error)
try:
    assert hou.applicationVersion() == (22,0,508) and not hou.isUIAvailable()
    assert previous_profile is None, 'Do not replace an existing profiler'
    assert haio.HoudiniEventLoop._HoudiniEventLoop__instance is None, 'Do not mutate an existing loop'
    assert Path('/bin/true').is_file() and Path('/bin/sh').is_file()
    loop = haio.get_event_loop()
    owned_loop = True
    text = open(os.devnull,'w')
    handles.append(text)
    async def exercise():
        for kind in ['exec','shell']:
            def factory():
                protocol = OwnedProtocol()
                protocols.append(protocol)
                return protocol
            read_fd, write_fd = os.pipe()
            binary = os.fdopen(read_fd,'rb',buffering=0)
            handles.append(binary)
            writer = os.fdopen(write_fd,'wb',buffering=0)
            handles.append(writer)
            kwargs = dict(stdin=binary,stdout=text,stderr=-3,cwd=str(out),env={'TYPING_OWNED_CHILD':'probe'},close_fds=True)
            if kind == 'exec':
                transport, protocol = await loop.subprocess_exec(factory,'/home/houdini/houdini-stubs-prototype-work/upstream-integration-20261203/candidate/houdini/.venv/bin/python','-I','-c','import os; os.read(0, 1)',**kwargs)
            else:
                transport, protocol = await loop.subprocess_shell(factory,'read owned; exit 0',**kwargs)
            transports.append(transport)
            assert any(p is transport.get_extra_info('subprocess') for p in processes)
            binary.close()
            assert writer.write(b'ready\n') == 6
            writer.close()
            assert type(transport) is haio.AsyncioSubprocessTransport and isinstance(protocol,OwnedProtocol)
            assert await asyncio.wait_for(asyncio.shield(protocol.exited),5) == 0
            assert await asyncio.wait_for(asyncio.shield(protocol.lost),5) is None
            assert transport.get_returncode() == 0
            transport.close()
            assert transport.is_closing()
            r['observations'].append({'case':kind,'returncode':0,'actual_transport':'AsyncioSubprocessTransport','protocol_factory_type_preserved':True,'binary_stdin_text_stdout_integer_stderr':True,'cwd_env_close_fds_forwarded':True,'owned_input_handshake_before_exit':True,'process_captured_before_public_await_return':True,'connection_lost':True,'closed':True})
    sys.setprofile(profile)
    loop.run_until_complete(asyncio.wait_for(exercise(),20))
    sys.setprofile(previous_profile)
    assert all(v > 0 for v in counts.values())
    assert not asyncio.all_tasks(loop)
    r['actual_constructor_method_call_counts'] = counts
    r['implementation_sha256'] = hashlib.sha256(Path(haio.__file__).read_bytes()).hexdigest()
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    signal.alarm(0)
    sys.setprofile(previous_profile)
    cleanup_errors = []
    for process in processes:
        try:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)
        except BaseException as error:
            cleanup_errors.append({'phase':'owned process fallback reap','type':type(error).__name__})
    r['all_owned_popen_children_reaped'] = all(p.returncode is not None for p in processes)
    if owned_loop and loop is not None and not loop.is_running():
        for protocol in protocols:
            try:
                transport = protocol.transport
                if transport is not None:
                    if transport.get_returncode() is None:
                        transport.kill()
                    if not protocol.exited.done():
                        loop.run_until_complete(asyncio.wait_for(asyncio.shield(protocol.exited),5))
                    assert not protocol.exited.cancelled() and protocol.exited.done()
                    assert transport.get_returncode() is not None
                    transport.close()
                    if not protocol.lost.done():
                        loop.run_until_complete(asyncio.wait_for(asyncio.shield(protocol.lost),5))
                    assert not protocol.lost.cancelled() and protocol.lost.done()
            except BaseException as error:
                cleanup_errors.append({'phase':'owned process','type':type(error).__name__})
        try:
            async def drain():
                current = asyncio.current_task()
                pending = {t for t in asyncio.all_tasks() if t is not current}
                for task in pending:
                    task.cancel()
                if pending:
                    done, pending = await asyncio.wait(pending,timeout=1)
                    for task in done:
                        if not task.cancelled():
                            task.exception()
                r['owned_tasks_remaining_after_bounded_drain'] = len(pending)
                if pending:
                    cleanup_errors.append({'phase':'bounded task drain','type':'PendingTasks'})
            loop.run_until_complete(drain())
            r['all_owned_processes_reaped'] = all(p.transport is not None and p.transport.get_returncode() is not None and p.exited.done() and not p.exited.cancelled() for p in protocols)
            r['all_owned_transports_closed'] = all(p.transport is not None and p.transport.is_closing() and p.lost.done() and not p.lost.cancelled() for p in protocols)
        except BaseException as error:
            cleanup_errors.append({'phase':'owned task drain','type':type(error).__name__})
        finally:
            try:
                loop.close()
                r['owned_loop_close_returned'] = True
                r['owned_loop_not_running'] = not loop.is_running()
                r['sdk_is_closed_flag_after_close'] = loop.is_closed()
            except BaseException as error:
                cleanup_errors.append({'phase':'owned loop close','type':type(error).__name__})
    for handle in handles:
        try:
            handle.close()
        except BaseException as error:
            cleanup_errors.append({'phase':'owned handle close','type':type(error).__name__})
    r['cleanup_errors'] = cleanup_errors
    r['all_owned_handles_closed'] = all(h.closed for h in handles)
    r['profiler_restored'] = sys.getprofile() is previous_profile
    r['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
    r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
    r['complete'] = r['complete'] and not cleanup_errors and all(r.get(k,False) for k in ['all_owned_popen_children_reaped','all_owned_processes_reaped','all_owned_transports_closed','owned_loop_close_returned','owned_loop_not_running','all_owned_handles_closed','profiler_restored','cleanup_preserved_scene','cleanup_preserved_contexts'])
    (out/'native.json').write_text(json.dumps(r,indent=2)+'\n')
