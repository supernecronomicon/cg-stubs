"""Focused checks must preserve provider provenance and full-mode obligations."""
import unittest

from check_installed import MODULES, PROVIDER_FILES, check_providers


class ProviderScopeTests(unittest.TestCase):
    def setUp(self):
        self.files = dict(PROVIDER_FILES)
        self.paths = {member: '/isolated/site-packages/' + member for member in self.files.values()}
        self.core = {*MODULES, 'hrecipes.rtypes'}

    def log(self, modules):
        return '\n'.join('LOG:  Parsing ' + self.paths[self.files[module]] + ' (' + module + ')'
                         for module in modules)

    def test_default_requires_full_catalog(self):
        with self.assertRaisesRegex(RuntimeError, 'pdg.types.utils.sql'):
            check_providers(self.files, self.paths, self.log(self.core))
        full = check_providers(self.files, self.paths, self.log(self.files))
        self.assertEqual(full, check_providers(self.files, self.paths, self.log(self.files), 'all'))
        self.assertEqual(set(full[0]), set(self.files))
        self.assertEqual(full[1], [])

    def test_loaded_reports_unobserved_optional_providers(self):
        providers, skipped = check_providers(self.files, self.paths, self.log(self.core), 'loaded')
        self.assertEqual(set(providers), self.core)
        self.assertEqual(set(skipped), set(self.files) - self.core)

    def test_loaded_requires_every_core_provider(self):
        for module in self.core:
            with self.subTest(module=module), self.assertRaises(RuntimeError):
                check_providers(self.files, self.paths, self.log(self.core - {module}), 'loaded')

    def test_loaded_validates_observed_optional_provider(self):
        modules = self.core | {'pdg.types.utils.sql'}
        providers, skipped = check_providers(self.files, self.paths, self.log(modules), 'loaded')
        self.assertEqual(set(providers), modules)
        self.assertNotIn('pdg.types.utils.sql', skipped)

    def test_wrong_or_duplicate_optional_provider_rejected(self):
        log = self.log(self.core)
        module = 'pdg.types.utils.sql'
        good = self.log([module])
        for extra in (good.replace('/isolated/', '/foreign/'), good + '\n' + good):
            with self.subTest(extra=extra), self.assertRaises(RuntimeError):
                check_providers(self.files, self.paths, log + '\n' + extra, 'loaded')

    def test_wrong_or_duplicate_core_provider_rejected(self):
        log = self.log(self.core)
        for changed in (log.replace('/isolated/site-packages/hou-stubs', '/foreign/hou-stubs'),
                        log + '\n' + self.log(['hou'])):
            with self.subTest(log=changed), self.assertRaises(RuntimeError):
                check_providers(self.files, self.paths, changed, 'loaded')

    def test_sdk_own_catalog_additions_follow_same_rule(self):
        self.files['hutil.Qt'] = 'hutil-stubs/Qt/__init__.pyi'
        self.paths[self.files['hutil.Qt']] = '/isolated/site-packages/' + self.files['hutil.Qt']
        providers, _ = check_providers(self.files, self.paths, self.log(self.core | {'hutil.Qt'}), 'loaded')
        self.assertIn('hutil.Qt', providers)
        with self.assertRaises(RuntimeError):
            check_providers(self.files, self.paths, self.log(self.core), 'all')

    def test_invalid_scope_rejected(self):
        with self.assertRaises(ValueError):
            check_providers(self.files, self.paths, '', 'typo')


if __name__ == '__main__':
    unittest.main()
