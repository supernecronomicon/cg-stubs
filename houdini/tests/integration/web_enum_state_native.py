"""Observe owned enum state only; never mutate an exported constant or load pickle data."""
import json
import hashlib
from pathlib import Path
import resource
import signal
import sys
import traceback

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
import hou
import _hwebserver


def expired(signum, frame):
    raise TimeoutError('Enum state observations exceeded 90 seconds')


def plain(value):
    if value is None or type(value) in (str, int, bool, float):
        return {'kind': type(value).__name__, 'value': value}
    if type(value) is tuple and all(item is None or type(item) in (str, int, bool, float) for item in value):
        return {'kind': 'tuple', 'items': [plain(item) for item in value]}
    return {'kind': type(value).__module__ + '.' + type(value).__qualname__, 'supported_plain_shape': False}


classes = [
    (_hwebserver.HTTPStatus, 'Accepted', 'hou.webServer.HTTPStatus'),
    (_hwebserver.webServerSeverity, 'AbortSeverity', 'hou.webServer.webServerSeverity'),
    (_hwebserver.webServerVerbosity, 'High', 'hou.webServer.webServerVerbosity')
]

expected_constant_names = {'HTTPStatus': ['Accepted', 'BadGateway', 'BadRequest', 'Conflict', 'Continue', 'Created', 'ExpectationFailed', 'Forbidden', 'Found', 'GatewayTimeout', 'Gone', 'HeaderFieldsTooLarge', 'InternalServerError', 'LegalReasons', 'LengthRequired', 'MethodNotAllowed', 'MovedPermanently', 'MultipleChoice', 'NetworkAuthRequired', 'NoContent', 'NonAuthoritativeInfo', 'NotAcceptable', 'NotFound', 'NotImplemented', 'NotModified', 'Null', 'Ok', 'PartitionContent', 'PayloadLarge', 'PaymentRequired', 'PermRedirect', 'PreconditionFailed', 'PreconditionRequired', 'ProxyAuthRequired', 'RangeNotSatisfiable', 'RequestTimeout', 'ResetContent', 'SeeOther', 'ServiceUnavailable', 'SwitchProtocol', 'TempRedirect', 'TooEarly', 'TooManyRequests', 'URITooLong', 'Unauthorized', 'UnprocessableEntity', 'UnsupportedMedia', 'UpgradeRequired', 'VersionNotSupported'], 'webServerSeverity': ['AbortSeverity', 'FatalSeverity', 'MessageSeverity', 'PromptSeverity', 'WarningSeverity'], 'webServerVerbosity': ['High', 'Low', 'Medium']}


def snapshot():
    return {cls.__name__: {name: {'binding': id(value), 'integer': int(value)}
                          for name, value in vars(cls).items() if type(value) is cls}
            for cls, _, _ in classes}


signal.signal(signal.SIGALRM, expired)
signal.alarm(90)
output = Path(sys.argv[1])
result = {'complete': False, 'runtime_version': hou.applicationVersionString(),
          'exercise_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'methods': [], 'classes': [], 'newly_typed': 0}
before_scene = tuple(hou.node('/obj').children())
before_constants = None
try:
    assert hou.applicationVersion() == (22, 0, 508)
    before_constants = snapshot()
    assert all(set(names) <= set(before_constants[name])
               for name, names in expected_constant_names.items())
    all_constants = [value for enum_class, _, _ in classes
                     for value in vars(enum_class).values() if type(value) is enum_class]
    result['constant_bindings_checked'] = len(all_constants)
    assert len(all_constants) == sum(len(items) for items in before_constants.values())
    for cls, constant_name, public in classes:
        group = {'public_class': public, 'canonical_class': cls.__module__ + '.' + cls.__qualname__,
                 'constructed_from': constant_name, 'aliases_no_public_constant': False,
                 'alternative_inputs': [], 'owned_state_restored': False}
        result['classes'].append(group)
        try:
            constants = [value for value in vars(cls).values() if type(value) is cls]
            constant = vars(cls)[constant_name]
            value = cls(int(constant))
            owned = type(value) is cls and all(value is not item for item in all_constants)
            group['aliases_no_public_constant'] = owned
        except TimeoutError:
            raise
        except Exception as error:
            group['constructor_failure_type'] = type(error).__name__
            result['methods'].extend({'historical_identity':public+'.'+name, 'gate_passed':False,
                                      'unsupported':'Construction failed before target call'}
                                     for name in ('__repr__','__str__','__getstate__','__setstate__'))
            continue
        state = None
        state_record = None
        for name, call in [('__repr__', lambda: repr(value)), ('__str__', lambda: str(value)),
                           ('__getstate__', lambda: value.__getstate__())]:
            row = {'historical_identity': public + '.' + name, 'gate_passed': False}
            try:
                observed = call()
                row['observed'] = plain(observed)
                if name == '__getstate__':
                    state = observed
                    state_record = plain(state)
                    row['gate_passed'] = True
                else:
                    row['gate_passed'] = type(observed) is str
            except TimeoutError:
                raise
            except Exception as error:
                row['failure_type'] = type(error).__name__
            result['methods'].append(row)
        setter = {'historical_identity': public + '.__setstate__', 'gate_passed': False}
        result['methods'].append(setter)
        if not owned:
            setter['unsupported'] = 'Constructed value aliases an exported constant; mutation refused'
            continue
        if state_record is None or state_record.get('supported_plain_shape') is False:
            setter['unsupported'] = 'Initial state unavailable or outside reviewed plain shape; mutation refused'
            continue
        initial_integer = int(value)
        try:
            returned = value.__setstate__(state)
            setter['roundtrip_result'] = plain(returned)
            setter['roundtrip_state'] = plain(value.__getstate__())
            setter['roundtrip_preserved'] = setter['roundtrip_state'] == state_record and int(value) == initial_integer
            setter['gate_passed'] = returned is None and setter['roundtrip_preserved']
            if setter['roundtrip_preserved']:
                for alternative in (None, 'invalid', ()):
                    observation = {'input': plain(alternative)}
                    try:
                        observation['result'] = plain(value.__setstate__(alternative))
                        observation['accepted'] = True
                    except TimeoutError:
                        raise
                    except Exception as error:
                        observation.update(accepted=False, failure_type=type(error).__name__)
                    finally:
                        value.__setstate__(state)
                    observation['owned_state_restored'] = plain(value.__getstate__()) == state_record and int(value) == initial_integer
                    group['alternative_inputs'].append(observation)
        except TimeoutError:
            raise
        except Exception as error:
            setter['failure_type'] = type(error).__name__
        finally:
            try:
                value.__setstate__(state)
                group['owned_state_restored'] = plain(value.__getstate__()) == state_record and int(value) == initial_integer
            except TimeoutError:
                raise
            except Exception as error:
                group['cleanup_failure_type'] = type(error).__name__
        setter['gate_passed'] = setter['gate_passed'] and group['owned_state_restored']
    assert len(result['methods']) == 12
    result['complete'] = True
except BaseException as error:
    result['fatal_type'] = type(error).__name__
    traceback.print_exc()
finally:
    signal.alarm(0)
    result['constants_before'] = before_constants
    try:
        result['constants_after'] = snapshot()
        result['constants_preserved'] = result['constants_after'] == before_constants
    except Exception as error:
        result['constants_preserved'] = False
        result['constant_check_failure_type'] = type(error).__name__
    result['scene_preserved'] = tuple(hou.node('/obj').children()) == before_scene
    result['target_invocation_gates_passed'] = sum(row['gate_passed'] for row in result['methods'])
    result['target_invocation_gates_total'] = 12
    result['complete'] = result['complete'] and result['constants_preserved'] and result['scene_preserved']
    (output / 'native.json').write_text(json.dumps(result, indent=2) + '\n')
