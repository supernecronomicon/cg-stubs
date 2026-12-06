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


if __name__ == '__main__':
    result = census(Path(__file__).resolve().parents[2])
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result['counts']))
