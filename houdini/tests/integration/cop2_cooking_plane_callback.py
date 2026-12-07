"""Owned PythonCook section; launcher supplies exact constants and shared payload_bytes."""
import array
import fcntl
import hashlib
import json
import struct
from pathlib import Path
import hou

FIXTURE_DIRECTORY = None
EXPECTED_TYPE = None
EXPECTED_NODE_PATHS = None
CASES = ('bytes', 'array', 'memoryview', 'text')
MAX_LOG_BYTES = 65536


def output_planes_to_cook(cop_node):
    return ('C', 'A')


def required_input_planes(cop_node, output_plane):
    return ()


def resolution(cop_node):
    return (1, 1)


def depth(cop_node, plane):
    return hou.imageDepth.Float32


def frame_range(cop_node):
    return None


def append_event(event):
    encoded = json.dumps(event, sort_keys=True, allow_nan=False)
    assert len(encoded.encode('utf-8')) <= 8192
    failure = event.get('event') == 'callback' and not event.get('complete', False)

    def first_failure(value):
        text = json.dumps(value, sort_keys=True, allow_nan=False)
        assert len(text.encode('utf-8')) <= 8192
        try:
            with (Path(FIXTURE_DIRECTORY) / 'callback-first-failure.json').open('x') as stream:
                stream.write(text)
        except FileExistsError:
            pass

    if failure:
        first_failure(event)
    with (Path(FIXTURE_DIRECTORY) / 'callbacks.jsonl').open('a+') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            stream.seek(0, 2)
            if stream.tell() + len(encoded.encode('utf-8')) + 1 > MAX_LOG_BYTES:
                if failure:
                    return False
                first_failure(dict(event, complete=False, error_type='CallbackLogCapacityExceeded'))
                raise RuntimeError('Callback log capacity exhausted')
            stream.write(encoded + '\n')
            stream.flush()
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
    return True


def cook(cop_node, plane, resolution):
    event = {'event': 'callback', 'complete': False, 'target_attempted': False,
             'plane_type': type(plane).__name__,
             'plane': plane if type(plane) is str and len(plane) <= 32 else None,
             'resolution_type': type(resolution).__name__}
    view = None
    try:
        assert isinstance(cop_node, hou.Cop2Node)
        assert cop_node.type().name() == EXPECTED_TYPE
        case = cop_node.userData('cg_stubs_case')
        phase = cop_node.userData('cg_stubs_phase')
        assert type(case) is str and case in CASES
        assert type(phase) is str and phase in ('preflight', 'target')
        path = cop_node.path()
        assert path == EXPECTED_NODE_PATHS[case]
        event.update(case=case, phase=phase, node=path)
        sequence_text = cop_node.userData('cg_stubs_callbacks')
        assert type(sequence_text) is str and sequence_text in tuple(str(i) for i in range(16))
        sequence = int(sequence_text) + 1
        cop_node.setUserData('cg_stubs_callbacks', str(sequence))
        event['sequence'] = sequence
        append_event(dict(event, event='callback_entry'))
        assert type(resolution) in (tuple, list) and len(resolution) == 2
        assert all(type(x) is int for x in resolution)
        event['resolution'] = list(resolution)
        assert tuple(resolution) == (1, 1) and type(plane) is str and plane in ('C', 'A')
        if plane == 'C':
            result = cop_node.setPixelsOfCookingPlane((0.0, 0.0, 0.0))
            event.update(helper='three_component_color_zero', returned_none=result is None)
            assert result is None
        elif phase == 'preflight':
            result = cop_node.setPixelsOfCookingPlane((0.0,))
            event.update(helper='one_component_alpha_zero', returned_none=result is None)
            assert result is None
        else:
            metadata_text = cop_node.userData('cg_stubs_preflight')
            assert type(metadata_text) is str and len(metadata_text) <= 2048
            metadata = json.loads(metadata_text)
            assert type(metadata) is dict and set(metadata) == {
                'resolution', 'alpha_component_count', 'depth', 'zero_pixels'}
            assert type(metadata['resolution']) is list and metadata['resolution'] == [1, 1]
            assert all(type(x) is int for x in metadata['resolution'])
            assert type(metadata['alpha_component_count']) is int and metadata['alpha_component_count'] == 1
            assert type(metadata['depth']) is str and metadata['depth'] == 'Float32'
            assert metadata['zero_pixels'] is True
            assert cop_node.userData('cg_stubs_target_calls') == '0'
            cop_node.setUserData('cg_stubs_target_calls', '1')
            assert struct.calcsize('=f') == 4
            raw = struct.pack('=f', 2.5)
            assert len(raw) == 4
            if case == 'bytes':
                value = raw
            elif case == 'array':
                value = array.array('B', raw)
            elif case == 'memoryview':
                view = memoryview(array.array('B', raw))
                value = view
            else:
                value = raw.decode('utf-8', 'surrogateescape')
            before = payload_bytes(value)
            assert before == raw
            event.update(input_type=type(value).__name__,
                         input_bytes=len(before), input_sha256=hashlib.sha256(before).hexdigest(),
                         preflight=metadata)
            append_event(dict(event, event='target_entry'))
            event['target_attempted'] = True
            result = cop_node.setPixelsOfCookingPlaneFromString(value)
            event.update(returned_none=result is None, input_preserved=payload_bytes(value) == before)
            assert result is None and event['input_preserved']
        event['complete'] = True
    except BaseException as error:
        event['error_type'] = type(error).__name__
        raise
    finally:
        if view is not None:
            event['view_release_attempted'] = True
            try:
                view.release()
                event['view_released'] = True
            except BaseException as error:
                event['complete'] = False
                event['view_release_error_type'] = type(error).__name__
                append_event(event)
                raise
        append_event(event)
