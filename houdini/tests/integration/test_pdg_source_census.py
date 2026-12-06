"""Nonexecuting discovery must preserve provenance and generator source selection."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import tempfile
import subprocess
import unittest

from pdg_source_census import CensusLimit, census, class_route_inventory, companion_registrations, module_name, source_bindings, hou_forwarding_routes


class PdgSourceCensusTest(unittest.TestCase):
    @staticmethod
    def forwarding_sources():
        # Synthetic factory; only its forwarding shape is under test.
        return {
            'hou': """
def __createTopLevelFunc(name):
    def invoke(*args, **kwargs):
        import houpythonportion
        implementation = getattr(houpythonportion, name)
        return implementation(*args, **kwargs)
    return invoke
sample = __createTopLevelFunc("sample")
from houcppportion import *
""",
            'houcppportion': 'import _houfs as fs\nimport houshfs as shfs\n',
            'houpythonportion': 'def sample(value): pass\n',
        }

    def test_forwarding_discovery_keeps_source_correspondence_separate(self):
        sources = self.forwarding_sources()
        r = hou_forwarding_routes(sources)
        self.assertTrue(r['helper_shape_verified'])
        self.assertEqual(r['factory_status_counts'], {'direct_companion_definition': 1})
        self.assertEqual(r['shim_status_counts'], {'explicit_shim_import': 2})
        self.assertEqual(r['factory_routes'][0]['companion_identity'], 'houpythonportion.sample')
        self.assertTrue(all(not x['runtime_owner_established']
                            for x in r['factory_routes'] + r['shim_routes']))
        self.assertFalse(r['full_public_denominator_known'])
        self.assertEqual(r['source_metadata']['hou']['source_bytes'], len(sources['hou'].encode()))

    def test_forwarding_discovery_rejects_changed_and_rebound_helpers(self):
        for replacement in ('return implementation(args, kwargs)', 'return None'):
            sources = self.forwarding_sources()
            sources['hou'] = sources['hou'].replace('return implementation(*args, **kwargs)', replacement)
            r = hou_forwarding_routes(sources)
            self.assertFalse(r['helper_shape_verified'])
            self.assertFalse(r['factory_routes'][0]['source_correspondence'])
        for extra in ('__createTopLevelFunc = another', 'del __createTopLevelFunc',
                      'import other as __createTopLevelFunc',
                      'for __createTopLevelFunc in values: pass'):
            with self.subTest(extra=extra):
                sources = self.forwarding_sources()
                sources['hou'] += extra + '\n'
                self.assertFalse(hou_forwarding_routes(sources)['factory_routes'][0]['source_correspondence'])

    def test_forwarding_discovery_rejects_nonliteral_conditional_and_duplicate_routes(self):
        for replacement in ('sample = __createTopLevelFunc(variable)',
                            'sample = __createTopLevelFunc("other")',
                            'if flag: sample = __createTopLevelFunc("sample")',
                            'sample = __createTopLevelFunc("sample")\nsample = __createTopLevelFunc("sample")'):
            sources = self.forwarding_sources()
            sources['hou'] = sources['hou'].replace('sample = __createTopLevelFunc("sample")', replacement)
            rows = hou_forwarding_routes(sources)['factory_routes']
            self.assertTrue(rows)
            self.assertTrue(all(not row['source_correspondence'] for row in rows))

    def test_forwarding_discovery_retains_ambiguous_companions_and_shim_imports(self):
        for companion in ('from companion import *\n', 'def sample(x): pass\nsample = replacement\n',
                          'if flag:\n    def sample(x): pass\n'):
            sources = self.forwarding_sources()
            sources['houpythonportion'] = companion
            self.assertEqual(hou_forwarding_routes(sources)['factory_status_counts'],
                             {'unresolved_companion_binding': 1})
        for extra in ('import other as fs\n', 'fs = replacement\n'):
            sources = self.forwarding_sources()
            sources['houcppportion'] += extra
            fs = next(r for r in hou_forwarding_routes(sources)['shim_routes'] if r['identity'] == 'hou.fs')
            self.assertFalse(fs['source_correspondence'])
        sources = self.forwarding_sources()
        sources['hou'] += 'fs = replacement\n'
        fs = next(r for r in hou_forwarding_routes(sources)['shim_routes'] if r['identity'] == 'hou.fs')
        self.assertFalse(fs['source_correspondence'])

    def test_forwarding_discovery_rejects_conditional_helper_redefinition(self):
        sources = self.forwarding_sources()
        sources['hou'] += 'if flag:\n    def __createTopLevelFunc(name): return replacement\n'
        self.assertFalse(hou_forwarding_routes(sources)['factory_routes'][0]['source_correspondence'])

    def test_forwarding_discovery_retains_post_definition_wildcard_ambiguity(self):
        sources = self.forwarding_sources()
        sources['houpythonportion'] += 'from uncertain import *\n'
        self.assertFalse(hou_forwarding_routes(sources)['factory_routes'][0]['source_correspondence'])

    def test_forwarding_discovery_does_not_evaluate_shim_all(self):
        sources = self.forwarding_sources()
        sources['houcppportion'] += '__all__ = []\n'
        self.assertTrue(all(not r['source_correspondence']
                            for r in hou_forwarding_routes(sources)['shim_routes']))

    def test_saved_forwarding_discovery_separates_dispositions_from_credit(self):
        root = Path(__file__).resolve().parents[2]
        r = json.loads((root / 'tests/integration/hou-forwarding-discovery-evidence.json').read_text())
        self.assertEqual(set(r['source_metadata']), {'hou', 'houcppportion', 'houpythonportion'})
        self.assertEqual(r['factory_status_counts'], dict(Counter(x['status'] for x in r['factory_routes'])))
        self.assertEqual(len(r['factory_routes']), 14)
        self.assertEqual(r['factory_status_counts'], {'direct_companion_definition': 9,
                                                     'unresolved_companion_binding': 5})
        self.assertEqual({x['stub_alias_target'] for x in r['shim_routes']}, {'_houfs', 'houshfs'})
        self.assertTrue(all(x['indexed_annotation_status'] == 'annotated_by_existing_check'
                            for x in r['factory_routes']))
        self.assertTrue(all(not x['runtime_owner_established']
                            for x in r['factory_routes'] + r['shim_routes']))
        self.assertTrue(all(not x['prior_candidates_establish_export'] for x in r['factory_routes']
                            if x['status'] == 'unresolved_companion_binding'))
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                      'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(r[field], 0)
        self.assertFalse(r['full_public_denominator_known'])
        for key in ('adapter_ref', 'test_ref', 'native_metadata_basis_ref', 'companion_basis_ref',
                    'primary_source_basis_ref'):
            item = r[key]
            self.assertEqual(hashlib.sha256((root / item['file']).read_bytes()).hexdigest(), item['sha256'])

    def test_forwarding_discovery_enforces_fixed_selection_and_caps(self):
        sources = self.forwarding_sources()
        for kwargs in ({'max_file_bytes': 1}, {'max_total_bytes': 1}, {'max_nodes': 1}):
            with self.assertRaises(CensusLimit):
                hou_forwarding_routes(sources, **kwargs)
        sources.pop('houcppportion')
        with self.assertRaises(CensusLimit):
            hou_forwarding_routes(sources)

    def test_explicit_initializer_selection_preserves_globals_locals_and_effects(self):
        text = """
def finish():
    global public, gone, Node
    import helper as local_helper
    local = factory()
    public = source.Public
    if available():
        gone = construct()
    else:
        del gone
    Node.read = deprecated(Node.read)
    Node.dynamic = factory().method
    extend_native()
    atexit.register(cleanup)
    def nested():
        global hidden
        hidden = factory()
        nested_effect()
    class Local:
        class_effect()
"""
        default = source_bindings(text, 'hou')
        self.assertEqual([r['identity'] for r in default], ['hou.finish'])
        rows = source_bindings(text, 'hou', initializer='finish')
        self.assertEqual({r['identity'] for r in rows if r['kind'] == 'global_declaration'},
                         {'hou.public', 'hou.gone', 'hou.Node'})
        self.assertFalse(any('hidden' in r['identity'] for r in rows))
        public = next(r for r in rows if r['identity'] == 'hou.public' and r['kind'] == 'assignment_alias')
        self.assertEqual(public['initializer_binding_scope'], 'declared_global')
        self.assertEqual(public['locations'][0]['origin'], 'source.Public')
        local = next(r for r in rows if r['identity'] == 'hou.local')
        self.assertEqual(local['initializer_binding_scope'], 'local')
        self.assertEqual(local['locations'][0]['value_callee'], 'factory')
        deleted = next(r for r in rows if r['kind'] == 'deletion')
        self.assertEqual(deleted['identity'], 'hou.gone')
        self.assertTrue(deleted['locations'][0]['conditional_containers'])
        mutations = [r for r in rows if r['kind'] == 'attribute_mutation']
        self.assertEqual(len(mutations), 2)
        self.assertTrue(all(r['initializer_binding_scope'] == 'attribute_reference' for r in mutations))
        calls = [r for r in rows if r['kind'] == 'opaque_call']
        self.assertEqual({r['locations'][0]['callee'] for r in calls}, {'extend_native', 'atexit.register'})
        self.assertTrue(all(r['initializer_binding_scope'] == 'opaque_effect' for r in calls))
        for bad in ('missing',):
            with self.assertRaises(CensusLimit):
                source_bindings(text, 'hou', initializer=bad)
        with self.assertRaises(CensusLimit):
            source_bindings(text + '\ndef finish(): pass\n', 'hou', initializer='finish')
        with self.assertRaises(CensusLimit):
            source_bindings(text, 'hou', initializer='finish', max_nodes=1)

    def test_saved_initializer_discovery_keeps_effects_and_alias_candidates_separate(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/initializer-discovery-evidence.json').read_text())
        self.assertTrue(evidence['complete'])
        rows = evidence['bindings']
        self.assertEqual(evidence['kind_counts'], dict(Counter(r['kind'] for r in rows)))
        self.assertEqual(sum(r['kind'] == 'global_declaration' for r in rows), 96)
        self.assertEqual(len(evidence['public_global_assignment_candidates']), 45)
        self.assertTrue(all(not r['runtime_effect_established'] for r in evidence['public_global_assignment_candidates']))
        calls = [r for r in rows if r['kind'] == 'opaque_call']
        self.assertEqual({r['locations'][0]['callee'] for r in calls}, {'atexit.register', '__extendHOMWithDSOCode'})
        self.assertTrue(all(r['initializer_binding_scope'] == 'opaque_effect' for r in calls))
        aliases = evidence['module_aliases']
        self.assertEqual(len(aliases), 36)
        self.assertEqual(evidence['module_alias_classifications'],
                         {'ancestor_back_reference': 32, 'ordinary_module_alias': 4})
        self.assertTrue(all(r['representative_module_observed'] for r in aliases))
        self.assertTrue(all(not r['direct_members'] for r in aliases if r['classification'] == 'ancestor_back_reference'))
        functions = [m for r in aliases for m in r['direct_members'] if m['kind'] == 'function']
        self.assertEqual(len(functions), 34)
        self.assertEqual(sum(r['alias_target'] is None for r in functions), 26)
        self.assertEqual(sum(bool(r['alias_target']) and r['alias_target'] == r['representative_target']
                             for r in functions), 8)
        for field in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                      'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[field], 0)
        self.assertFalse(evidence['full_public_denominator_known'])
        for key in ('adapter_ref', 'test_ref', 'metadata_basis_ref', 'primary_source_basis_ref'):
            ref = evidence[key]
            self.assertEqual(hashlib.sha256((root / ref['file']).read_bytes()).hexdigest(), ref['sha256'])

    def test_companion_registration_projection_keeps_source_and_public_routes_separate(self):
        text = """
import hou
from houpythonportion.__utils__ import _addMethod, _addStaticMethod, _addFunction
@_addMethod(hou.Node)
def read(self):
    @_addMethod(hou.Node)
    def local(self): ...
if available:
    @_addStaticMethod(hou.Node)
    def read(): ...
@_addFunction(hou)
def top(): ...
@_addMethod(factory())
def dynamic(self): ...
@_addMethod(hou.Node, bad=True)
def keyword(self): ...
"""
        bindings = source_bindings(text, 'houpythonportion.Node')
        declarations = {name: {'annotation_status': 'annotated_by_existing_check'}
                        for name in ['hou.Node.read', 'hou.top']}
        candidates = companion_registrations(bindings, declarations, {}, {})
        self.assertEqual(len(candidates), 5)
        reads = [r for r in candidates if r['projected_identity'] == 'hou.Node.read']
        self.assertEqual(len(reads), 2)
        self.assertTrue(all(r['supported_source_mapping'] for r in reads))
        self.assertTrue(any(r['source_location']['conditional_containers'] for r in reads))
        self.assertFalse(any(r['source_identity'].endswith('.local') for r in candidates))
        self.assertTrue(any(r['projected_identity'] == 'hou.top' and r['supported_source_mapping']
                            for r in candidates))
        self.assertEqual(sum(r['supported_source_mapping'] for r in candidates), 3)
        self.assertTrue(all(not r['runtime_reachability_established'] for r in candidates))

    def test_companion_shadowing_aliases_and_star_imports_are_not_confirmed(self):
        suffix = '\n@_addMethod(hou.Node)\ndef read(self): ...\n'
        valid = 'import hou\nfrom houpythonportion.__utils__ import _addMethod\n'
        for prefix in ('import other as hou\nfrom houpythonportion.__utils__ import _addMethod\n',
                       'import hou\nfrom unrelated import _addMethod\n',
                       valid + '_addMethod = replacement\n',
                       valid + 'hou = replacement\n',
                       valid + 'from uncertain import *\n',
                       valid + 'for hou in values:\n pass\n',
                       valid + 'with value as hou:\n pass\n',
                       valid + 'hou, other = values\n',
                       valid + 'del hou\n',
                       valid + '@(hou := replacement)\ndef unrelated(): pass\n',
                       valid + 'if (hou := value):\n pass\n',
                       valid + 'try:\n pass\nexcept Error as hou:\n pass\n',
                       valid + 'match value:\n case {"key": hou}: pass\n',
                       'if condition:\n import hou\nfrom houpythonportion.__utils__ import _addMethod\n'):
            row = companion_registrations(source_bindings(prefix + suffix, 'houpythonportion.Node'), {}, {}, {})[0]
            self.assertFalse(row['supported_source_mapping'])
            self.assertIsNone(row['target_identity'])
        renamed = companion_registrations(source_bindings(valid +
            '@_addMethod(hou.Node)\n@rename\ndef read(self): ...', 'houpythonportion.Node'), {}, {}, {})[0]
        self.assertFalse(renamed['decorator_stack_supported'])
        self.assertFalse(renamed['supported_source_mapping'])
        pure = companion_registrations(source_bindings(valid +
            '@_addMethod(hou.Node)\n@_addMethod(hou.OpNode)\ndef read(self): ...',
            'houpythonportion.Node'), {}, {}, {})
        self.assertEqual(len(pure), 2)
        self.assertTrue(all(r['supported_source_mapping'] for r in pure))
        class_rows = source_bindings('''
class Local:
    import hou
    from houpythonportion.__utils__ import _addMethod
    for hou in values:
        pass
    @_addMethod(hou.Node)
    def read(self): ...
''', 'houpythonportion.Node')
        class_candidate = companion_registrations(class_rows, {}, {}, {})[0]
        self.assertFalse(class_candidate['module_scope_supported'])
        self.assertFalse(class_candidate['supported_source_mapping'])
        aliased = source_bindings('import hou\nfrom houpythonportion.__utils__ import _addMethod as register\n'
                                  '@register(hou.Node)\ndef read(self): ...', 'houpythonportion.Node')
        self.assertEqual(companion_registrations(aliased, {}, {}, {}), [])
        function = next(r for r in aliased if r['kind'] == 'function')
        self.assertEqual(function['locations'][0]['decorators'], ['register(hou.Node)'])

    def test_saved_companion_census_preserves_registration_and_runtime_limits(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/companion-source-evidence.json').read_text())
        self.assertTrue(evidence['complete'])
        self.assertEqual(evidence['source_file_count'], 82)
        candidates = evidence['registration_candidates']
        self.assertEqual(len(candidates), 273)
        public = [r for r in candidates if r['supported_source_mapping'] and r['public_projected_identity']]
        self.assertEqual(len(public), 266)
        self.assertEqual(evidence['public_registration_annotation_counts'],
                         {'annotated_by_existing_check': 264, 'unresolved_index': 2})
        self.assertEqual(dict(Counter(r['annotation_status'] for r in public)),
                         evidence['public_registration_annotation_counts'])
        self.assertTrue(all(not r['runtime_reachability_established'] for r in candidates))
        absent = evidence['outside_loaded_public_candidates']
        self.assertEqual(len(absent), 50)
        self.assertTrue(all(r['projected_identity'].startswith(('hou.ui.', 'hou.qt.')) for r in absent))
        self.assertTrue(all(r['observed_parent'] is None and not r['observed_exposure'] for r in absent))
        self.assertEqual({r['projected_identity'] for r in public if r['annotation_status'] == 'unresolved_index'},
                         {'hou.ik.Joint.hasRotationLimits', 'hou.ik.Joint.hasTranslationLimits'})
        self.assertTrue(all(r['observed_exposure'] for r in public if r['annotation_status'] == 'unresolved_index'))
        for key in ('adapter_ref', 'test_ref', 'metadata_basis_ref', 'class_alias_basis_ref', 'primary_source_basis_ref'):
            ref = evidence[key]
            content = ((root / ref['file']).read_bytes() if 'file' in ref else
                       subprocess.check_output(['git', 'show', ref['source_revision'] + ':houdini/' + ref['path']], cwd=root))
            self.assertEqual(hashlib.sha256(content).hexdigest(), ref['sha256'])
        for key in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                    'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[key], 0)
        self.assertFalse(evidence['full_public_denominator_known'])

    def test_saved_primary_hou_census_retains_ui_and_alias_limits(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'tests/integration/hou-source-census-evidence.json').read_text())
        self.assertTrue(evidence['complete'])
        self.assertEqual(evidence['source_file_count'], 1)
        self.assertEqual([r['logical_path'] for r in evidence['source_modules']], ['hou.py'])
        self.assertLessEqual(evidence['source_ast_nodes'], evidence['source_selection_limits']['max_ast_nodes_per_file'])
        functions = [r for r in evidence['bindings'] if r['public'] and r['kind'] == 'function']
        comparison = evidence['name_comparison']
        self.assertEqual(len(functions), 6725)
        self.assertEqual({r['identity'] for r in functions}, {r['identity'] for r in comparison})
        self.assertEqual(len({r['identity'] for r in comparison}), len(comparison))
        self.assertEqual(dict(Counter(r['status'] for r in functions)), evidence['candidate_status_counts'])
        self.assertEqual(evidence['candidate_status_counts'],
                         {'annotated_by_existing_check': 6396, 'unresolved_index': 329})
        self.assertTrue(all(r['identity'].endswith(('__repr__', '__str__'))
                            for r in functions if r['status'] == 'unresolved_index'))
        absent = {r['identity'] for r in comparison if not r['observed_exposure']}
        self.assertEqual(len(absent), 234)
        groups = evidence['absent_name_groups']
        grouped = [name for group in groups for name in group['identities']]
        self.assertEqual(len(grouped), len(set(grouped)))
        self.assertEqual(set(grouped), absent)
        self.assertEqual(sum(g['candidate_count'] for g in groups), len(absent))
        for group in groups:
            self.assertEqual(group['candidate_count'], len(group['identities']))
            if group['classification'] == 'source_ui_prerequisite':
                self.assertIsNone(group['parent_observation'])
                self.assertIn(group['parent'].removeprefix('hou.'), group['source_gate']['deleted_namespace_names'])
            else:
                self.assertEqual(group['classification'], 'unexpanded_observed_class_alias')
                self.assertEqual(group['parent_observation']['canonical_binding'], 'hou.InvalidNodeName')
        self.assertEqual(evidence['source_ui_prerequisite_candidates'], 229)
        self.assertEqual(evidence['unexpanded_class_alias_candidates'], 5)
        for field in ('adapter_ref', 'resolver_ref', 'metadata_basis_ref'):
            ref = evidence[field]
            content = ((root / ref['file']).read_bytes() if 'file' in ref else
                       subprocess.check_output(['git', 'show', ref['source_revision'] + ':houdini/' + ref['path']], cwd=root))
            self.assertEqual(hashlib.sha256(content).hexdigest(), ref['sha256'])
        for key in ('newly_typed', 'existing_signature_improvements', 'property_annotation_improvements',
                    'native_usage_delta', 'installed_usage_delta'):
            self.assertEqual(evidence[key], 0)
        self.assertFalse(evidence['full_public_denominator_known'])

    def test_explicit_source_selection_is_bounded_and_preserves_default_pdg(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            libs = root / 'hfs/houdini/python3.13libs'
            libs.mkdir(parents=True)
            (libs / 'pdg').mkdir()
            (libs / 'pdg/__init__.py').write_text('def existing(): ...\n')
            (libs / 'hou.py').write_text('#' + 'x' * (2 * 1024 * 1024) + '\n'
                                        'raise AssertionError("must never execute")\ndef outside(): ...\n')
            stubs = root / 'stubs'
            (stubs / 'hou-stubs').mkdir(parents=True)
            (stubs / 'hou-stubs/__init__.pyi').write_text('def outside() -> int: ...\n')
            default = census(libs, stubs, {'pdg'})
            self.assertTrue(default['complete'])
            self.assertEqual([r['logical_path'] for r in default['source_modules']], ['pdg/__init__.py'])
            self.assertFalse(census(libs, stubs, set(), logical_paths=('hou.py',))['complete'])
            selected = census(libs, stubs, set(), logical_paths=('hou.py',),
                              max_files=1, max_file_bytes=8 * 1024 * 1024)
            self.assertTrue(selected['complete'])
            self.assertEqual(selected['source_file_count'], 1)
            self.assertEqual(selected['public_function_candidates'], 1)
            self.assertEqual(selected['candidate_status_counts'], {'annotated_by_existing_check': 1})
            for paths in ((), ('missing.py',), ('hou.py', 'hou.py')):
                result = census(libs, stubs, set(), logical_paths=paths)
                self.assertFalse(result['complete'])
                self.assertIn('limit', result)
            for limits in ({'max_files': 0}, {'max_nodes': 1}, {'max_total_bytes': 1}):
                result = census(libs, stubs, set(), logical_paths=('hou.py',),
                                max_file_bytes=8 * 1024 * 1024, **limits)
                self.assertFalse(result['complete'])
            (libs / 'hou.py').write_text('this is not valid Python!')
            self.assertFalse(census(libs, stubs, set(), logical_paths=('hou.py',))['complete'])

    def test_source_candidates_retain_shadowing_conditions_and_annotation_limits(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            libs = root / 'libs'
            libs.mkdir()
            (libs / 'hou.py').write_text('''
raise AssertionError('must not execute')
class Namespace:
    def typed(self): ...
    def loose(self): ...
    @property
    def value(self): ...
if condition:
    def conditional(): ...
Namespace = make_namespace()
''')
            stubs = root / 'stubs/hou-stubs'
            stubs.mkdir(parents=True)
            (stubs / '__init__.pyi').write_text('class Namespace:\n def typed(self) -> int: ...\n def loose(self): ...\n')
            result = census(libs, root / 'stubs', {'hou'}, logical_paths=('hou.py',))
            self.assertTrue(result['complete'])
            self.assertEqual(result['public_function_candidates'], 3)
            self.assertEqual(result['candidate_status_counts'],
                             {'unresolved_index': 1, 'needs_annotation': 1, 'annotated_by_existing_check': 1})
            self.assertEqual(result['public_property_candidates'], 1)
            self.assertEqual({r['kind'] for r in result['bindings'] if r['identity'] == 'hou.Namespace'},
                             {'class', 'dynamic_or_value_assignment'})
            conditional = next(r for r in result['bindings'] if r['identity'] == 'hou.conditional')
            self.assertTrue(conditional['locations'][0]['conditional_containers'])

    def test_functions_deduplicate_with_conditional_overload_locations(self):
        rows = source_bindings('''
if condition:
    @overload
    def read(x): ...
else:
    @overload
    def read(x, y): ...
def read(*args):
    def local(): ...
class Public:
    @property
    def value(self): ...
    @value.setter
    def value(self, value): ...
    async def fetch(self): ...
class _Private:
    def hidden(self): ...
''', 'pdg.example')
        read = next(row for row in rows if row['identity'] == 'pdg.example.read')
        self.assertEqual(len(read['locations']), 3)
        self.assertTrue(read['locations'][0]['conditional_containers'])
        self.assertTrue(read['locations'][1]['overload'])
        self.assertFalse(read['locations'][2]['conditional_containers'])
        self.assertFalse(any(row['identity'].endswith('.local') for row in rows))
        value = next(row for row in rows if row['identity'] == 'pdg.example.Public.value')
        self.assertEqual(value['kind'], 'property')
        self.assertEqual(len(value['locations']), 2)
        self.assertFalse(next(row for row in rows if row['identity'].endswith('.hidden'))['public'])
        with self.assertRaises(CensusLimit):
            source_bindings('def f(): ...', 'pdg.sample', max_nodes=1)

    def test_packages_imports_and_assignments_stay_potential_bindings(self):
        self.assertEqual(module_name('pdg/__init__.py'), 'pdg')
        self.assertEqual(module_name('pdg/types/f.py'), 'pdg.types.f')
        rows = source_bindings('''
import pdg.foo
import pdg.foo as explicit
from ..base import Item as PublicItem
from .values import *
Alias = PublicItem
Dynamic = factory()
''', 'pdg.types.feature')
        by_name = {row['identity']: row for row in rows}
        self.assertEqual(by_name['pdg.types.feature.pdg']['locations'][0]['origin'], 'pdg')
        self.assertEqual(by_name['pdg.types.feature.pdg']['locations'][0]['imported_module'], 'pdg.foo')
        self.assertEqual(by_name['pdg.types.feature.explicit']['locations'][0]['origin'], 'pdg.foo')
        self.assertEqual(by_name['pdg.types.feature.PublicItem']['locations'][0]['origin'], 'pdg.base.Item')
        self.assertEqual(by_name['pdg.types.feature.*']['kind'], 'star_import')
        self.assertEqual(by_name['pdg.types.feature.Alias']['kind'], 'assignment_alias')
        self.assertEqual(by_name['pdg.types.feature.Dynamic']['kind'], 'dynamic_or_value_assignment')

    def test_class_routes_require_same_owner_and_retain_unclassified_origins(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / '_pdg-stubs'
            folder.mkdir()
            (folder / '__init__.pyi').write_text(
                'class A:\n class Nested: ...\nclass B: ...\nif condition:\n class Conditional: ...\n')
            bindings = source_bindings(
                'from _pdg import A as Good, A as Wrong, A as Missing\n'
                'from pdgjob import Unresolved\nfrom _pdg import A as ViaStar, A as Ambiguous, A as Cycle, Conditional\n'
                'from _pdg.A import Nested\n', 'pdg.sample')
            for row in bindings:
                row['logical_path'] = 'pdg/sample.py'
            aliases = {'pdg.sample.Good': '_pdg.A', 'pdg.sample.Wrong': '_pdg.B',
                       'pdg.fallback.ViaStar': '_pdg.A', 'pdg.fallback.Ambiguous': '_pdg.A',
                       'pdg.second.Ambiguous': '_pdg.B',
                       'pdg.sample.Cycle': 'pdg.cyclic.Cycle',
                       'pdg.cyclic.Cycle': 'pdg.sample.Cycle',
                       'pdg.sample.Conditional': '_pdg.Conditional',
                       'pdg.sample.Nested': '_pdg.A.Nested'}
            result = class_route_inventory(root, bindings, aliases,
                                           {'pdg.sample': ['pdg.fallback', 'pdg.second']}, {})
            self.assertEqual(result['indexed_classes'], 4)
            rows = {row['identity']: row for row in result['imported_class_routes']}
            self.assertEqual(rows['pdg.sample.Good']['status'], 'matches_origin')
            self.assertEqual(rows['pdg.sample.Wrong']['status'], 'different_class')
            self.assertEqual(rows['pdg.sample.Missing']['status'], 'unresolved_route')
            self.assertEqual(rows['pdg.sample.ViaStar']['status'], 'matches_origin')
            self.assertEqual(rows['pdg.sample.Ambiguous']['status'], 'unresolved_route')
            self.assertEqual(rows['pdg.sample.Cycle']['status'], 'unresolved_route')
            self.assertEqual(rows['pdg.sample.Nested']['status'], 'matches_origin')
            self.assertTrue(rows['pdg.sample.Conditional']['origin_declaration']['locations'][0]['conditional_containers'])
            self.assertEqual(result['unclassified_import_origins'][0]['origin'], 'pdgjob.Unresolved')
            self.assertFalse(result['unclassified_import_origins'][0]['origin_root_selected'])
            with self.assertRaises(CensusLimit):
                class_route_inventory(root, bindings, aliases, {}, {}, max_file_bytes=1)

    def test_existing_extra_root_precedence_and_shipped_annotation_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            libs = root / 'hfs/houdini/python3.13libs'
            extra = root / 'hfs/houdini/pdg/types'
            (libs / 'pdg/types').mkdir(parents=True)
            extra.mkdir(parents=True)
            (libs / 'pdg/__init__.py').write_text('')
            (libs / 'pdg/types/shared.py').write_text('def base_only(x): ...\n')
            (extra / 'shared.py').write_text('raise AssertionError("must not execute")\ndef shadowed(x): ...\n')
            (extra / 'new.py').write_text('raise AssertionError("must not execute")\nfrom pdg.types.shared import base_only as exposed\nfrom pdg.types.shared import base_only as omitted\ndef loose(x): ...\n')
            stubs = root / 'stubs/pdg-stubs/types'
            stubs.mkdir(parents=True)
            (stubs / 'shared.pyi').write_text('def base_only(x: int) -> str: ...\n')
            (stubs / 'new.pyi').write_text('from .shared import base_only as exposed\ndef loose(x): ...\n')
            result = census(libs, root / 'stubs', {'pdg'})
            self.assertTrue(result['complete'])
            self.assertEqual(result['source_file_count'], 3)
            functions = {row['identity']: row for row in result['bindings'] if row['kind'] == 'function'}
            self.assertNotIn('pdg.types.shared.shadowed', functions)
            self.assertEqual(functions['pdg.types.shared.base_only']['status'], 'annotated_by_existing_check')
            self.assertEqual(functions['pdg.types.new.loose']['status'], 'needs_annotation')
            routes = {row['identity']: row for row in result['imported_function_routes']}
            self.assertTrue(routes['pdg.types.new.exposed']['target_found'])
            self.assertFalse(routes['pdg.types.new.omitted']['target_found'])
            self.assertEqual(routes['pdg.types.new.omitted']['origin_owner'], 'pdg.types.shared.base_only')
            self.assertIn('pdg.types', result['implicit_package_candidates'])
            self.assertEqual(result['source_modules_not_in_loaded_inventory'], ['pdg.types.new', 'pdg.types.shared'])
            stopped = census(libs, root / 'stubs', set(), max_file_bytes=1)
            self.assertFalse(stopped['complete'])
            self.assertIn('limit', stopped)
            self.assertTrue(stopped['source_modules'])
            self.assertEqual(stopped['newly_typed'], 0)
