"""Check the reviewed wheel in an existing environment. Never installs packages."""

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
MODULES = ('hou', 'pdg', '_pdg', '_pdgutils', 'hwebserver', 'haio')
# This dependency is a submodule file, rather than a package __init__.pyi.
PROVIDER_FILES = {module: module + '-stubs/__init__.pyi' for module in MODULES}
PROVIDER_FILES['hrecipes.rtypes'] = 'hrecipes-stubs/rtypes.pyi'
PROVIDER_FILES['pdg.types.utils.sql'] = 'pdg-stubs/types/utils/sql.pyi'
PROVIDER_FILES['pdg.types.utils.usdfile'] = 'pdg-stubs/types/utils/usdfile.pyi'
PROVIDER_FILES['pdg.types.utils.genericfile'] = 'pdg-stubs/types/utils/genericfile.pyi'
PROVIDER_FILES['pdg.types.utils.attribute'] = 'pdg-stubs/types/utils/attribute.pyi'
PROVIDER_FILES['pdg.callback'] = 'pdg-stubs/callback.pyi'
PROVIDER_FILES['pdg.types.schedulers.pythonscheduler'] = 'pdg-stubs/types/schedulers/pythonscheduler.pyi'
PROVIDER_FILES['pdg.scheduler'] = 'pdg-stubs/scheduler.pyi'
PROVIDER_FILES['pdg.types.schedulers.prtractor'] = 'pdg-stubs/types/schedulers/prtractor.pyi'
PROVIDER_FILES['pdg.utils.mq'] = 'pdg-stubs/utils/mq.pyi'
PROVIDER_FILES['pdg.utils.simple_mq'] = 'pdg-stubs/utils/simple_mq.pyi'
PROVIDER_FILES['pdgutils'] = 'pdgutils-stubs/__init__.pyi'
PROVIDER_FILES['pdg.types.houdini.hqueue'] = 'pdg-stubs/types/houdini/hqueue.pyi'
PROVIDER_FILES['pdg.job.callbackserver'] = 'pdg-stubs/job/callbackserver.pyi'
PROVIDER_FILES['pdg.job.eventdispatch'] = 'pdg-stubs/job/eventdispatch.pyi'
PROVIDER_FILES['pdgjob.pdgmq'] = 'pdgjob-stubs/pdgmq.pyi'
PROVIDER_FILES['pdg.types.schedulers.local'] = 'pdg-stubs/types/schedulers/local.pyi'
PROVIDER_FILES['pdg.types.schedulers.tbdeadline'] = 'pdg-stubs/types/schedulers/tbdeadline.pyi'
PROVIDER_FILES['pdg.types.schedulers.tbdeadline_utils'] = 'pdg-stubs/types/schedulers/tbdeadline_utils.pyi'
PROVIDER_FILES['pdg.utils'] = 'pdg-stubs/utils/__init__.pyi'
PROVIDER_FILES['pdg.hda.ropconfig'] = 'pdg-stubs/hda/ropconfig.pyi'
PROVIDER_FILES['pdg.parms'] = 'pdg-stubs/parms.pyi'
PROVIDER_FILES['pdg.hda.ropwrapper'] = 'pdg-stubs/hda/ropwrapper.pyi'
PROVIDER_FILES['pdg.job.mqrelay'] = 'pdg-stubs/job/mqrelay.pyi'


def check_providers(provider_files, paths, log, scope='all'):
    """Always check core providers; focused runs also check every observed known provider."""
    if scope not in ('all', 'loaded'):
        raise ValueError('Unknown provider scope: ' + scope)
    mandatory = {*MODULES, 'hrecipes.rtypes'}
    providers = {}
    skipped = []
    for module, member in provider_files.items():
        pattern = re.compile(r'^LOG:  Parsing (.+) \(' + re.escape(module) + r'\)$')
        found = [m[1] for line in log.splitlines() if (m := pattern.fullmatch(line))]
        if scope == 'loaded' and module not in mandatory and not found:
            skipped.append(module)
            continue
        wanted = paths.get(member)
        if not (wanted is not None and len(found) == 1 and
                Path(found[0]).resolve() == Path(wanted).resolve()):
            raise RuntimeError('Wrong or missing installed provider for ' + module + ': ' + repr(found))
        providers[module] = wanted
    return providers, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', required=True, type=Path, help='Prepared wheel consumer interpreter')
    parser.add_argument('--wheel', required=True, type=Path, help='Existing reviewed wheel; never installed here')
    parser.add_argument('--generator-python', required=True, type=Path, help='Prepared source-mypy environment')
    parser.add_argument('--generator-root', type=Path, default=HERE.parents[1])
    parser.add_argument('--baseline-generator-root', type=Path, help='Optional unchanged root-PR base sources')
    parser.add_argument('--expect', choices=('candidate', 'baseline'), default='candidate')
    parser.add_argument('--additional-callers', nargs='+', type=Path, default=[])
    parser.add_argument('--additional-diagnostics', type=Path, help='Expected diagnostics keyed by unique caller basename')
    parser.add_argument('--sdk-qt-types', type=Path,
                        help='Opt-in existing SDK site-packages directory containing PySide6 types; never installs')
    parser.add_argument('--provider-scope', choices=('all', 'loaded'), default='all',
                        help='Require all catalogued providers (default), or core plus every loaded known provider')
    parser.add_argument('--output', required=True, type=Path, help='New directory for report and command logs')
    args = parser.parse_args()
    # Keep venv symlinks intact: resolving bin/python can select the system environment.
    consumer = str(args.python.absolute())
    generator_python = str(args.generator_python.absolute())
    wheel_path = args.wheel.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ)
    for key in ('VIRTUAL_ENV', 'PYTHONPATH', 'MYPYPATH'):
        env.pop(key, None)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    report = {'passed': False, 'checks': [], 'limitation':
              'Static caller and export checks only. No new native evidence or whole-API validation.'}

    def run(label, command, cwd):
        start = time.perf_counter()
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
        (output / (label + '.stdout')).write_text(result.stdout)
        (output / (label + '.stderr')).write_text(result.stderr)
        report['checks'].append({'label': label, 'command': command,
                                'seconds': time.perf_counter() - start, 'returncode': result.returncode})
        return result

    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    try:
        with tempfile.TemporaryDirectory(prefix='houdini-installed-check-') as temporary:
            temporary = Path(temporary)
            config = HERE / 'mypy.ini'
            provider_files = dict(PROVIDER_FILES)
            sdk_providers = {}
            if args.sdk_qt_types:
                sdk_root = args.sdk_qt_types.resolve()
                require(not any(char in str(sdk_root) for char in ('\n', '\r', ',', os.pathsep)),
                        'SDK type path cannot contain newline or mypy path separators')
                for module in ('QtCore', 'QtWidgets'):
                    path = sdk_root / 'PySide6' / (module + '.pyi')
                    require(path.is_file(), 'Missing existing SDK Qt types: ' + str(path))
                    sdk_providers['PySide6.' + module] = path
                require((sdk_root / 'PySide6' / 'py.typed').is_file(),
                        'Existing SDK PySide6 types need py.typed')
                config = temporary / 'sdk-qt.ini'
                config.write_text((HERE / 'mypy.ini').read_text() +
                                  '\nmypy_path = ' + str(sdk_root) +
                                  '\n\n[mypy-PySide6,PySide6.*]\nignore_errors = True\n')
                report['dependency_profile'] = {
                    'label': 'installed own stubs plus SDK dependency types',
                    'sdk_types_root': str(sdk_root),
                    'config': config.read_text(),
                    'config_sha256': hashlib.sha256(config.read_bytes()).hexdigest(),
                    'py_typed_sha256': hashlib.sha256(
                        (sdk_root / 'PySide6' / 'py.typed').read_bytes()).hexdigest(),
                    'suppressed_dependency_modules': ['PySide6', 'PySide6.*'],
                    'limitation': 'Does not prove candidate PySide6 installation, dependency stub cleanliness or native/UI behavior.'}
                provider_files.update({
                    'pdg.hda.savehda': 'pdg-stubs/hda/savehda.pyi',
                    'hutil.Qt': 'hutil-stubs/Qt/__init__.pyi',
                    'hutil.Qt.QtCore': 'hutil-stubs/Qt/QtCore.pyi',
                    'hutil.Qt.QtWidgets': 'hutil-stubs/Qt/QtWidgets.pyi'})
            # Query metadata without importing any Houdini module (the package is stubs only).
            query = """import importlib.metadata as m, json, sys
from pathlib import Path
d=m.distribution('types-houdini')
print(json.dumps({'python':sys.version,'mypy':m.version('mypy'),'types-houdini':d.version,
 'files':{str(f):str(Path(d.locate_file(f)).absolute()) for f in d.files or [] if '-stubs/' in str(f)}}))
"""
            result = run('distribution', [consumer, '-I', '-c', query], temporary)
            require(result.returncode == 0, 'Cannot inspect prepared consumer environment')
            installed = json.loads(result.stdout)
            paths = installed.pop('files')
            report['versions'] = installed
            report['wheel_sha256'] = hashlib.sha256(wheel_path.read_bytes()).hexdigest()
            with zipfile.ZipFile(wheel_path) as wheel:
                members = {n for n in wheel.namelist() if '-stubs/' in n and not n.endswith('/')}
                require(members and members == set(paths), 'Installed stub file list differs from wheel')
                for name in sorted(members):
                    require(Path(paths[name]).read_bytes() == wheel.read(name), 'Installed stub differs: ' + name)
                report['wheel_matches_installed_stub_files'] = len(members)
            report['fixture_sha256'] = {
                f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in
                (HERE / name for name in ('check_installed.py', 'positive.py', 'negative.py', 'mypy.ini',
                                         'expected-diagnostics.json', 'module_reexports.py'))}
            callers = [HERE / 'positive.py', HERE / 'negative.py',
                       *(path.resolve() for path in args.additional_callers)]
            expected = json.loads((HERE / 'expected-diagnostics.json').read_text())[args.expect]
            if args.additional_callers:
                require(args.additional_diagnostics is not None, 'Additional callers need diagnostic expectations')
                extra = json.loads(args.additional_diagnostics.read_text())
                require(not set(extra) & set(expected), 'Additional caller basenames must be unique')
                require(set(extra) == {p.name for p in args.additional_callers}, 'Additional caller expectations differ')
                expected.update(extra)
                report['additional_fixture_sha256'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in [*args.additional_callers, args.additional_diagnostics]}
            # No project config, current-directory stubs or inherited search path participates.
            command = [consumer, '-I', '-m', 'mypy', '--config-file', str(config),
                       '--strict', '--follow-imports=silent', '--no-incremental',
                       '--cache-dir', str(temporary / 'cache'), '--show-column-numbers',
                       '--show-error-codes', '--no-pretty', '--no-error-summary', '--verbose',
                       *(str(path) for path in callers)]
            result = run('installed-callers', command, temporary)
            actual = {name: [] for name in expected}
            report['notes'] = []
            for line in result.stdout.splitlines():
                if re.fullmatch(r'.+:\d+:\d+: note: .*', line):
                    report['notes'].append(line)
                    continue
                match = re.fullmatch(r'(.+):(\d+):(\d+): error: .*  \[([\w-]+)\]', line)
                require(match is not None, 'Unexpected mypy output: ' + line)
                filename = Path(match[1]).name
                require(filename in actual, 'Diagnostic outside caller fixtures: ' + line)
                actual[filename].append([int(match[2]), int(match[3]), match[4]])
            report['diagnostics'] = actual
            require(result.returncode == 1 and actual == expected, 'Caller diagnostics differ from expected')
            providers, skipped = check_providers(provider_files, paths, result.stderr, args.provider_scope)
            report['providers'] = providers
            report['provider_scope'] = {
                'requested': args.provider_scope,
                'mandatory': sorted((*MODULES, 'hrecipes.rtypes')),
                'validated': sorted(providers),
                'known_but_not_loaded': skipped,
                'limitation': ('Focused caller cohort only; omitted providers retain prior evidence, not new validation.'
                               if args.provider_scope == 'loaded' else 'All catalogued providers required.')}
            if sdk_providers:
                dependency_providers = {}
                for module, wanted in sdk_providers.items():
                    pattern = re.compile(r'^LOG:  Parsing (.+) \(' + re.escape(module) + r'\)$')
                    found = [m[1] for line in result.stderr.splitlines() if (m := pattern.fullmatch(line))]
                    require(len(found) == 1 and Path(found[0]).resolve() == wanted.resolve(),
                            'Wrong or missing SDK dependency provider for ' + module + ': ' + repr(found))
                    dependency_providers[module] = {
                        'path': str(wanted), 'sha256': hashlib.sha256(wanted.read_bytes()).hexdigest()}
                report['dependency_providers'] = dependency_providers
            result = run('generator-versions', [generator_python, '-I', '-c',
                         "import sys,importlib.metadata as m,json;print(json.dumps({"
                         "'python':sys.version,'mypy':m.version('mypy'),'libcst':m.version('libcst')}))"], temporary)
            require(result.returncode == 0, 'Cannot inspect prepared generator environment')
            report['generator_versions'] = json.loads(result.stdout)
            roots = [('candidate', args.generator_root)]
            if args.baseline_generator_root:
                roots.insert(0, ('baseline', args.baseline_generator_root))
            for label, root in roots:
                root = root.resolve()
                code = ("import sys;sys.path.insert(0,sys.argv[1]);import stubgen_houdini_libs as g;"
                        "g.run_stubgen(['--no-import','-o',sys.argv[2],sys.argv[3]])")
                generated = temporary / label
                result = run('module-export-' + label,
                             [generator_python, '-I', '-c', code, str(root), str(generated),
                              str(HERE / 'module_reexports.py')], temporary)
                require(result.returncode == 0, 'Stub generation failed: ' + label)
                stub = (generated / 'module_reexports.pyi').read_text()
                aliases = [(a.name, a.asname) for node in ast.parse(stub).body
                           if isinstance(node, ast.Import) for a in node.names]
                require((('haio', 'haio') in aliases) == (label == 'candidate'),
                        'Unexpected same-name export: ' + label)
                require(not any(alias in ('_private', 'alternate') for _, alias in aliases),
                        'Unintended alias exported: ' + label)
                report['generator_' + label] = {
                    'source_sha256': {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                                      for name in ('stubgen_houdini_libs.py', 'annotation_overlays.py')},
                    'aliases': aliases}
            report['passed'] = True
    except Exception as error:
        report['error'] = str(error)
    finally:
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
