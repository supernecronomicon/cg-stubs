"""Compare frozen property exposures with explicit stub fields/accessors only.

This reuses the existing PDG value-heading AST walk and callable alias resolver;
it neither executes descriptors nor establishes writable behavior or identities.
"""
from collections import Counter
import ast
import hashlib
import json
from pathlib import Path
import sys

H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H / 'annotate'))
from compare_public_versions import declaration_index, public, resolve


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def value_declarations(sources):
    """Index explicit class fields/accessors from named source texts only."""
    values = {}
    def walk(body, module, relative, scope=''):
        for node in body:
            if isinstance(node, ast.ClassDef):
                walk(node.body, module, relative, scope + node.name + '.')
            elif scope and isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                values.setdefault(module + '.' + scope + node.target.id, []).append({
                    'role': 'annotated_field', 'file': relative, 'line': node.lineno,
                    'annotation': ast.unparse(node.annotation)})
            elif scope and isinstance(node, ast.FunctionDef):
                decorators = [ast.unparse(x) for x in node.decorator_list]
                if 'property' in decorators or any(x.endswith(('.getter', '.setter', '.deleter')) for x in decorators):
                    values.setdefault(module + '.' + scope + node.name, []).append({
                        'role': 'property_accessor', 'file': relative, 'line': node.lineno,
                        'accessor_role': 'getter' if 'property' in decorators else 'setter'
                        if any(x.endswith('.setter') for x in decorators) else 'other_accessor',
                        'return_annotation': ast.unparse(node.returns) if node.returns else None,
                        'argument_annotations': {a.arg: ast.unparse(a.annotation) if a.annotation else None
                            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs}})
    for module, relative, text in sources:
        walk(ast.parse(text).body, module, relative)
    return values


def cvar_source_aliases(source, declarations):
    """Reconcile exact generated-source aliases, without evaluating C++ globals."""
    rows = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Attribute):
            continue
        parent = node.value.value
        if not (isinstance(parent, ast.Attribute) and parent.attr == 'cvar'
                and isinstance(parent.value, ast.Name) and parent.value.id == '_hou'):
            continue
        targets = []
        for target in node.targets:
            spelling = ast.unparse(target)
            literal = isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
            identity = 'hou.' + spelling if literal else None
            matched = declarations.get(identity, [])
            # Retain distinct role/type contracts; file/line differences alone
            # do not make equivalent explicit declarations conflict.
            contracts = {json.dumps({k: d.get(k) for k in (
                'role', 'annotation', 'accessor_role', 'return_annotation',
                'argument_annotations')}, sort_keys=True) for d in matched}
            status = ('unresolved_source_alias' if not matched else
                      'conflicting_declarations' if len(contracts) > 1 else
                      'explicit_declaration')
            targets.append({'source_target': spelling, 'identity': identity,
                            'declarations': matched,
                            'status': status})
        rows.append({'literal_name': node.value.attr, 'source_line': node.lineno,
                     'alias_targets': targets})
    names = [r['literal_name'] for r in rows]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate literal cvar source name')
    return {'rows': sorted(rows, key=lambda r: r['literal_name']),
            'counts': {'literal_names': len(rows),
                       'alias_targets': sum(len(r['alias_targets']) for r in rows),
                       'conflicting_alias_targets': sum(t['status'] == 'conflicting_declarations'
                           for r in rows for t in r['alias_targets']),
                       'unresolved_alias_targets': sum(t['status'] != 'explicit_declaration'
                           for r in rows for t in r['alias_targets'])},
            'compiled_proxy_contents_enumerated': False,
            'newly_typed_delta': 0, 'existing_signature_improvements': 0}


def census(houdini):
    tests = houdini / 'tests/integration'
    basis = tests / 'loaded-provenance-metadata-evidence.json'
    docs_path = tests / 'pdg-unsupported-value-headings-evidence.json'
    saved = json.loads(basis.read_text())['properties']
    docs = json.loads(docs_path.read_text())['dispositions']
    _, aliases, stars, fingerprints = declaration_index(houdini / 'stubs')
    sources = []
    for relative in fingerprints:
        rel = Path(relative)
        module = '.'.join((rel.parts[0].removesuffix('-stubs'), *rel.parts[1:])).removesuffix('.pyi').removesuffix('.__init__')
        sources.append((module, relative, (houdini / 'stubs' / relative).read_text()))
    values = value_declarations(sources)
    doc_rows = {}
    for row in docs:
        doc_rows.setdefault(row['identity'], []).append({
            'declaration_category': row['declaration_category'],
            'value_declaration_target': row['value_declaration_target'],
            'explicit_internal_tag': row['explicit_internal_tag']})
    if len({row['identity'] for row in saved}) != len(saved):
        raise ValueError('Duplicate saved property exposure')
    rows = []
    for source in saved:
        identity = source['identity']
        if not identity.startswith(('hou.', 'pdg.')) or not public(identity):
            continue
        owner = source.get('defining_owner_identity')
        route_target = resolve(identity, values, aliases, stars)
        owner_target = resolve(owner, values, aliases, stars) if owner else None
        conflict = bool(route_target and owner_target and route_target != owner_target)
        selected = None if conflict else owner_target or route_target
        declarations = values.get(selected, [])
        roles = sorted({x['role'] for x in declarations})
        provenance = source['provenance']
        status = ('conflicting_route_and_owner_targets' if conflict else
                  'conflicting_value_roles' if len(roles) > 1 else
                  roles[0] if roles else 'no_explicit_value_declaration')
        rows.append({'identity': identity, 'owner_metadata': owner,
                     'original_provenance': provenance, 'declared_here': source['declared_here'],
                     'descriptor_kind': source['descriptor_kind'],
                     'route_target': route_target, 'owner_target': owner_target,
                     'selected_declaration_target': selected, 'declarations': declarations,
                     'status': status, 'prior_PDG_heading_dispositions': doc_rows.get(identity, [])})
    residuals = [r for r in rows if r['original_provenance'].startswith('sdk_')
                 and r['status'] in ('no_explicit_value_declaration',
                 'conflicting_route_and_owner_targets', 'conflicting_value_roles')]
    precision_candidates = []
    for row in rows:
        for declaration in row['declarations']:
            if declaration['role'] == 'annotated_field':
                annotation = declaration['annotation']
            elif declaration['accessor_role'] == 'getter':
                annotation = declaration['return_annotation']
            else:
                continue
            annotation_tree = ast.parse(annotation, mode='eval') if annotation else None
            if annotation_tree is None or any(
                    isinstance(n, ast.Name) and n.id == 'Any' or
                    isinstance(n, ast.Attribute) and n.attr == 'Any'
                    for n in ast.walk(annotation_tree)):
                precision_candidates.append({'identity': row['identity'],
                    'declaration_target': row['selected_declaration_target'],
                    'declaration': declaration, 'reason': 'missing annotation or explicit Any token'})
    return {'schema': 1, 'version': '22.0.508',
            'input_refs': {str(p.relative_to(houdini)): digest(p) for p in (basis, docs_path)},
            'current_stub_fingerprints': fingerprints,
            'resolver_sha256': digest(houdini / 'annotate/compare_public_versions.py'),
            'counts': {'saved_property_rows': len(saved), 'public_exposures': len(rows),
                      'distinct_defining_owner_member_spellings': len({r['owner_metadata'] for r in rows}),
                      'explicit_value_declaration_names': len(values),
                      'matched_prior_PDG_heading_exposures': sum(bool(r['prior_PDG_heading_dispositions']) for r in rows),
                      'unexplained_SDK_exposures': len(residuals)},
            'status_counts': dict(Counter(r['status'] for r in rows)),
            'provider_classification_counts': dict(Counter(r['original_provenance'] for r in rows)),
            'provenance_by_status': dict(Counter(r['original_provenance'] + ':' + r['status'] for r in rows)),
            'metadata_member_residual_counts': dict(Counter(r['identity'].rsplit('.', 1)[1] for r in residuals)),
            'precision_candidates': precision_candidates,
            'residual_parent_counts': dict(Counter(r['identity'].rsplit('.', 1)[0] for r in residuals).most_common()),
            'rows': rows, 'residuals': residuals,
            'newly_typed': 0, 'existing_signature_improvements': 0,
            'property_annotation_improvements': 0, 'native_usage_delta': 0,
            'installed_usage_delta': 0, 'full_public_denominator_known': False,
            'limits': ['Saved public exposures only; dynamic/unloaded properties outside this cohort remain unknown.',
                       'Defining owner/member spellings and declaration targets are not unique runtime identities.',
                       'Explicit fields/accessors establish declaration correspondence only, not correct types, getters/setters or writability.',
                       'Inherited/alias routes, conflicting targets, foreign contracts and unresolved owner metadata remain separate.',
                       'PDG heading dispositions retain their original internal/public and evidence limits. No new native, installed or annotation proof.']}


if __name__ == '__main__':
    result = census(H)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'counts': result['counts'], 'status_counts': result['status_counts'],
                      'metadata_residual_counts': result['metadata_member_residual_counts'],
                      'precision_candidates': [r['identity'] for r in result['precision_candidates']]}))
