"""SDK-free dispatch, observation-bound and failure-retention controls."""
import ast
import gc
import hashlib
import json
from pathlib import Path
import traceback
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'crowds_bake_prototype_native.py'
tree = ast.parse(SOURCE.read_text())
functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name in ('dispatch', 'retain_string', 'retain_layer', 'snapshot', 'measure')]
assert len(functions) == 5
scope = {'hashlib': hashlib, 'gc': gc, 'traceback': traceback}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(SOURCE), 'exec'), scope)
actual_snapshot = scope['snapshot']
results = []


def check(name, assertion):
    assert assertion, name
    results.append({'name': name, 'passed': True})


for keyword, bake in ((False, False), (False, True), (True, False), (True, True)):
    captured = []
    def public(*args, **kwargs):
        captured.append((args, kwargs))
    stage, rule = object(), object()
    check(f'dispatch_return_{keyword}_{bake}', scope['dispatch'](public, stage, rule, bake, keyword) is None)
    args, kwargs = captured[0]
    expected = (stage, rule, '/Camera', (64, 48), 1.0, 0.1, False, bake, False, 1.0, '', '', '')
    names = ('stage', 'selection_rule', 'camera_path', 'resolution', 'lod_threshold',
             'offscreen_quality', 'optimize_identical_poses', 'bake_prototype_agents',
             'bake_all_agents', 'frame', 'prototype_material', 'instance_material', 'default_material')
    check(f'dispatch_positions_{keyword}_{bake}',
          not args and tuple(kwargs) == names and tuple(kwargs.values()) == expected and kwargs['bake_prototype_agents'] is bake
          if keyword else not kwargs and args == expected and args[7] is bake)

for text, accepted in (('owned', True), ('x' * 65536, True),
                       ('x' * 65537, False), ('é' * 32769, False), (b'bytes', False)):
    row = {}
    try:
        scope['retain_layer']('anon:owned', text, row)
        passed = True
    except AssertionError:
        passed = False
    check(f'layer_bound_{len(results)}', passed is accepted and row['complete'] is accepted)
    if type(text) is str and not accepted:
        check(f'oversize_retained_{len(results)}', row['text_truncated'] is True and
              row['text_bytes'] == len(text.encode()) and 'text' not in row and len(row['text_sha256']) == 64)

row = {}
try:
    scope['retain_layer'](object(), 'content', row)
except AssertionError:
    pass
check('opaque_identifier_safe_json', row == {'complete': False, 'identifier_type': 'object'}
      and bool(json.dumps(row, allow_nan=False)))


for failure in ('ordinary_export', 'fatal_export', 'opaque_identifier', 'opaque_text',
                'opaque_anonymous', 'opaque_reference', 'oversized_mapping', None):
    def export():
        if failure == 'ordinary_export':
            raise ValueError('Synthetic export failure')
        if failure == 'fatal_export':
            raise SystemExit('Synthetic fatal export failure')
        return object() if failure == 'opaque_text' else '#usda 1.0\n'
    identifier = object() if failure == 'opaque_identifier' else 'anon:root'
    layer = SimpleNamespace(identifier=identifier, ExportToString=export,
        anonymous=object() if failure == 'opaque_anonymous' else True,
        GetExternalReferences=lambda: [object()] if failure == 'opaque_reference' else [],
        subLayerPaths=[])
    stage = SimpleNamespace(GetUsedLayers=lambda: [layer], GetRootLayer=lambda: layer,
        GetSessionLayer=lambda: layer, GetEditTarget=lambda: SimpleNamespace(
            GetLayer=lambda: layer, GetMapFunction=lambda: 'x' * 4097
            if failure == 'oversized_mapping' else 'identity'))
    row = {}
    try:
        actual_snapshot(stage, row)
    except BaseException:
        pass
    check(f'actual_snapshot_safe_json_{failure}', bool(json.dumps(row, allow_nan=False)))
    check(f'actual_snapshot_completion_{failure}', row['complete'] is (failure is None))
    if failure in ('ordinary_export', 'fatal_export'):
        check(f'export_identity_retained_{failure}', row['layers'][0]['identifier'] == 'anon:root'
              and row['layers'][0]['stage'] == 'export'
              and row['layers'][0]['error_type'] == ('ValueError' if failure == 'ordinary_export' else 'SystemExit'))
    if failure == 'oversized_mapping':
        check('mapping_refusal_retained', row['edit_mapping_truncated'] is True
              and row['edit_mapping_bytes'] == 4097 and 'edit_mapping' not in row)


class Stage:
    @staticmethod
    def CreateInMemory():
        return Stage()
    def GetLayerStack(self):
        return [SimpleNamespace(identifier='anon:root'), SimpleNamespace(identifier='anon:session')]
    def DefinePrim(self, path, kind):
        return SimpleNamespace(GetTypeName=lambda: 'Camera')


for failure in ('selection', 'oversized_selection', 'before_snapshot', 'target', 'after_snapshot', 'return', 'cleanup', None):
    released = []
    snapshots = []
    def matches(**kwargs):
        assert kwargs['fallback_to_new_paths'] is False
        if failure == 'oversized_selection':
            return ['x' * 1025]
        return ['/Unexpected'] if failure == 'selection' else []
    def snapshot(stage, observed):
        snapshots.append(observed)
        observed.update(complete=False, retained='before judgment')
        if failure == ('before_snapshot' if len(snapshots) == 1 else 'after_snapshot'):
            raise ValueError('Synthetic snapshot failure')
        observed.update(complete=True, authored='unchanged')
    def target(*args, **kwargs):
        if failure == 'target':
            raise ValueError('Synthetic target failure')
        return 7 if failure == 'return' else None
    def find(identifier):
        released.append(identifier)
        if failure == 'cleanup' and len(released) == 1:
            raise ValueError('Synthetic first release check failure')
        return None
    scope['snapshot'] = snapshot
    row = {}
    scope['measure'](target, SimpleNamespace(LopSelectionRule=lambda pattern: SimpleNamespace(expandedPaths=matches)),
        SimpleNamespace(Stage=Stage), SimpleNamespace(Layer=SimpleNamespace(
            IsAnonymousLayerIdentifier=lambda x: x.startswith('anon:'), Find=find)), False, False, row)
    check(f'failure_completion_{failure}', row['complete'] is (failure is None))
    check(f'independent_releases_{failure}', released == ['anon:root', 'anon:session'])
    check(f'target_attempt_retained_{failure}', row['target_attempted'] is
          (failure not in ('selection', 'oversized_selection', 'before_snapshot')))
    check(f'measure_safe_json_{failure}', bool(json.dumps(row, allow_nan=False)))
    if failure in ('before_snapshot', 'after_snapshot'):
        key = 'before' if failure == 'before_snapshot' else 'after'
        check(f'partial_snapshot_retained_{failure}', row[key]['retained'] == 'before judgment' and row[key]['complete'] is False)

report = {'passed': True, 'controls': results, 'count': len(results),
          'exercise_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'controls_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'native_runs': 0, 'sdk_imports': 0,
          'limits': 'Synthetic observation/dispatch/failure controls, not SDK behavior or native acceptance.'}
# Portable controls report results without modifying tracked evidence.
print(json.dumps({'passed': True, 'count': len(results)}))
