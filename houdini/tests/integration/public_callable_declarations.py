"""Reverse a finite declaration cohort against pinned saved discovery records.

Declaration targets and recorded exposure spellings are not runtime identities.
Properties, fields and unrecorded wildcard/alias routes are outside this pass.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'annotate'))
from compare_public_versions import declaration_index, public, resolve

EVIDENCE = (
    'loaded-owner-reconciliation-evidence.json',
    'namespace-discovery-evidence.json',
    'pdg-source-reverse-crosswalk-evidence.json',
    'hou-source-census-evidence.json',
    'qt-source-class-discovery-evidence.json',
    'hou-forwarding-discovery-evidence.json',
    'compiled-qt-model-evidence.json',
    'initializer-discovery-evidence.json',
    'companion-source-evidence.json',
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def census(houdini):
    tests = houdini / 'tests/integration'
    declarations, aliases, stars, fingerprints = declaration_index(houdini / 'stubs')
    loaded = {name: json.loads((tests / name).read_text()) for name in EVIDENCE}
    integration_map = houdini / 'annotate/public-integration-map.json'
    mapping = json.loads(integration_map.read_text())
    direct = {route for route in declarations
              if route.startswith(('hou.', 'pdg.')) and public(route)}
    # Reuse recorded exposures only: no inferred wildcard export or alias closure.
    recorded = {route for row in mapping['rows'] for route in row['public_exposures']
                if route.startswith(('hou.', 'pdg.')) and public(route)}
    routes = direct | recorded
    targets = {route: resolve(route, declarations, aliases, stars) for route in sorted(routes)}
    matches = defaultdict(list)

    def add(route, evidence, kind, status, basis, original_kind=None):
        if not isinstance(route, str):
            return
        target = resolve(route, declarations, aliases, stars)
        if target:
            entry = {'route': route, 'evidence': evidence, 'evidence_kind': kind,
                     'original_status': status, 'original_kind': original_kind, 'basis': basis}
            if entry not in matches[target]:
                matches[target].append(entry)

    for name in EVIDENCE[:3]:
        data = loaded[name]
        for row in data.get('callables', data.get('rows', [])):
            if row.get('kind') == 'property':
                continue
            status = row.get('reconciliation_status', row.get('status', 'unspecified'))
            kind = 'source_function_correspondence' if name.startswith('pdg-source') else 'saved_metadata_correspondence'
            for key in ('identity', 'route_target', 'defining_owner_target', 'target_identity',
                        'established_sdk_owner', 'defining_owner_identity'):
                add(row.get(key), name, kind, status, key, row.get('kind'))
    name = 'hou-source-census-evidence.json'
    for row in loaded[name]['name_comparison']:
        add(row['identity'], name, 'source_lexical_correspondence', row['status'],
            'name_comparison; observed_exposure=' + str(row['observed_exposure']))
    name = 'qt-source-class-discovery-evidence.json'
    for row in loaded[name]['source_assessment']['rows']:
        for parent in row.get('literal_public_assignment_candidates', []):
            for method in row.get('methods', []):
                if not method['property_role']:
                    add(parent + '.' + method['name'], name, 'source_assignment_candidate',
                        method['disposition'], 'runtime_public_identity_established=' + str(row['runtime_public_identity_established']))
    name = 'hou-forwarding-discovery-evidence.json'
    for row in loaded[name]['factory_routes']:
        add(row['identity'], name, 'source_forwarding_correspondence', row['status'], 'factory_route')
    name = 'compiled-qt-model-evidence.json'
    # Embedded rows, not summary counts or class-only selected_records.
    for row in loaded[name]['native_observations'].get('member_rows', []):
        if row.get('kind') in ('callable', 'function'):
            add(row['candidate_route'], name, 'saved_compiled_metadata', row.get('kind'), 'embedded_native_row', row['kind'])
    name = 'initializer-discovery-evidence.json'
    for row in loaded[name]['module_aliases']:
        for member in row['direct_members']:
            if member['kind'] in ('callable', 'function'):
                add(member['projected_identity'], name, 'saved_module_alias_projection',
                    row['classification'], 'derived_only', member['kind'])
    name = 'companion-source-evidence.json'
    for row in loaded[name]['registration_candidates']:
        if row['supported_source_mapping'] and row.get('public_projected_identity'):
            add(row['projected_identity'], name, 'source_registration_correspondence',
                row['annotation_status'], 'runtime_reachability_established=' + str(row['runtime_reachability_established']), row['kind'])
    resolved = set(targets.values()) - {None}
    residual = sorted(resolved - matches.keys())
    by_parent = Counter(target.rsplit('.', 1)[0] for target in residual)
    return {
        'schema': 1, 'version': '22.0.508',
        'scope': 'Direct public hou/pdg callable declarations plus previously recorded map exposure spellings',
        'evidence_allowlist': {name: digest(tests / name) for name in EVIDENCE},
        'map_input_sha256': digest(integration_map),
        'current_stub_fingerprints': fingerprints,
        'resolver_sha256': digest(houdini / 'annotate/compare_public_versions.py'),
        'counts': {'direct_public_declarations': len(direct),
                   'additional_recorded_exposure_spellings': len(recorded - direct),
                   'public_route_spellings': len(routes),
                   'unresolved_route_spellings': sum(value is None for value in targets.values()),
                   'distinct_resolved_declaration_targets': len(resolved),
                   'targets_with_selected_correspondence': len(resolved & matches.keys()),
                   'targets_without_selected_correspondence': len(residual)},
        'public_routes': targets,
        'target_correspondences': {target: matches[target] for target in sorted(resolved & matches.keys())},
        'residual_parent_counts': dict(by_parent.most_common()),
        'residuals': [{'identity': target, 'declaration': declarations[target]} for target in residual],
        'unexpanded_star_edges': stars,
        'properties': 'unmeasured', 'fields': 'unmeasured', 'callable_kind': 'unspecified',
        'newly_typed': 0, 'existing_signature_improvements': 0,
        'native_usage_delta': 0, 'installed_usage_delta': 0,
        'full_public_denominator_known': False,
        'limits': [
            'Residual means no correspondence within this exact allowlist, never runtime absence.',
            'Original evidence kind/status retained. Lexical, conflicting and route-only matches are not confirmed runtime owners.',
            'No new wildcard expansion; explicit export exclusions and unrecorded alias/cycle/ambiguity boundaries remain outside this cohort.',
            'Distinct resolved declaration targets are not unique runtime owners. No cross-run object identity merging.',
            'Existing native/installed evidence is reused under original scope; no new usage, annotation or precision proof.',
        ],
    }


# Insert into the existing public_callable_declarations report owner.
def reconcile_binding_groups(rows, declarations, aliases, stars, *, version, native_result_sha256, relations=(), derived=(), public_root='hou'):
    """Crosswalk one saved capture; spelling/code matches never merge groups."""
    if version != "22.0.508" or not isinstance(native_result_sha256, str) or len(native_result_sha256) != 64 or set(native_result_sha256) - set("0123456789abcdef"):
        raise ValueError("Invalid capture/version key")
    if public_root not in ('hou', 'pdg'):
        raise ValueError('Unsupported public root')
    prefix = public_root + '.'
    grouped, seen = defaultdict(list), set()
    for row in rows:
        route = row['identity']
        if not route.startswith(prefix) or row['kind'] not in ('callable', 'function'):
            continue
        if row['provenance'] not in ('sdk_defined', 'sdk_inherited', 'foreign_defined_or_imported', 'foreign_inherited'):
            raise ValueError('Unclassified saved provenance: ' + route)
        key = row.get('canonical_binding')
        if not isinstance(key, str) or not key or not all(part.isidentifier() for part in key.split('.')):
            raise ValueError('Invalid saved canonical binding: ' + route)
        if route in seen:
            raise ValueError('Duplicate saved route: ' + route)
        seen.add(route)
        grouped[key].append(row)
    relation_index = defaultdict(list)
    for relation in relations:
        relation_index[relation['route']].append(relation)
    aliases_by_group = defaultdict(list)
    for row in derived:
        if not row['identity'].startswith(prefix) or not public(row['identity']):
            continue
        key = row['canonical_binding']
        if key not in grouped:
            raise ValueError('Alias has no saved group: ' + row['identity'])
        observed = row['observed_member_identity']
        if not any(r['identity'] == observed for r in grouped[key]):
            raise ValueError('Alias has no representative in its saved group: ' + observed)
        aliases_by_group[key].append(row)
    groups, unresolved = [], []
    for key, members in sorted(grouped.items()):
        route_rows, targets, established = [], set(), set()
        sdk = any(r['provenance'].startswith('sdk_') for r in members)
        for row in sorted(members, key=lambda r: r['identity']):
            route = row['identity']
            route_target = resolve(route, declarations, aliases, stars)
            owner = row.get('defining_owner_identity')
            owner_target = resolve(owner, declarations, aliases, stars) if owner else None
            frozen = {k: row.get(k) for k in (
                'provenance', 'defining_owner_identity', 'route_target',
                'defining_owner_target', 'established_sdk_owner',
                'reconciliation_status', 'annotation_status')}
            conflict = bool(route_target and owner_target and route_target != owner_target)
            foreign = row['provenance'].startswith('foreign_')
            current_owner = (owner_target if row['provenance'].startswith('sdk_') and row['kind'] != 'function'
                             and not conflict else None)
            status = ('foreign_contract' if foreign else 'conflicting_targets' if conflict
                      else 'resolved_sdk_owner' if current_owner
                      else 'metadata_index_correspondence' if owner_target
                      else 'route_only' if route_target else 'unresolved')
            targets.update(t for t in (route_target, owner_target) if t)
            if current_owner:
                established.add(current_owner)
            related = []
            for spelling in dict.fromkeys((route, owner)):
                related.extend(relation_index.get(spelling, []))
            route_rows.append({'identity': route, 'kind': row['kind'], 'frozen': frozen,
                               'current': {'route_target': route_target,
                                           'defining_owner_target': owner_target,
                                           'established_sdk_owner': current_owner,
                                           'reconciliation_status': status},
                               'evidence_relations': related})
        derived_rows = []
        for row in sorted(aliases_by_group[key], key=lambda r: r['identity']):
            target = resolve(row['identity'], declarations, aliases, stars)
            derived_rows.append({**row, 'current_route_target': target,
                                 'current_declaration': declarations.get(target)})
        group = {'canonical_binding': key, 'observed_routes': route_rows,
                 'provenance_counts': dict(sorted(Counter(r['provenance'] for r in members).items())),
                 'frozen_established_declaration_owners': sorted({r['established_sdk_owner'] for r in members
                                                                if r.get('established_sdk_owner')}),
                 'current_established_declaration_owners': sorted(established),
                 'current_declarations': {t: declarations[t] for t in sorted(targets)},
                 'derived_alias_routes': derived_rows,
                 'exclusion': None if sdk else 'foreign_only_saved_binding_group'}
        groups.append(group)
        residual = [r for r in route_rows if r['current']['reconciliation_status'] != 'resolved_sdk_owner']
        if sdk and residual:
            unresolved.append({'canonical_binding': key,
                               'routes': [{'identity': r['identity'],
                                           'reason': r['current']['reconciliation_status'],
                                           'evidence_relations': r['evidence_relations']} for r in residual],
                               'is_annotation_defect': False})
    counts = {'saved_exposure_routes': len(seen), 'same_child_binding_groups': len(groups),
              'SDK_provenance_binding_groups': sum(g['exclusion'] is None for g in groups),
              'foreign_only_binding_groups': sum(g['exclusion'] is not None for g in groups),
              'groups_without_frozen_established_owner': sum(g['exclusion'] is None and not g['frozen_established_declaration_owners'] for g in groups),
              'groups_with_unresolved_correspondence': len(unresolved),
              'current_distinct_established_declaration_owners': len({t for g in groups for t in g['current_established_declaration_owners']}),
              'derived_alias_routes': sum(len(g['derived_alias_routes']) for g in groups)}
    return {'capture_key': {'version': version, 'native_result_sha256': native_result_sha256}, 'groups': groups, 'unresolved_queue': unresolved, 'counts': counts}


BINDING_BASIS = {
    'hou-source-census-evidence.json': ('name_comparison', ('identity',)),
    'hou-forwarding-discovery-evidence.json': ('factory_routes', ('identity',)),
    'companion-source-evidence.json': ('registration_candidates', ('projected_identity',)),
    'function-code-provenance-evidence.json': ('function_records', ('identity',)),
    'inherited-route-conflicts-evidence.json': ('rows', ('identity',)),
}


def binding_inventory(houdini, public_root='hou'):
    """Reuse saved route membership and current AST declarations, without SDK imports."""
    if public_root not in ('hou', 'pdg'):
        raise ValueError('Unsupported public root')
    tests = houdini / 'tests/integration'
    basis = tests / 'loaded-provenance-metadata-evidence.json'
    capture = json.loads(basis.read_text())
    declarations, aliases, stars, fingerprints = declaration_index(houdini / 'stubs')
    refs = {'loaded-provenance-metadata-evidence.json': digest(basis)}
    relations = []
    binding_basis = dict(BINDING_BASIS)
    if public_root == 'pdg':
        binding_basis['pdg-source-reverse-crosswalk-evidence.json'] = ('rows', ('identity',))
    for name, (section, keys) in binding_basis.items():
        path = tests / name
        refs[name] = digest(path)
        for index, row in enumerate(json.loads(path.read_text())[section]):
            for key in keys:
                route = row.get(key)
                if not route or not route.startswith(public_root + '.'):
                    continue
                relations.append({'route': route,
                                  'evidence': name, 'section': section, 'record_index': index,
                                  'original_status': row.get('status', row.get('classification', row.get('source_code_status'))),
                                  'relation_only_not_binding_identity': True})
    alias_name = 'class-alias-reconciliation-evidence.json'
    alias_data = json.loads((tests / alias_name).read_text())
    assert alias_data['metadata_basis_ref']['sha256'] == refs[basis.name]
    refs[alias_name] = digest(tests / alias_name)
    derived = [{k: row[k] for k in ('identity', 'canonical_binding', 'observed_member_identity', 'derivation', 'observed_identity_collision')}
               | {'evidence': alias_name, 'section': 'callables', 'record_index': index}
               for index, row in enumerate(alias_data['callables'])]
    result = reconcile_binding_groups(capture['callables'], declarations, aliases, stars, version=capture['version'], native_result_sha256=capture['native_result_sha256'], relations=relations, derived=derived, public_root=public_root)
    for name in ('namespace-object-dispositions-evidence.json', 'class-type-alias-evidence.json',
                 'module-alias-exports-evidence.json', 'callable-field-index-evidence.json',
                 'pdg-source-reverse-crosswalk-evidence.json'):
        refs[name] = digest(tests / name)
    return {'schema': 1, 'version': capture['version'],
            'native_result_sha256': capture['native_result_sha256'],
            'canonical_key': ['version', 'native_result_sha256', 'canonical_binding'],
            'scope': f'Saved {public_root} callable/function routes in one pinned capture; properties and unobserved routes excluded',
            'basis_refs': refs, 'current_stub_fingerprints': fingerprints,
            'resolver_sha256': digest(houdini / 'annotate/compare_public_versions.py'),
            **result, 'frontiers': [
                {'boundary': 'properties/constants/classes/modules', 'status': 'outside_this_callable_cohort'},
                {'boundary': 'normal public UI/Qt registration', 'status': 'retained_graphical_prerequisite'},
                {'boundary': 'Tractor', 'status': 'retained_unavailable_external_runtime'},
                {'boundary': 'compiled/lazy/dynamic and source-only public routes', 'status': 'not_exhaustively_observed'}],
            'newly_typed_delta': 0, 'existing_signature_improvements': 0,
            'public_owner_discoveries': 0, 'native_usage_delta': 0, 'installed_usage_delta': 0,
            'full_public_unique_owner_denominator': None,
            'limits': ['Same-child binding groups and public declaration owners are different sets.',
                       'Current declaration/source/alias correspondence is not new runtime identity or usage.',
                       'Unresolved correspondence does not establish a missing or incorrect annotation.',
                       'Known specialization relations remain attached without reopening them as defects.',
                       'Full public unique denominator remains unknown; all four milestones remain open.']}


def binding_overlap(left, right):
    """Compare exact keys in one capture without merging declaration owners."""
    for inventory in (left, right):
        capture = inventory['capture_key']
        version, native = capture['version'], capture['native_result_sha256']
        if version != '22.0.508' or not isinstance(native, str) or len(native) != 64 or set(native) - set('0123456789abcdef'):
            raise ValueError('Invalid capture/version key')
    if left['capture_key'] != right['capture_key']:
        raise ValueError('Cannot compare different captures')
    def indexed(inventory):
        groups = {g['canonical_binding']: g for g in inventory['groups']}
        if len(groups) != len(inventory['groups']):
            raise ValueError('Duplicate saved group')
        return groups
    a, b = indexed(left), indexed(right)
    shared = sorted(a.keys() & b.keys())
    return {'capture_key': left['capture_key'],
            'left_groups': len(a), 'right_groups': len(b),
            'shared_groups': len(shared), 'union_groups': len(a.keys() | b.keys()),
            'shared_memberships': [
                {'canonical_binding': key,
                 'left_observed_routes': sorted(r['identity'] for r in a[key]['observed_routes']),
                 'right_observed_routes': sorted(r['identity'] for r in b[key]['observed_routes'])}
                for key in shared],
            'is_full_public_unique_owner_denominator': False}


if __name__ == '__main__':
    result = census(Path(__file__).resolve().parents[2])
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result['counts']))
