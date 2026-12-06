"""Finite synchronous PDG timer exercise; never start a worker thread."""
import hashlib
import inspect
import json
from pathlib import Path
import resource
import signal
import sys
import threading
import traceback
from types import MappingProxyType

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import pdg.utils


def expired(signum, frame):
    raise TimeoutError('PDG timer exercise exceeded 30 seconds')


signal.signal(signal.SIGALRM, expired)
signal.alarm(30)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'observations': [], 'negative_observations': [], 'newly_typed': 0,
          'worker_thread_started': False}
scene_before = tuple(hou.node('/obj').children())
contexts_before = tuple(sorted(pdg.GraphContext.names()))
threads_before = tuple(threading.enumerate())
timers = []
try:
    assert hou.applicationVersion() == (22, 0, 508)
    assert pdg.utils.timer_base_cls is threading.Timer
    assert pdg.utils.TickTimer.__bases__ == (threading.Timer,)
    result['base_signature'] = str(inspect.signature(threading.Timer.__init__))
    calls = []
    def callback(*args, **kwargs):
        calls.append((args, kwargs))
        timer.cancel()
        return {'count': len(calls)}
    args = (7, {'nested': {'count': 7}})
    kwargs = MappingProxyType({'label': 'checked'})
    timer = pdg.utils.TickTimer(interval=0, function=callback, args=args, kwargs=kwargs)
    timers.append(timer)
    assert timer.interval == 0 and timer.function is callback
    assert timer.args is args and timer.kwargs is kwargs and timer.daemon is True
    timer.run()
    assert len(calls) == 1 and calls[0] == (args, dict(kwargs))
    assert timer.finished.is_set() and not timer.is_alive()
    result['observations'].append({'case': 'synchronous callback', 'calls': len(calls),
        'arguments_forwarded': True, 'argument_identities_preserved': True,
        'daemon': timer.daemon, 'finished': timer.finished.is_set()})
    for values in ([], [3]):
        owned = pdg.utils.TickTimer(0, callback, values, None)
        timers.append(owned)
        assert owned.args is values and owned.kwargs == {} and owned.daemon
    owned = pdg.utils.TickTimer(0, callback, None, None)
    timers.append(owned)
    assert owned.args == [] and owned.kwargs == {}
    for case, invoke in (
        ('missing function', lambda: pdg.utils.TickTimer(0)),
        ('unknown keyword', lambda: pdg.utils.TickTimer(0, callback, unexpected=True)),
    ):
        try:
            invoke()
        except TypeError as error:
            result['negative_observations'].append({'case': case, 'exception': type(error).__name__, 'message': str(error)})
        else:
            raise AssertionError(case + ' unexpectedly accepted')
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    for owned in timers:
        owned.cancel()
    signal.alarm(0)
    result['cleanup_all_timers_cancelled'] = all(t.finished.is_set() and not t.is_alive() for t in timers)
    result['cleanup_preserved_threads'] = tuple(threading.enumerate()) == threads_before
    result['cleanup_preserved_scene'] = tuple(hou.node('/obj').children()) == scene_before
    result['cleanup_preserved_contexts'] = tuple(sorted(pdg.GraphContext.names())) == contexts_before
    result['complete'] = result['complete'] and all(result[k] for k in ('cleanup_all_timers_cancelled', 'cleanup_preserved_threads', 'cleanup_preserved_scene', 'cleanup_preserved_contexts'))
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
