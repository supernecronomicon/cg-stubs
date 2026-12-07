"""Check unresolved-import pruning with a generator path, raw MQ fixture root and output path."""
from pathlib import Path
import ast, hashlib, json, re, io, tokenize, sys
p = Path(sys.argv[1])
raw = Path(sys.argv[2])
tree = ast.parse(p.read_text())
names = {'resolve_import', 'strip_docstrings', 'strip_strings_and_comments', 'remove_unused_imports'}
nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names or (isinstance(n, ast.Assign) and any((isinstance(t, ast.Name) and t.id == 'DOCSTRING' for t in n.targets)))]
ns = {'ast': ast, 're': re, 'io': io, 'tokenize': tokenize}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(p), 'exec'), ns)
cases = [('explicit_public',
  'from pdg import CookError as CookError\n',
  {('pdg', 'CookError')},
  'from pdg import CookError as CookError\n',
  'pdg.utils.mq',
  False),
 ('implicit_unused',
  'from pdg import CookError\n',
  {('pdg', 'CookError')},
  '',
  'pdg.utils.mq',
  False),
 ('used_implicit',
  'from pdg import CookError\nx: CookError\n',
  {('pdg', 'CookError')},
  'from pdg import CookError\nx: CookError\n',
  'pdg.utils.mq',
  False),
 ('unrelated_origin',
  'from other import CookError\n',
  {('pdg', 'CookError')},
  'from other import CookError\n',
  'pdg.utils.mq',
  False),
 ('renamed_unused',
  'from pdg import CookError as _Error\n',
  {('pdg', 'CookError')},
  '',
  'pdg.utils.mq',
  False),
 ('mixed',
  'from pdg import CookError as CookError, Dictionary, ServiceManager as Manager\n',
  {('pdg', 'Dictionary'), ('pdg', 'ServiceManager'), ('pdg', 'CookError')},
  'from pdg import CookError as CookError\n',
  'pdg.utils.mq',
  False),
 ('private_selfalias',
  'from pdg import _Hidden as _Hidden\n',
  {('pdg', '_Hidden')},
  'from pdg import _Hidden as _Hidden\n',
  'pdg.utils.mq',
  False),
 ('relative_explicit',
  'from .. import CookError as CookError\n',
  {('pdg', 'CookError')},
  'from .. import CookError as CookError\n',
  'pdg.utils.mq',
  False),
 ('relative_implicit',
  'from .. import CookError\n',
  {('pdg', 'CookError')},
  '',
  'pdg.utils.mq',
  False)]
rows = []
for name, text, missing, expected, module, ispackage in cases:
    out = ns['remove_unused_imports'](text, module, ispackage, missing)
    passed = ast.dump(ast.parse(out)) == ast.dump(ast.parse(expected))
    rows.append({'case': name, 'passed': passed, 'input': text, 'expected': expected, 'actual': out})
for module, selected in [('mq', ['CookError', 'Dictionary', 'ServiceManager', 'serviceState']), ('simple_mq', ['CookError', 'ServiceManager', 'serviceState'])]:
    q = raw / (module + '.pyi')
    text = q.read_text()
    out = ns['remove_unused_imports'](text, 'pdg.utils.' + module, False, {('pdg', x) for x in selected})
    aliases = lambda s: sorted((a.name for n in ast.parse(s).body if isinstance(n, ast.ImportFrom) and n.module == 'pdg' for a in n.names if a.name in selected and a.asname == a.name))
    rows.append({'case': 'actual_raw_' + module, 'passed': aliases(out) == sorted(selected), 'raw_sha256': hashlib.sha256(q.read_bytes()).hexdigest(), 'expected_exports': sorted(selected), 'actual_exports': aliases(out)})
r = {'passed': all((x['passed'] for x in rows)), 'generator_sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'controls': rows, 'native_runs': 0, 'limits': 'Exact existing helper compiled from AST; two retained actual raw MQ fixtures plus nine lexical controls. Export intent preservation only, not runtime proof, full packaging or discovery.'}
target = Path(sys.argv[3])
assert not target.exists()
target.write_text(json.dumps(r, indent=2) + '\n')
print(json.dumps({'passed': r['passed'], 'completed': str(sum((x['passed'] for x in rows))) + '/' + str(len(rows)), 'failed': [x['case'] for x in rows if not x['passed']]}))
raise SystemExit(0 if r['passed'] else 1)
