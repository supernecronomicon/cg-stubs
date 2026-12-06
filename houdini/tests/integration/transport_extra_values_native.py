"""Read metadata from an owned real headless IPv4 transport, then close it."""
import asyncio
import errno
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import socket
import sys
import traceback
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg
import haio

def expired(signum, frame):
    raise TimeoutError('Owned metadata transport exceeded90seconds')
signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
out = Path(sys.argv[1])
r = {'complete': False, 'runtime_version': hou.applicationVersionString(), 'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'observations': [], 'newly_typed': 0}
scene = tuple(hou.node('/obj').children())
contexts = tuple(sorted(pdg.GraphContext.names()))
loop = None
owned_loop = False
listener = None
client = None
peer = None
transport = None
lost = None
class ProbeValue:
    pass
class OwnedProtocol(asyncio.Protocol):
    def connection_made(self, value):
        self.transport = value
    def connection_lost(self, error):
        if not lost.done():
            lost.set_result(error)
try:
    assert hou.applicationVersion() == (22, 0, 508) and not hou.isUIAvailable()
    prior_loop = haio.HoudiniEventLoop._HoudiniEventLoop__instance
    assert prior_loop is None, 'Existing loop is a prerequisite boundary; do not mutate or close it'
    loop = haio.get_event_loop()
    owned_loop = True
    assert type(loop) is haio.HoudiniEventLoop and not loop.is_running() and not loop.is_closed()
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.settimeout(3)
    listener.bind(('127.0.0.1', 0))
    listener.listen(1)
    address = listener.getsockname()
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(3)
    client.connect(address)
    peer, accepted_address = listener.accept()
    client_address = client.getsockname()
    assert accepted_address == client_address and client.getpeername() == peer.getsockname() == address
    listener.close()
    assert listener.fileno() == -1
    client.setblocking(False)
    old_fd = client.fileno()
    lost = loop.create_future()
    protocol = OwnedProtocol()
    async def exercise():
        global transport
        transport, actual_protocol = await loop.create_connection(lambda: protocol, sock=client)
        assert type(transport) is haio.AsyncioTransport and actual_protocol is protocol and protocol.transport is transport
        metadata = transport.get_extra_info('socket')
        assert type(metadata) is haio.TransportSocket and metadata.fileno() == old_fd
        assert transport.get_extra_info('sockname') == client_address
        assert transport.get_extra_info('peername') == address
        assert transport.get_extra_info('sockname', 7) == client_address
        assert transport.get_extra_info('typing_missing') is None
        r['observations'].append({'case': 'actual socket metadata', 'type': type(metadata).__name__, 'socket_family': int(metadata.family), 'sockname': list(client_address), 'peername': list(address), 'existing_key_overrides_integer_default': True})
        for value in [7, 'checked', {'answer': 23}, ProbeValue()]:
            actual = transport.get_extra_info('typing_missing', value)
            assert actual is value
            r['observations'].append({'case': 'missing arbitrary default', 'type': type(value).__name__, 'same_identity': True, **({'value': value} if type(value) in (int, str, dict) else {})})
        transport.close()
        assert await asyncio.wait_for(lost, 5) is None
        assert transport.is_closed() and transport.is_closing() and client.fileno() == -1
        try:
            os.fstat(old_fd)
        except OSError as error:
            assert error.errno == errno.EBADF
        else:
            raise AssertionError('Owned transport descriptor remains open')
        r['actual_transport_closed'] = True
        r['python_socket_detached_boost_descriptor_closed'] = True
    loop.run_until_complete(asyncio.wait_for(exercise(), 12))
    assert not asyncio.all_tasks(loop)
    r['no_owned_tasks_remain'] = True
    r['implementation_sha256'] = hashlib.sha256(Path(haio.__file__).read_bytes()).hexdigest()
    r['listener_closed_before_transport'] = True
    r['complete'] = True
except BaseException as error:
    r['fatal_type'] = type(error).__name__
    r['fatal_traceback'] = traceback.format_exc()
    traceback.print_exc()
finally:
    try:
        if transport is not None and not transport.is_closed():
            transport.close()
        if owned_loop and loop is not None and not loop.is_running():
            if lost is not None and not lost.done():
                try:
                    loop.run_until_complete(asyncio.wait_for(lost, 5))
                except BaseException:
                    r['cleanup_connection_lost_failed'] = True
            async def drain_owned_tasks():
                current = asyncio.current_task()
                pending = {task for task in asyncio.all_tasks() if task is not current}
                for task in pending:
                    task.cancel()
                if pending:
                    await asyncio.gather(*pending, return_exceptions=True)
            loop.run_until_complete(drain_owned_tasks())
            loop.close()
            r['owned_loop_close_returned'] = True
            r['owned_loop_is_closed_after_close'] = loop.is_closed()
            r['owned_loop_not_running_after_close'] = not loop.is_running()
    except BaseException as error:
        r['cleanup_fatal_type'] = type(error).__name__
        r['cleanup_traceback'] = traceback.format_exc()
        r['complete'] = False
    finally:
        close_errors = []
        for value in (listener, client, peer):
            if value is not None:
                try:
                    value.close()
                except BaseException as error:
                    close_errors.append(type(error).__name__)
        r['endpoint_close_errors'] = close_errors
        r['owned_python_sockets_closed'] = all(value is None or value.fileno() == -1 for value in (listener, client, peer))
        r['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene
        r['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts
        r['complete'] = r['complete'] and not close_errors and not r.get('cleanup_connection_lost_failed', False) and all(r.get(k, False) for k in ['actual_transport_closed','no_owned_tasks_remain','owned_loop_close_returned','owned_loop_not_running_after_close','owned_python_sockets_closed','cleanup_preserved_scene','cleanup_preserved_contexts'])
        r['limits'] = ['One owned loopback TCP transport; no AF_UNIX, TLS, external peers or persistent servers.', 'Metadata/default cases only; no general key schema, concurrent transport or generic-default result promise.', 'Owned singleton close returned and loop stopped; SDK is_closed remains false after its effective close implementation. No flag repair or general loop-lifetime guarantee; normal isolated child exit disposes remaining internals.']
        signal.alarm(0)
        (out / 'native.json').write_text(json.dumps(r, indent=2) + '\n')
