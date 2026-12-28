"""The check of the ticket and rule numbers, in a small git repository of its own."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

from django.conf import settings

SCRIPT = settings.BASE_DIR / 'tools' / 'check_rule_numbers.py'
FSD = '**R-01 (B-3) The processor fits.** Not like R-55.\n\n- An example of R-56.\n'


class RuleNumberTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        # The script reads the FSD next to its own folder, so it gets a copy here.
        self.script = self.folder / 'tools' / SCRIPT.name
        self.script.parent.mkdir()
        self.script.write_text(SCRIPT.read_text(encoding='utf-8'), encoding='utf-8')
        self.write_fsd(FSD)
        self.git('init', '--quiet', '--initial-branch=main')
        self.commit('Start: no number, but it is on main already')
        self.git('switch', '--quiet', '--create', 'work')

    def write_fsd(self, text):
        fsd = self.folder / 'docs' / 'fsd.md'
        fsd.parent.mkdir(exist_ok=True)
        fsd.write_text(text, encoding='utf-8')

    def git(self, *arguments):
        # Without the settings of this computer, such as signed commits.
        subprocess.run(
            ['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.com', *arguments],
            cwd=self.folder, check=True, capture_output=True,
            env={**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'})

    def commit(self, message):
        self.git('commit', '--quiet', '--allow-empty', '--message', message)

    def check(self, status, *arguments):
        """Run the script, compare its exit status and return what it prints."""
        answer = subprocess.run(
            [sys.executable, str(self.script), *arguments],
            cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(answer.returncode, status, answer.stdout + answer.stderr)
        return answer.stdout + answer.stderr

    def test_r00_good_title_and_commits(self):
        self.commit('SHOP-3 R-01: The processor fits')
        self.commit('SHOP-41 R-00: Work that no rule asks for')
        self.assertIn('Checked: 3. Wrong: 0.', self.check(0, '--title', 'SHOP-3 R-01: Fits'))

    def test_r00_wrong_titles(self):
        for title in ('', 'Fix the cart', 'SHOP-3: Fits', 'R-01: Fits', 'SHOP-3 R-1: Fits',
                      'SHOP-3 R-011: Fits', 'SHOP- R-01: Fits'):
            with self.subTest(title=title):
                self.assertIn('The title has no ticket and rule', self.check(1, '--title', title))

    def test_r00_rule_without_a_heading_in_the_fsd(self):
        for rule in ('R-99', 'R-55', 'R-56'):
            with self.subTest(rule=rule):
                self.assertIn(
                    f'names {rule}, which is not in docs/fsd.md',
                    self.check(1, '--title', f'SHOP-3 {rule}: Fits'))

    def test_r00_second_rule_in_a_title_is_checked_too(self):
        self.assertIn('names R-99', self.check(1, '--title', 'SHOP-3 R-01, SHOP-4 R-99: Fits'))

    def test_r00_wrong_commit_between_good_ones(self):
        self.commit('SHOP-3 R-01: First')
        self.commit('Forgot the number')
        self.commit('SHOP-3 R-01: Last')
        output = self.check(1, '--title', 'SHOP-3 R-01: Fits')
        self.assertIn('Forgot the number', output)
        self.assertIn('Checked: 4. Wrong: 1.', output)

    def test_r00_merge_commit_is_not_checked(self):
        self.commit('SHOP-3 R-01: On the branch')
        self.git('switch', '--quiet', 'main')
        self.commit('No number, on main')
        self.git('switch', '--quiet', 'work')
        self.git('merge', '--quiet', '--no-ff', '--message', "Merge branch 'main' into work", 'main')
        self.assertIn('Checked: 1. Wrong: 0.', self.check(0))

    def test_r00_check_that_cannot_run_is_not_green(self):
        self.assertIn('Cannot check', self.check(2, '--base', 'no-such-branch'))
        self.write_fsd('## R-01 with another kind of heading\n')
        self.assertIn('Cannot check', self.check(2))
