from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.cold_case import prepare, audit
from scripts.verdict import write_check, verified, status

ROOT = Path(__file__).resolve().parents[1]


class BuildMethod(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name).resolve()
        self.source = self.root / 'brief.md'
        self.source.write_text('fresh input')
        self.out = self.root / 'work.md'
        self.out.write_text('selected result')

    def test_cold_copy(self):
        trial = self.root / 'trial'
        prepare(self.root, trial, ['brief.md'])
        packet = trial / 'packet'
        self.assertFalse((packet / 'work.md').exists())
        (packet / 'runs').mkdir()
        (packet / 'runs' / 'answer').write_text('draft')
        self.assertEqual(audit(trial), 1)
        with self.assertRaises(ValueError):
            prepare(self.root, trial, ['brief.md'])
        extra = packet / 'hint'
        extra.write_text('secret')
        with self.assertRaises(ValueError):
            audit(trial)
        extra.unlink()
        (packet / 'brief.md').write_text('edited')
        with self.assertRaises(ValueError):
            audit(trial)
        self.assertEqual(self.source.read_text(), 'fresh input')

    def test_reject_unintended_sources(self):
        (self.root / 'link').symlink_to(self.source)
        for name in ['link', '../brief.md', str(self.source), 'runs/answer', '.git/config', '.']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                prepare(self.root, self.root / 'trial', [name])

    def test_dependencies(self):
        step = self.root / 'step'
        check = write_check(step, 'step', True, 'Checked result', [self.out], [self.source])
        final = self.root / 'final'
        write_check(final, 'handoff', True, 'Selected result matches', [self.out], [check])
        self.assertTrue(verified(final, 'handoff', outputs=[self.out]))
        self.assertFalse(verified(final, 'handoff', outputs=[self.source]))
        self.assertFalse(verified(final, 'wrong'))
        self.source.write_text('changed')
        self.assertFalse(verified(final))
        write_check(final, 'handoff', True, 'Attempt with stale dependency', [self.out], [check])
        self.assertTrue(status(final).startswith('fail: '))
        check.write_text('pass\n')
        self.assertFalse(verified(step))
        with self.assertRaises(ValueError):
            write_check(step, 'step', True, 'Incomplete', [])

    def test_required_check(self):
        write_check(self.root, 'work', True, 'Result reviewed', [self.out])
        cmd = [sys.executable, '-B', str(ROOT/'scripts/verdict.py'), str(self.root), '--require', '.']
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        result = subprocess.run(cmd + ['--require', 'review'], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b'review/check.md missing', result.stdout)

    def test_example(self):
        example = (ROOT/'references/build-a-workflow.md').read_text().split("python3 -B - <<'PY'\n")[1].split('\nPY\n')[0]
        subprocess.run([sys.executable, '-B', '-c', example], cwd=ROOT, check=True)
