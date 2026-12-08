"""Saved-input checks: no Houdini runtime or production inventory needed."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'annotate'))
from compare_public_versions import compare, declaration_index, pinned_json, resolve, verified_method_aliases, loose_items


class PublicVersionsTest(unittest.TestCase):
    def test_explicit_class_type_aliases_resolve_without_new_declarations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / 'hou-stubs'
            package.mkdir()
            source = package / '__init__.pyi'
            source.write_text("""
from typing import TypeAlias as TA
import typing as t
class Backing:
    def read(self) -> bool: ...
class Public:
    Alias: TA = Backing
    Qualified: t.TypeAlias = Backing
    class NestedBacking:
        def read(self) -> int: ...
    Nested: TA = NestedBacking
    A: TA = B
    B: TA = A
    class Inner:
        Alias: TA = Backing
""")
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertEqual(len(declarations), 2)
            for name in ('Alias', 'Qualified', 'Inner.Alias'):
                self.assertEqual(resolve('hou.Public.' + name + '.read', declarations, aliases, stars),
                                 'hou.Backing.read')
            self.assertEqual(resolve('hou.Public.Nested.read', declarations, aliases, stars),
                             'hou.Public.NestedBacking.read')
            self.assertIsNone(resolve('hou.Public.A.read', declarations, aliases, stars))
            self.assertIsNone(resolve('hou.Public.B.read', declarations, aliases, stars))

    def test_identical_type_alias_imports_dominate_only_earlier_stars(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / 'hou-stubs'
            package.mkdir()
            source = package / '__init__.pyi'
            body = 'class Backing:\n def read(self) -> bool: ...\nclass Public:\n Alias: TypeAlias = Backing\n'
            prefix = 'from typing import TypeAlias\nfrom uncertain import *\nfrom typing import TypeAlias\n'
            source.write_text(prefix + body)
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertEqual(resolve('hou.Public.Alias.read', declarations, aliases, stars), 'hou.Backing.read')
            for extra in ('from uncertain import *\n', 'TypeAlias = other\n',
                          'if flag:\n from typing import TypeAlias\n'):
                source.write_text(prefix + extra + body)
                declarations, aliases, stars, _ = declaration_index(root)
                self.assertNotIn('hou.Public.Alias', aliases)

    def test_class_type_aliases_reject_ambiguous_bindings_and_expressions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / 'hou-stubs'
            package.mkdir()
            source = package / '__init__.pyi'
            header = 'from typing import TypeAlias\nclass Backing:\n def read(self) -> bool: ...\n'
            bodies = [
                'class Public:\n Alias: TypeAlias = factory()\n',
                'class Public:\n def local(self) -> bool: ...\n Alias: TypeAlias = local\n',
                'class Public:\n Alias: TypeAlias = Backing.read\n',
                'class Public:\n Alias: TypeAlias = list[Backing]\n',
                'class Public:\n if flag:\n  Alias: TypeAlias = Backing\n',
                'class Public:\n Alias: TypeAlias = Backing\n Alias: TypeAlias = Backing\n',
                'class Public:\n TypeAlias = other\n Alias: TypeAlias = Backing\n',
                'class Public:\n for TypeAlias in values: pass\n Alias: TypeAlias = Backing\n',
                'class Public:\n Alias: TypeAlias = Backing\n if flag:\n  Alias = other\n',
            ]
            for body in bodies:
                source.write_text(header + body)
                declarations, aliases, stars, _ = declaration_index(root)
                self.assertIsNone(resolve('hou.Public.Alias.read', declarations, aliases, stars))
            source.write_text('from typing import TypeAlias\ndef Backing() -> bool: ...\n'
                              'class Public:\n Alias: TypeAlias = Backing\n')
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertNotIn('hou.Public.Alias', aliases)
            source.write_text(header + 'from uncertain import *\nfrom typing import TypeAlias\n'
                              'class Public:\n Alias: TypeAlias = Backing\n')
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertNotIn('hou.Public.Alias', aliases)
            for replacement in ('TypeAlias = other\n', 'for TypeAlias in values: pass\n',
                                'from uncertain import *\n', 'Backing = other\n'):
                source.write_text(header + replacement + 'class Public:\n Alias: TypeAlias = Backing\n')
                declarations, aliases, stars, _ = declaration_index(root)
                self.assertIsNone(resolve('hou.Public.Alias.read', declarations, aliases, stars))

    def test_saved_class_type_alias_repair_preserves_existing_owner_totals(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/class-type-alias-evidence.json').read_text())
        self.assertTrue(evidence['complete'])
        self.assertTrue(evidence['declarations_unchanged'])
        self.assertEqual(len(evidence['added_aliases']), 9)
        self.assertEqual(len(evidence['unsupported_aliases']), 1)
        self.assertEqual(evidence['unsupported_aliases'][0]['identity'], 'hou.qt.TreeView')
        self.assertLess(evidence['unsupported_aliases'][0]['backing_class_line'],
                        evidence['unsupported_aliases'][0]['wildcard_import_line'])
        projections = [m for row in evidence['aliases'] for m in row['methods']]
        self.assertEqual(len(projections), 128)
        self.assertTrue(all(row['before'] is None and row['after'] == row['target_identity'] for row in projections))
        self.assertEqual(len(evidence['changed_loaded_rows']), 128)
        self.assertTrue(all(set(row['changes']) == {'route_target'} for row in evidence['changed_loaded_rows']))
        self.assertEqual(evidence['newly_resolved_existing_owner_candidates'], [])
        for key in ('before_summary', 'after_summary'):
            self.assertEqual(evidence[key]['resolved_sdk_declaration_owners'], 8848)
        self.assertEqual(evidence['before_summary']['resolved_owner_with_unresolved_exposed_route'], 7967)
        self.assertEqual(evidence['after_summary']['resolved_owner_with_unresolved_exposed_route'], 7839)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                      'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[field], 0)
        self.assertFalse(evidence['full_public_denominator_known'])
        for field in ('resolver_ref', 'test_ref', 'metadata_basis_ref', 'companion_basis_ref'):
            ref = evidence[field]
            content = ((root / ref['file']).read_bytes() if 'file' in ref else
                       subprocess.check_output(['git', 'show', ref['source_revision'] + ':houdini/' + ref['path']], cwd=root))
            self.assertEqual(hashlib.sha256(content).hexdigest(), ref['sha256'])

    def test_saved_map_summary_matches_rows_and_typing_evidence(self):
        root = Path(__file__).resolve().parents[2]
        report = json.loads((root / 'annotate/public-integration-map.json').read_text())
        rows = report['rows']
        self.assertEqual(report['mapping_counts'], dict(Counter(row['mapping_status'] for row in rows)))
        self.assertEqual(report['annotation_counts'], dict(Counter(row['annotation_status'] for row in rows)))
        by_identity = {row['historical_identity']: row for row in rows}
        new_targets = report['new_target_declarations']
        # New SDK declarations have no historical row; keep their cohort explicit.
        self.assertTrue(set(by_identity).isdisjoint(item['identity'] for item in new_targets))
        historical_owners = {row['target_identity'] for row in rows}
        by_identity.update({item['identity']: {
            'target_identity': item['identity'],
            'declaration_owner': item['declaration_owner'],
        } for item in new_targets})
        owners = set()
        for update in report['evidence_updates']:
            evidence = json.loads((root / update['file']).read_text())
            if evidence.get('newly_typed', 0):
                credited = {by_identity[name]['target_identity'] for name in evidence['functions']}
                self.assertNotIn(None, credited)
                self.assertEqual(evidence['newly_typed'], len(credited))
                owners.update(credited)
                # Resolve local names from each defining file, including package submodules.
                # A public alias must not hide a still-untyped canonical declaration.
                for name in evidence['functions']:
                    row = by_identity[name]
                    defining = Path(row['declaration_owner']['file'])
                    parts = defining.relative_to('stubs').parts
                    module = '.'.join((parts[0].removesuffix('-stubs'), *parts[1:])).removesuffix('.pyi').removesuffix('.__init__')
                    identity = row['target_identity']
                    self.assertTrue(identity.startswith(module + '.'))
                    local = identity[len(module) + 1:]
                    untyped = {item.split('  (', 1)[0].removeprefix('def ')
                               for item in loose_items((root / defining).read_text())
                               if item.startswith('def ')}
                    self.assertNotIn(local, untyped)
        expected = {
            'rows_with_linked_native_evidence': sum(bool(row['target_native_evidence_ref']) for row in rows),
            'rows_with_linked_installed_static_evidence': sum(bool(row['target_static_evidence_ref']) for row in rows),
            'newly_typed': len(owners),
            'newly_typed_historical_owners': len(owners & historical_owners),
            'newly_typed_new_target_owners': len(owners - historical_owners),
            'new_target_annotation_counts': dict(Counter(item['declaration_owner']['annotation_status'] for item in new_targets)),
            'new_target_with_linked_installed_static_evidence': sum(bool(item.get('target_static_evidence_ref')) for item in new_targets),
            'new_target_with_linked_native_evidence': sum(bool(item.get('target_native_evidence_ref')) for item in new_targets),
        }
        for field, count in expected.items():
            with self.subTest(field=field):
                self.assertEqual(report['target'][field], count)

        # Include current, preserved and mapping-only references without granting extra credit.
        def check_references(value):
            if isinstance(value, dict):
                if 'file' in value and 'sha256' in value:
                    path = root / value['file']
                    self.assertEqual(value['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
                for child in value.values():
                    check_references(child)
            elif isinstance(value, list):
                for child in value:
                    check_references(child)

        check_references(report)

    def test_remaining_typing_priority_preserves_zero_inherited_credit(self):
        root = Path(__file__).resolve().parents[2]
        audit = json.loads((root / 'tests/integration/remaining-typing-priority-evidence.json').read_text())
        frozen = json.loads((root / audit['owner_evidence_ref']['file']).read_text())
        owners = {row['historical_identity']: row for row in frozen['native_metadata']['rows']}
        rows = audit['rows']
        self.assertEqual(len(rows), 499)
        self.assertEqual(len({row['identity'] for row in rows}), 499)
        self.assertEqual(audit['classification_counts'], dict(Counter(row['classification'] for row in rows)))
        self.assertEqual(audit['classification_counts'], {
            'representation_return': 415, 'generated_record_contract': 60,
            'inherited_allocation_return': 3, 'inherited_asyncio_contract': 19,
            'inherited_object_lookup': 1, 'callable_variable_index_limit': 1})
        for row in rows:
            self.assertEqual(row['actual_owner'], owners[row['identity']].get('defining_class'))
            self.assertEqual(row['newly_typed'], 0)
            self.assertNotEqual(row['installed_attribute_type'], '"Any"')
            if row['classification'] == 'representation_return':
                self.assertIn('-> builtins.str', row['installed_attribute_type'])
            if row['classification'] == 'inherited_asyncio_contract':
                self.assertTrue(row['actual_owner'].startswith('asyncio.events.'))
            if row['classification'] == 'generated_record_contract':
                self.assertTrue(row['identity'].startswith('pdg.job.callbackserver.'))
                self.assertIn(row['identity'].rsplit('.', 1)[-1], ('__new__', '__replace__'))
        self.assertEqual(audit['installed_inspection']['identities_resolved'], 499)
        self.assertEqual(audit['installed_inspection']['errors'], 0)
        for field in ('newly_typed', 'existing_signature_improvements',
                      'property_annotation_improvements', 'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(audit[field], 0)
        for ref in ('owner_evidence_ref', 'exercise_ref'):
            self.assertEqual(audit[ref]['sha256'], hashlib.sha256((root / audit[ref]['file']).read_bytes()).hexdigest())
        # Preserve the inspected cohort after later deliveries change the current map.
        expressions = [line.removeprefix('reveal_type(').removesuffix(')')
                       for line in (root / audit['exercise_ref']['file']).read_text().splitlines()
                       if line.startswith('reveal_type(')]
        self.assertEqual(expressions, [row['identity'] for row in rows])

    def test_local_class_aliases_keep_module_scope_without_guessing_unknowns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hou = root / 'hou-stubs'
            pdg = root / '_pdg-stubs'
            hou.mkdir()
            pdg.mkdir()
            (pdg / '__init__.pyi').write_text('class External:\n def read(self) -> str: ...\n')
            (hou / '__init__.pyi').write_text(
                'from _pdg import External as Imported\n'
                'class Target:\n def read(self) -> str: ...\n'
                'Alias = Target\nForward = Later\n'
                'class Later:\n def read(self) -> int: ...\n'
                'ImportAlias = Imported\nExternalAlias = _pdg.External\n'
                'Unknown = Missing\nCycleA = CycleB\nCycleB = CycleA\n')
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertEqual(resolve('hou.Alias.read', declarations, aliases, stars), 'hou.Target.read')
            self.assertEqual(resolve('hou.Forward.read', declarations, aliases, stars), 'hou.Later.read')
            self.assertEqual(resolve('hou.ImportAlias.read', declarations, aliases, stars), '_pdg.External.read')
            self.assertEqual(resolve('hou.ExternalAlias.read', declarations, aliases, stars), '_pdg.External.read')
            self.assertEqual(aliases['hou.Unknown'], 'Missing')
            self.assertIsNone(resolve('hou.CycleA.read', declarations, aliases, stars))

    def test_geometry_cleanup_keeps_failed_iterator_separate_from_passing_sequence(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/geometry-copy-cleanup-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in ('__init__', 'createPolygon', 'createPolygons',
                    'copy', 'merge', 'freeze', 'deletePoints', 'deletePrims', 'clear')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 9)
        self.assertEqual(evidence['newly_typed'], 0)
        self.assertEqual(evidence['existing_signature_improvements'], 1)
        partial = evidence['preserved_partial_native']
        self.assertEqual((partial['passed'], partial['total']), (5, 9))
        self.assertTrue(partial['no_full_gate_credit'])
        native = evidence['native']
        self.assertTrue(native['complete'])
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertTrue(native['independent_source_preserved'])
        self.assertTrue(native['owned_targets_intentionally_mutated'])
        freeze = next(row['observed'] for row in native['methods']
                      if row['historical_identity'] == 'hou.Geometry.freeze')
        self.assertFalse(freeze['identity_or_copy_isolation_claimed'])
        self.assertFalse(freeze['live_sop_claimed'])
        installed = json.loads((root / evidence['installed_static']['evidence_ref']['file']).read_text())
        self.assertEqual(installed['installed_static']['diagnostics']['geometry_copy_cleanup_positive.py'], [])
        self.assertIn([14, 25, 'arg-type'],
                      installed['installed_static']['diagnostics']['geometry_copy_cleanup_negative.py'])
        self.assertFalse(evidence['installed_baseline']['iterator_diagnostic_before'])
        self.assertTrue(evidence['installed_baseline']['iterator_diagnostic_after'])
        # The correction belongs to both canonical overlay and generated shipped declaration.
        import ast
        signatures = []
        for path in ('annotations/hou.pyi', 'stubs/hou-stubs/__init__.pyi'):
            cls = next(node for node in ast.parse((root / path).read_text()).body
                       if isinstance(node, ast.ClassDef) and node.name == 'Geometry')
            method = next(node for node in cls.body if isinstance(node, ast.FunctionDef)
                          and node.name == 'deletePoints')
            signatures.append(ast.unparse(method.args.posonlyargs[1].annotation))
        self.assertEqual(signatures, ['Sequence[Point] | PointGroup'] * 2)

    def test_metadata_options_preserve_owners_and_restore_full_snapshots(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/metadata-options-evidence.json').read_text())
        owners = ('Attrib', 'PointGroup', 'PrimGroup', 'VertexGroup')
        expected = {'hou.' + owner + '.' + method for owner in owners
                    for method in ('option', 'options', 'optionType', 'setOption', 'removeOption')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 20)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 20)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        for flag in ('membership_preserved_before_cleanup', 'all_options_restored',
                     'owned_groups_destroyed_fresh_lookups', 'owned_topology_preserved'):
            self.assertTrue(native[flag])
        observations = native['observations']
        types = {'boolean': 'bool', 'integer': 'int', 'float': 'float', 'string': 'str',
                 'vector2': 'Vector2', 'vector3': 'Vector3', 'vector4': 'Vector4',
                 'quaternion': 'Quaternion', 'matrix3': 'Matrix3', 'matrix4': 'Matrix4',
                 'int_array': 'tuple', 'float_array': 'tuple'}
        for owner in owners:
            self.assertEqual(observations[owner + '_integer_reassigned'], {'type': 'int', 'value': -7})
            for label, kind in types.items():
                value = observations[owner + '_' + label]
                self.assertEqual(value['type'], kind)
                self.assertEqual(observations[owner + '_' + label + '_setter_return'], 'NoneType')
                if 'components' in value:
                    self.assertTrue(all(type(component) is float for component in value['components']))
            self.assertEqual(observations[owner + '_boolean_field_type'], 'Boolean')
            self.assertEqual(observations[owner + '_int_array_field_type'], 'IntArray')
            self.assertEqual(observations[owner + '_float_array_field_type'], 'FloatArray')
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 20)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 20)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_color_values_keep_roundtrip_claims_and_noop_controls_explicit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/color-values-evidence.json').read_text())
        expected = {'hou.Color.' + name for name in (
            '__init__', 'rgb', 'hsv', 'hsl', 'xyz', 'lab', 'tmi',
            'setRGB', 'setHSV', 'setHSL', 'setXYZ', 'setLAB', 'setTMI')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 13)
        native = evidence['native']
        methods = {row['historical_identity']: row for row in native['methods']}
        self.assertEqual(set(methods), expected)
        self.assertEqual(len(native['methods']), 13)
        self.assertTrue(all(row['gate_passed'] for row in methods.values()))
        self.assertTrue(native['owned_values_preserved'])
        observations = native['observations']
        for getter in ('rgb', 'hsv', 'hsl', 'xyz', 'lab', 'tmi'):
            value = observations['getter_' + getter]
            self.assertEqual(value['type'], 'tuple')
            self.assertEqual(len(value['value']), 3)
        for setter in ('setHSV', 'setHSL', 'setXYZ', 'setLAB', 'setTMI'):
            observed = methods['hou.Color.' + setter]['observed']
            self.assertTrue(observed['initial_differs_from_expected'])
            self.assertFalse(observed['independent_algorithm_accuracy'])
            self.assertEqual(observed['tolerance'], 1e-4)
            self.assertEqual(observations[setter + '_roundtrip']['return_type'], 'NoneType')
        for case in observations['rgb_setter_cases']:
            self.assertNotEqual(case['initial'], case['input'])
            self.assertEqual(case['actual'], case['input'])
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 13)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 13)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_detail_readers_keep_license_denial_separate_from_verified_followup(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/detail-attributes-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in (
            'floatAttribValue', 'floatListAttribValue', 'intAttribValue', 'intListAttribValue',
            'stringAttribValue', 'stringListAttribValue', 'dictAttribValue', 'dictListAttribValue')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 8)
        denial = evidence['preserved_license_denial']
        native = denial['native']
        self.assertFalse(native['complete'])
        self.assertFalse(native['native_child_executed'])
        self.assertEqual(native['status'], 'not_started_license_unavailable')
        self.assertEqual(native['methods'], [])
        self.assertEqual(native['target_invocation_gates_passed'], 0)
        self.assertEqual(native['target_invocation_gates_total'], 8)
        self.assertNotIn('native_result_sha256', denial)
        successful = evidence['native']
        self.assertTrue(successful['complete'])
        self.assertEqual(successful['target_invocation_gates_passed'], 8)
        self.assertEqual({row['historical_identity'] for row in successful['methods']}, expected)
        self.assertTrue(successful['controls_preserved'])
        self.assertTrue(successful['owned_topology_preserved'])
        self.assertTrue(evidence['licensing_prerequisite_check']['vault_and_oauth'])
        self.assertTrue(evidence['licensing_prerequisite_check']['server_selection_readback'])
        self.assertEqual(evidence['native_usage_delta'], 8)
        mapping = json.loads((root / 'annotate/public-integration-map.json').read_text())
        by_identity = {row['historical_identity']: row for row in mapping['rows']}
        for name in expected:
            self.assertIsNotNone(by_identity[name]['target_native_evidence_ref'])
            self.assertIsNotNone(by_identity[name]['target_static_evidence_ref'])
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 8)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_vertex_groups_distinguish_linear_numbers_and_insertion_order(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/vertex-groups-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in ('createVertexGroup', 'findVertexGroup', 'vertexGroups')}
        expected.update('hou.VertexGroup.' + name for name in (
            'geometry', 'name', 'isOrdered', 'vertices', 'iterVertices', 'contains',
            'containsNumber', 'add', 'remove', 'clear', 'destroy', 'vertexCount', 'count'))
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 16)
        native = evidence['native']
        methods = {row['historical_identity']: row for row in native['methods']}
        self.assertEqual(set(methods), expected)
        self.assertEqual(len(native['methods']), 16)
        self.assertTrue(all(row['gate_passed'] for row in methods.values()))
        self.assertTrue(native['vertex_mapping_preserved'])
        self.assertTrue(native['owned_geometry_elements_preserved'])
        self.assertEqual(native['donors_preserved'], ['Vertex'])
        order = methods['hou.VertexGroup.add']['observed']['ordered_numbers']
        self.assertEqual(order, [3, 0, 4, 1, 2, 5])
        self.assertNotEqual(order, sorted(order))
        self.assertEqual(native['vertex_mapping']['3'][1], native['vertex_mapping']['0'][1])
        self.assertNotEqual(native['vertex_mapping']['3'][0], native['vertex_mapping']['0'][0])
        self.assertTrue(methods['hou.VertexGroup.containsNumber']['observed']['existing_selected'])
        self.assertFalse(methods['hou.VertexGroup.destroy']['observed']['post_destroy_calls'])
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 16)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 16)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_ramps_preserve_value_modes_and_finite_comparison_cases(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/ramps-evidence.json').read_text())
        expected = {'hou.Ramp.' + name for name in (
            '__init__', '__eq__', '__ne__', 'basis', 'colorType', 'isColor',
            'keys', 'lookup', 'setColorType', 'values')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 10)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 10)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_values_preserved'])
        observations = native['observations']
        self.assertEqual(observations['scalar_lookup_0.5'], {'type': 'float', 'value': 3.5})
        color = observations['color_lookup_0.5']
        self.assertEqual(color['type'], 'tuple')
        for actual, wanted in zip(color['value'], [0.5, 0.0, 0.1]):
            self.assertAlmostEqual(actual, wanted, places=6)
        changes = observations['color_type_changes']
        self.assertEqual([row['target'] for row in changes], ['HSV', 'RGB'])
        self.assertEqual([row['actual'] for row in changes], ['HSV', 'RGB'])
        self.assertTrue(all(row['return_type'] == 'NoneType' for row in changes))
        comparisons = observations['comparisons']
        self.assertEqual({row['case'] for row in comparisons},
                         {'scalar_equal', 'scalar_changed', 'color_equal', 'color_changed'})
        self.assertEqual(len(comparisons), 4)
        for row in comparisons:
            self.assertEqual(row['types'], ['bool'] * 4)
            equal = row['case'].endswith('_equal')
            self.assertIs(row['direct_eq'], equal)
            self.assertIs(row['operator_eq'], equal)
            self.assertIs(row['direct_ne'], not equal)
            self.assertIs(row['operator_ne'], not equal)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 10)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 10)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_edge_groups_count_unique_methods_and_keep_donors_separate(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/edge-groups-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in ('createEdgeGroup', 'findEdgeGroup', 'edgeGroups')}
        expected.update('hou.EdgeGroup.' + name for name in (
            'geometry', 'name', 'iterEdges', 'edges', 'contains', 'add', 'remove',
            'clear', 'destroy', 'edgeCount', 'count'))
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 14)
        native = evidence['native']
        methods = {row['historical_identity']: row for row in native['methods']}
        self.assertEqual(set(methods), expected)
        self.assertEqual(len(native['methods']), 14)
        self.assertTrue(all(row['gate_passed'] for row in methods.values()))
        self.assertTrue(native['donor_preserved'])
        self.assertTrue(native['owned_topology_preserved'])
        self.assertFalse(methods['hou.EdgeGroup.edges']['observed']['order_assumed'])
        self.assertTrue(methods['hou.EdgeGroup.clear']['observed']['nonempty_to_empty'])
        self.assertFalse(methods['hou.EdgeGroup.destroy']['observed']['post_destroy_handle_calls'])
        self.assertEqual(native['observations']['members']['endpoint_pairs'], [[0, 1], [0, 2], [1, 2]])
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 14)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 14)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_pdg_patterns_separate_properties_and_preserve_partial_mapping_result(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/pdg-patterns-evidence.json').read_text())
        expected = {'pdg.AttributePattern.' + name for name in (
            '__init__', 'components', 'contains', 'isValidName', 'makeValidName',
            'multiComponents', 'multiMatch')}
        expected.update('pdg.ValuePattern.' + name for name in (
            '__init__', 'componentRange', 'componentStep', 'contains', 'containsRange',
            'floatArray', 'floatArrayMap', 'intArray', 'intArrayMap', 'stringArray', 'stringArrayMap'))
        properties = {'pdg.ValuePattern.' + name for name in
                      ('hasVariableStep', 'isNumeric', 'minimumStep')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 18)
        self.assertEqual(set(evidence['properties']), properties)
        self.assertTrue(expected.isdisjoint(properties))
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 18)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertEqual({row['identity'] for row in native['properties']}, properties)
        self.assertEqual(len(native['properties']), 3)
        self.assertTrue(all(row['gate_passed'] and row['annotation_improvement'] == 0
                            for row in native['properties']))
        self.assertTrue(native['owned_patterns_preserved'])
        observed = native['observations']['multi_components']
        self.assertEqual(observed['type'], 'dict')
        self.assertEqual(observed['value']['unmatched'], ['', '', ''])
        first = evidence['preserved_partial_run']
        self.assertEqual((first['methods_passed'], first['method_total']), (5, 18))
        self.assertEqual((first['properties_passed'], first['property_total']), (0, 3))
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        self.assertEqual(evidence['native_usage_delta'], 18)
        self.assertEqual(evidence['native_property_usage_delta'], 3)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(set(installed['properties']), properties)
        self.assertEqual(installed['installed_usage_delta'], 18)
        self.assertEqual(installed['installed_property_usage_delta'], 3)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_geometry_query_usage_preserves_empty_shape_observations(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/geometry-queries-evidence.json').read_text())
        expected = {'hou.Geometry.' + method for method in (
            'attribType', 'isValid', 'isReadOnly', 'pointCount', 'primCount', 'vertexCount',
            'countUnusedPoints', 'point', 'prim', 'vertex', 'prims', 'iterPrims', 'primsOfType',
            'iterPrimsOfType', 'containsPrimType', 'countPrimType', 'boundingBox',
            'pointBoundingBox', 'primBoundingBox', 'nearestPoint', 'nearestPoints', 'findEdge')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 22)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 22)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_topology_preserved'])
        self.assertEqual(native['target_invocation_gates_passed'], 22)
        observations = {row['label']: row for row in native['nearest_points_observations']}
        self.assertEqual(set(observations),
                         {'nearest_two', 'selected_pattern', 'radius_filtered', 'empty_geometry'})
        for row in observations.values():
            self.assertEqual(row['result_type'], 'tuple')
            self.assertFalse(row['is_none'])
        for label in ('radius_filtered', 'empty_geometry'):
            self.assertEqual(observations[label]['numbers'], [])
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 22)
        self.assertEqual(installed['installed_usage_delta'], 22)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_element_attributes_count_twenty_owners_without_setup_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/element-attributes-evidence.json').read_text())
        methods = ('floatAttribValue', 'floatListAttribValue', 'intAttribValue',
                   'intListAttribValue', 'stringAttribValue', 'stringListAttribValue',
                   'dictAttribValue', 'dictListAttribValue', 'setAttribValue', 'attribValue')
        expected = {'hou.' + kind + '.' + method for kind in ('Point', 'Vertex') for method in methods}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 20)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 20)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_topology_preserved'])
        self.assertEqual(native['controls_preserved'], ['Point', 'Vertex'])
        self.assertEqual(native['target_invocation_gates_passed'], 20)
        for row in native['methods']:
            self.assertTrue(row['observed']['name_and_handle'])
            if row['historical_identity'].endswith('dictListAttribValue'):
                self.assertTrue(row['observed']['scalar_dictionary_singleton'])
                self.assertEqual(row['observed']['dictionary_arrays'], 'not tested')
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 20)
        self.assertEqual(installed['installed_usage_delta'], 20)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_comparison_usage_counts_thirty_existing_owners(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/value-comparisons-evidence.json').read_text())
        names = ('Vector2', 'Vector3', 'Vector4', 'Matrix2', 'Matrix3', 'Matrix4',
                 'Quaternion', 'BoundingBox', 'BoundingRect', 'Color')
        expected = {'hou.' + name + '.' + method for name in names
                    for method in ('__eq__', '__ne__', '__hash__')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 30)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 30)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_values_preserved'])
        self.assertEqual(native['target_invocation_gates_passed'], 30)
        for row in native['methods']:
            observed = row['observed']
            self.assertEqual(len(observed['direct']), 3)
            if row['historical_identity'].endswith('__hash__'):
                self.assertEqual(observed['direct_types'], ['int'] * 3)
                self.assertEqual(observed['builtin_types'], ['int'] * 3)
                self.assertTrue(observed['unchanged_repeat_stable'])
                self.assertEqual(observed['equal_object_hash_consistency'], 'not asserted')
                self.assertEqual(observed['dictionary_key_safety'], 'not established')
            else:
                self.assertEqual(observed['direct_types'], ['bool'] * 3)
                self.assertEqual(observed['operator_types'], ['bool'] * 5)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 30)
        self.assertEqual(installed['installed_usage_delta'], 30)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_rectangle_usage_counts_overloads_once(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/bounding-rect-evidence.json').read_text())
        expected = {'hou.BoundingRect.' + name for name in (
            '__init__', 'isAlmostEqual', 'isValid', 'setTo', 'translate', 'scale',
            'expand', 'min', 'max', 'size', 'center', 'getOffsetToAvoid',
            'enlargeToContain', 'intersect', 'intersects', 'contains', 'closestPoint')}
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 17)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 17)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_operands_preserved'])
        self.assertEqual(native['target_invocation_gates_passed'], 17)
        by_name = {row['historical_identity'].rsplit('.', 1)[1]: row['observed']
                   for row in native['methods']}
        self.assertEqual(by_name['__init__']['forms'],
                         ['empty', 'scalar_bounds', 'vector_corners', 'copy'])
        self.assertTrue(by_name['__init__']['copy_independent'])
        self.assertTrue(by_name['intersects']['rectangle_line_triangle'])
        self.assertTrue(by_name['intersects']['each_true_false'])
        self.assertEqual(by_name['setTo']['post_exception_state'], 'not inspected')
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 17)
        self.assertEqual(installed['installed_usage_delta'], 17)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_adjacency_usage_counts_only_fourteen_existing_owners(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/geometry-adjacency-evidence.json').read_text())
        expected = {'hou.Point.' + name for name in ('attribType', 'vertices', 'prims')}
        expected.update('hou.Vertex.' + name for name in (
            'geometry', 'prim', 'point', 'number', 'linearNumber', 'attribType'))
        expected.update('hou.Edge.' + name for name in (
            'geometry', 'points', 'edgeId', 'length', 'prims'))
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 14)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 14)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertTrue(native['owned_geometry_elements_preserved'])
        self.assertEqual(native['target_invocation_gates_passed'], 14)
        self.assertEqual(len(native['edge_length_observations']), 2)
        for observation in native['edge_length_observations']:
            self.assertEqual(observation['result_type'], 'float')
            self.assertEqual(observation['relative_tolerance'], 1e-6)
            self.assertEqual(observation['absolute_tolerance'], 1e-6)
        self.assertEqual(evidence['previous_native_attempt']['passed_owners'], 9)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 14)
        self.assertEqual(installed['installed_usage_delta'], 14)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_group_usage_counts_unique_owners_and_preserves_donors(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/geometry-groups-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in (
            'createPointGroup', 'findPointGroup', 'pointGroups',
            'createPrimGroup', 'findPrimGroup', 'primGroups')}
        for kind, iterator, sequence, count in (
                ('Point', 'iterPoints', 'points', 'pointCount'),
                ('Prim', 'iterPrims', 'prims', 'primCount')):
            expected.update('hou.' + kind + 'Group.' + name for name in (
                'geometry', 'name', iterator, sequence, 'contains', 'containsNumber',
                'isOrdered', 'add', 'remove', 'clear', 'destroy', count, 'count'))
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 32)
        native = evidence['native']
        self.assertEqual({row['historical_identity'] for row in native['methods']}, expected)
        self.assertEqual(len(native['methods']), 32)
        self.assertTrue(all(row['gate_passed'] for row in native['methods']))
        self.assertEqual(native['donors_preserved'], ['Point', 'Prim'])
        self.assertTrue(native['owned_geometry_elements_preserved'])
        self.assertEqual(native['target_invocation_gates_passed'], 32)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(evidence['native_usage_delta'], 32)
        self.assertEqual(installed['installed_usage_delta'], 32)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_attribute_handle_usage_counts_unique_owners_without_setup_credit(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/attribute-handles-evidence.json').read_text())
        expected = {'hou.Geometry.' + name for name in (
            'findPointAttrib', 'findPrimAttrib', 'findVertexAttrib', 'findGlobalAttrib',
            'pointAttribs', 'primAttribs', 'vertexAttribs', 'globalAttribs')}
        expected.update('hou.Attrib.' + name for name in (
            'name', 'type', 'dataType', 'size', 'defaultValue', 'isArrayType',
            'isTransformedAsNormal', 'qualifier', 'strings'))
        self.assertEqual(set(evidence['functions']), expected)
        self.assertEqual(len(evidence['functions']), 17)
        methods = evidence['native']['methods']
        self.assertEqual({row['historical_identity'] for row in methods}, expected)
        self.assertEqual(len(methods), 17)
        self.assertTrue(all(row['gate_passed'] for row in methods))
        self.assertTrue(evidence['native']['owned_attribute_state_preserved'])
        self.assertEqual(evidence['native']['target_invocation_gates_passed'], 17)
        self.assertEqual(evidence['native_usage_delta'], 17)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements'):
            self.assertEqual(evidence[field], 0)
        installed_ref = evidence['installed_static']['evidence_ref']
        installed = json.loads((root / installed_ref['file']).read_text())
        self.assertEqual(set(installed['functions']), expected)
        self.assertEqual(installed['installed_usage_delta'], 17)
        self.assertFalse(installed['installed_static']['source_shadow'])
        for ref in [evidence['exercise_ref'], installed_ref, *evidence['caller_refs'], *evidence['priority_basis']]:
            self.assertEqual(ref['sha256'], hashlib.sha256((root / ref['file']).read_bytes()).hexdigest())

    def test_only_verified_chop_descriptors_resolve(self):
        names = ('inputsAsData', 'outputsAsData', 'setInputsFromData', 'setOutputsFromData')
        records = [{'id': 'hou.ChopNode.' + name} for name in names]
        declarations = {'hou.OpNode.' + name: {'file': 'hou.pyi', 'line': 1,
                        'annotation_status': 'annotated_by_existing_check'} for name in names}
        evidence = {'complete': True, 'runtime_version': '22.0.508', 'methods': [
            {'historical_identity': record['id'], 'target_identity': 'hou.OpNode.' + name,
             'exists': True, 'same_descriptor': True, 'defining_class': 'hou.OpNode',
             'verified': True} for record, name in zip(records, names)]}
        unresolved, _ = compare(records, declarations, {}, {}, expected_count=4)
        self.assertTrue(all(row['mapping_status'] == 'unresolved' for row in unresolved))
        evidence['methods'][-1]['same_descriptor'] = False
        aliases = verified_method_aliases(evidence, declarations)
        rows, _ = compare(records, declarations, aliases, {}, expected_count=4)
        self.assertEqual([row['mapping_status'] for row in rows], ['alias'] * 3 + ['unresolved'])
        self.assertTrue(all(row['target_native_evidence_ref'] is None and
                            row['target_static_evidence_ref'] is None for row in rows))
        evidence['runtime_version'] = '22.0.429'
        self.assertEqual(verified_method_aliases(evidence, declarations), {})
        evidence['runtime_version'] = '22.0.508'
        evidence['complete'] = False
        self.assertEqual(verified_method_aliases(evidence, declarations), {})

    def test_public_backing_exports_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            packages = {
                'hou': 'import hwebserver\nwebServer = hwebserver\nimport houshfs\nshfs = houshfs\n',
                'hwebserver': 'from _hwebserver import *\nfrom _haio import *\nfrom _hwebserver import Request as Request\n',
                'haio': 'from _haio import *\n',
                'houshfs': 'from _houshfs import *\n',
                'pdgutils': 'from .relay import Relay as Relay\n',
                'pdgjob': '',
                'pdg': 'from pdgjob.pdgmq import *\nfrom pdgutils import Relay as Relay\n',
                '_hwebserver': 'class Request:\n def body(self) -> str: ...\nclass UploadedFile:\n def read(self) -> bytes: ...\ndef collision() -> int: ...\n',
                '_haio': 'class CppErrorCode:\n def clear(self) -> None: ...\ndef collision() -> str: ...\n',
                '_houshfs': 'def isInstalled(path: str) -> bool: ...\n',
            }
            for package, text in packages.items():
                directory = root / (package + '-stubs')
                directory.mkdir()
                (directory / '__init__.pyi').write_text(text)
            (root / 'pdgutils-stubs/relay.pyi').write_text('class Relay:\n def stop(self) -> None: ...\n')
            (root / 'pdgjob-stubs/pdgmq.pyi').write_text('class RelayProtocol:\n def recvACK(self) -> str: ...\n')
            declarations, aliases, stars, fingerprints = declaration_index(root)
            for public_name, canonical in {
                'hou.webServer.Request.body': '_hwebserver.Request.body',
                'hou.webServer.UploadedFile.read': '_hwebserver.UploadedFile.read',
                'haio.CppErrorCode.clear': '_haio.CppErrorCode.clear',
                'hou.shfs.isInstalled': '_houshfs.isInstalled',
                'pdg.Relay.stop': 'pdgutils.relay.Relay.stop',
                'pdg.RelayProtocol.recvACK': 'pdgjob.pdgmq.RelayProtocol.recvACK',
            }.items():
                self.assertEqual(resolve(public_name, declarations, aliases, stars), canonical)
                self.assertEqual(declarations[canonical]['annotation_status'], 'annotated_by_existing_check')
            self.assertIsNone(resolve('hou.webServer.collision', declarations, aliases, stars))
            self.assertIsNone(resolve('hou.webServer.missing', declarations, aliases, stars))
            for package in ('_hwebserver', '_haio', '_houshfs'):
                self.assertIn(package + '-stubs/__init__.pyi', fingerprints)

    def test_apex_aliases_require_exact_descriptor_evidence(self):
        names = ('inputsWithIndices', 'outputsWithIndices')
        declarations = {'hou.Node.' + name: {'annotation_status': 'annotated_by_existing_check'}
                        for name in names}
        methods = [{'historical_identity': 'hou.ApexNode.' + name,
                    'target_identity': 'hou.Node.' + name, 'exists': True,
                    'same_descriptor': True, 'verified': True, 'defining_class': 'hou.Node'}
                   for name in names]
        evidence = {'complete': True, 'runtime_version': '22.0.508', 'methods': methods}
        self.assertEqual(verified_method_aliases(evidence, declarations),
                         {'hou.ApexNode.' + name: 'hou.Node.' + name for name in names})
        for field, value in [('exists', False), ('same_descriptor', False),
                             ('verified', False), ('defining_class', 'hou.UniNode'),
                             ('target_identity', 'hou.UniNode.inputsWithIndices')]:
            with self.subTest(field=field):
                changed = dict(methods[0], **{field: value})
                self.assertEqual(verified_method_aliases(dict(evidence, methods=[changed]), declarations), {})
        self.assertEqual(verified_method_aliases(evidence, {}), {})
        for invalid in [None, {}, dict(evidence, methods=None),
                        dict(evidence, methods=[None, 'invalid', {}]),
                        dict(evidence, complete=1), dict(evidence, runtime_version='22.0.429')]:
            self.assertEqual(verified_method_aliases(invalid, declarations), {})
        # An unreviewed method never becomes an alias just because a record claims identity.
        invented = dict(methods[0], historical_identity='hou.ApexNode.other')
        self.assertEqual(verified_method_aliases(dict(evidence, methods=[invented]), declarations), {})

    def test_web_async_aliases_require_exact_owner_evidence(self):
        pairs = [('hou.webServer.ASGIWebSocket.' + name, '_hwebserver.PyWebSocket.' + name,
                  '_hwebserver.PyWebSocket') for name in ('accept', 'close', 'send')]
        pairs += [('hou.webServer.haio.AsyncioHandle.cancelled', '_haio.PyAsyncioHandle.cancelled',
                   '_haio.PyAsyncioHandle')]
        pairs += [('hou.webServer.haio.AsyncioTimer.' + name, '_haio.PyAsyncioTimer.' + name,
                   '_haio.PyAsyncioTimer') for name in ('cancel', 'when')]
        declarations = {target: {'annotation_status': 'annotated_by_existing_check'}
                        for _, target, _ in pairs}
        methods = [{'historical_identity': identity, 'target_identity': target,
                    'exists': True, 'same_descriptor': True, 'verified': True,
                    'defining_class': owner} for identity, target, owner in pairs]
        evidence = {'complete': True, 'runtime_version': '22.0.508', 'methods': methods}
        self.assertEqual(verified_method_aliases(evidence, declarations),
                         {identity: target for identity, target, _ in pairs})
        for method in methods:
            for field, value in [('exists', False), ('same_descriptor', False), ('verified', False),
                                 ('defining_class', 'object'), ('target_identity', 'object.close'),
                                 ('historical_identity', 'hou.webServer.WebSocket.other')]:
                with self.subTest(identity=method['historical_identity'], field=field):
                    changed = dict(method, **{field: value})
                    self.assertEqual(verified_method_aliases(dict(evidence, methods=[changed]), declarations), {})
        self.assertEqual(verified_method_aliases(evidence, {}), {})
        for invalid in [None, {}, dict(evidence, methods=None),
                        dict(evidence, methods=[None, 'invalid', {}]),
                        dict(evidence, complete=1), dict(evidence, runtime_version='22.0.429')]:
            self.assertEqual(verified_method_aliases(invalid, declarations), {})

    def test_remaining_owner_audit_covers_frozen_cohort_once(self):
        root = Path(__file__).resolve().parents[2]
        audit = json.loads((root / 'tests/integration/remaining-owner-audit-evidence.json').read_text())
        inputs = json.loads((root / audit['input_ref']['file']).read_text())
        native = audit['native_metadata']
        identities = inputs['identities']
        self.assertEqual(len(identities), 852)
        self.assertEqual(len(set(identities)), 852)
        self.assertEqual(Counter(row['historical_identity'] for row in native['rows']), Counter(identities))
        self.assertEqual(set(audit['classification_by_identity']), set(identities))
        self.assertEqual(audit['classification_counts'], dict(Counter(
            row['classification'] for row in audit['classification_by_identity'].values())))
        self.assertTrue(native['complete'])
        self.assertTrue(native['cleanup_preserved_scene'])
        self.assertEqual(native['runtime_version'], '22.0.508')
        self.assertEqual(native['input_sha256'], audit['input_ref']['sha256'])
        self.assertEqual(native['exercise_sha256'], audit['exercise_ref']['sha256'])
        for field in ('newly_typed', 'existing_signature_improvements',
                      'property_annotation_improvements', 'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(audit[field], 0)

    def test_six_existing_owner_aliases_require_audit_evidence(self):
        pairs = [('hou._logging_FileSink.' + name, 'hou._logging_Sink.' + name, 'hou._logging_Sink')
                 for name in ('connect', 'connectedSources', 'disconnect', 'setFilterCallback')]
        pairs += [('hou.webServer.haio.AsyncioTimer.__init__', '_haio.PyAsyncioTimer.__init__',
                   '_haio.PyAsyncioTimer'),
                  ('pdg.FeedbackBegin.__setitem__', '_pdg.Node.__setitem__', '_pdg.Node')]
        declarations = {target: {'annotation_status': 'annotated_by_existing_check'}
                        for _, target, _ in pairs}
        methods = [{'historical_identity': identity, 'target_identity': target,
                    'exists': True, 'same_descriptor': True, 'verified': True,
                    'defining_class': owner} for identity, target, owner in pairs]
        evidence = {'complete': True, 'runtime_version': '22.0.508', 'methods': methods}
        self.assertEqual(verified_method_aliases(evidence, declarations),
                         {identity: target for identity, target, _ in pairs})
        for method in methods:
            for field, value in [('exists', False), ('same_descriptor', False), ('verified', False),
                                 ('defining_class', 'object'), ('target_identity', 'object.__init__'),
                                 ('historical_identity', 'hou._logging_FileSink.other')]:
                with self.subTest(identity=method['historical_identity'], field=field):
                    self.assertEqual(verified_method_aliases(dict(evidence, methods=[dict(method, **{field: value})]), declarations), {})
        self.assertEqual(verified_method_aliases(evidence, {}), {})
        self.assertEqual(verified_method_aliases(dict(evidence, runtime_version='22.0.429'), declarations), {})
        # Public enum class imports use ordinary export resolution, never new verifier exceptions.
        enum = dict(methods[0], historical_identity='pdg.utils.mq.PDGNetMessageType.__int__',
                    target_identity='_pdgutils.PDGNetMessageType.__int__', defining_class='_pdgutils.PDGNetMessageType')
        self.assertEqual(verified_method_aliases(dict(evidence, methods=[enum]),
                         {enum['target_identity']: {}}), {})

    def test_six_owner_records_preserve_frozen_audit_facts(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/enum-owners-evidence.json').read_text())
        derived = evidence['derived_owner_evidence']
        audit = json.loads((root / derived['source_audit_ref']['file']).read_text())
        original = audit['native_metadata']
        rows = {row['historical_identity']: row for row in original['rows']}
        self.assertEqual(derived['complete'], original['complete'])
        self.assertEqual(derived['runtime_version'], original['runtime_version'])
        self.assertEqual(derived['source_native_result_sha256'], audit['native_result_sha256'])
        self.assertEqual(derived['source_native_receipt_sha256'], audit['native_receipt_sha256'])
        self.assertEqual(derived['source_input_sha256'], original['input_sha256'])
        self.assertEqual(len(derived['methods']), 6)
        self.assertEqual({row['historical_identity'] for row in derived['methods']},
                         set(evidence['mapping_only_identities']))
        for method in derived['methods']:
            source = rows[method['historical_identity']]
            self.assertEqual(method['exists'], source['status'] == 'statically_found')
            self.assertEqual(method['same_descriptor'], source['descriptor_matches_owner'])
            self.assertEqual(method['defining_class'], source['defining_class'])
            self.assertEqual(method['target_identity'],
                             audit['classification_by_identity'][method['historical_identity']]['candidate_identity'])
            self.assertTrue(method['verified'])

    def test_versions_do_not_share_validation_credit(self):
        records = [{'id': 'hou.' + name, 'signature_typed': True,
                    'validation_status': 'finite_evidence_recorded',
                    'validation_evidence': [{'native_receipt_sha256': 'historical-only'}]}
                   for name in ('exact', 'alias', 'absent', 'unknown')]
        owner = {'file': 'stubs/hou-stubs/__init__.pyi', 'line': 1,
                 'annotation_status': 'annotated_by_existing_check'}
        declarations = {name: owner for name in ('hou.exact', 'hou.renamed', 'hou.new')}
        rows, new = compare(records, declarations, {'hou.alias': 'hou.renamed'}, {},
                            absent=('hou.absent',), expected_count=4)
        self.assertEqual([r['mapping_status'] for r in rows], ['exact', 'alias', 'absent', 'unresolved'])
        self.assertEqual([r['identity'] for r in new], ['hou.new'])
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['target_native_evidence_ref'] is None and
                            r['target_static_evidence_ref'] is None for r in rows))
        self.assertTrue(all(r['native_evidence_ref']['version'] == '22.0.429' for r in rows))
        with self.assertRaisesRegex(ValueError, 'uniqueness'):
            compare(records + records[:1], declarations, {}, {}, expected_count=5)

    def test_exports_and_missing_annotations(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for package, text in {
                'hou': 'import hwebserver\nwebServer = hwebserver\nclass Geometry:\n def f(self, x: int) -> str: ...\n def loose(self, x): ...\n',
                'pdg': 'from _pdg import *\n',
                '_pdg': 'class Node:\n def cook(self) -> None: ...\n',
                'hwebserver': 'def run() -> None: ...\n',
            }.items():
                folder = root / (package + '-stubs')
                folder.mkdir()
                (folder / '__init__.pyi').write_text(text)
            declarations, aliases, stars, _ = declaration_index(root)
            self.assertEqual(resolve('hou.webServer.run', declarations, aliases, stars), 'hwebserver.run')
            self.assertEqual(resolve('pdg.Node.cook', declarations, aliases, stars), '_pdg.Node.cook')
            self.assertEqual(declarations['hou.Geometry.loose']['annotation_status'], 'needs_annotation')
            self.assertEqual(declarations['hou.Geometry.f']['annotation_status'], 'annotated_by_existing_check')
            self.assertIsNone(resolve('hou.not_in_stubs', declarations, aliases, stars))
            self.assertIsNone(resolve('pdg.Node.cook', {'fallback.Node.cook': {}},
                                      {'pdg.Node': 'actual.Node'}, {'pdg': ['fallback']}))
            # Cyclic wildcard exports can grow the spelling on every rewrite.
            self.assertIsNone(resolve('pdg.missing', {}, {}, {'pdg': ['pdg.loop']}))
            source = root / 'input.json'
            source.write_text(json.dumps({'input': 'changed'}))
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                pinned_json(source, 'wrong-digest')





class CallableFieldsTest(unittest.TestCase):
    def index(self,text):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'pdg-stubs').mkdir();(root/'pdg-stubs/__init__.pyi').write_text(text)
            return declaration_index(root)
    def test_callable_import_origins_and_loose_status(self):
        for header,outer,inner in [
            ('from typing import ClassVar, Callable','ClassVar','Callable'),
            ('import typing as t','t.ClassVar','t.Callable'),
            ('from typing import ClassVar as CV\nfrom collections.abc import Callable as C','CV','C'),
            ('import typing\nimport collections.abc as ca','typing.ClassVar','ca.Callable'),
            ('import typing\nimport collections.abc','typing.ClassVar','collections.abc.Callable')]:
            with self.subTest(header=header):
                text=header+'\nclass Owner:\n'
                for field,signature in [('read','[[Owner], int | None]'),('empty','[[], bool]'),('loose','[[Any], int]'),('result','[[], Incomplete]'),('broad','[..., bool]')]:
                    text+=f' {field}: {outer}[{inner}{signature}] = ...\n'
                ds,*_=self.index(text)
                self.assertEqual(set(ds),{'pdg.Owner.'+x for x in ('read','empty','loose','result','broad')})
                for field in ('read','empty'):self.assertEqual(ds['pdg.Owner.'+field]['annotation_status'],'annotated_by_existing_check')
                for field in ('loose','result','broad'):self.assertEqual(ds['pdg.Owner.'+field]['annotation_status'],'needs_annotation')
    def test_callable_unsupported_shape_and_bindings(self):
        header='from typing import ClassVar, Callable\n'
        good=' read: ClassVar[Callable[[Owner], bool]] = ...\n'
        rejected=[
            'class Owner:\n read: ClassVar[Callable] = ...\n',
            'class Owner:\n read: Callable[[Owner], bool] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[1], bool]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[Owner], 42]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[...], bool]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[Owner], ...]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[Owner]]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[Owner, bool]] = ...\n',
            'class Owner:\n read: ClassVar[Callable[[Owner], bool, str]] = ...\n',
            'class Owner:\n Callable = other\n'+good,
            'class Owner:\n ClassVar = other\n'+good,
            'class Owner:\n'+good+' if condition:\n  read = other\n',
            'class Owner:\n if condition:\n '+good,
            'class Owner:\n'+good+good,
            'Callable = other\nclass Owner:\n'+good,
            'if condition:\n from typing import Callable\nclass Owner:\n'+good,
            'from unknown import *\nclass Owner:\n'+good,
            'class Outer:\n Callable = other\n class Owner:\n '+good,
            'class Owner:\n'+good+'class Owner: ...\n',
        ]
        for body in rejected:
            with self.subTest(body=body):self.assertEqual(self.index(header+body)[0],{})
        self.assertEqual(self.index('from pretend import ClassVar, Callable\nclass Owner:\n'+good)[0],{})
    def test_callable_module_attribute_rebinding(self):
        for mutation in ('t.Callable = other', 'del t.ClassVar', 'if condition:\n t.Callable = other',
                                                                            'def mutate():\n t.ClassVar = other'):
            text='import typing as t\n'+mutation+'\nclass Owner:\n read: t.ClassVar[t.Callable[[Owner], bool]] = ...\n'
            with self.subTest(mutation=mutation):self.assertNotIn('pdg.Owner.read',self.index(text)[0])
    def test_callable_repeated_imports_and_star_order(self):
        body='class Owner:\n read: ClassVar[Callable[[Owner], bool]] = ...\n'
        prefix='from typing import ClassVar, Callable\n'
        self.assertIn('pdg.Owner.read',self.index(prefix+prefix+body)[0])
        self.assertIn('pdg.Owner.read',self.index('from unknown import *\n'+prefix+body)[0])
        self.assertEqual(self.index(prefix+'from unknown import *\n'+body)[0],{})
    def test_callable_existing_comparison_route(self):
        ds,aliases,stars,_=self.index('from typing import ClassVar, Callable\nclass Owner:\n read: ClassVar[Callable[[Owner], bool]] = ...\n')
        rows,new=compare([{'id':'pdg.Inherited.read','public_exposures':['pdg.Owner.read']}],ds,aliases,stars,expected_count=1)
        self.assertEqual(rows[0]['target_identity'],'pdg.Owner.read')
        self.assertEqual(rows[0]['mapping_status'],'alias')
        self.assertEqual(new,[])

if __name__ == '__main__':
    unittest.main()
