import io
import queue
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from live import Run, rate, read_frames, save


class LiveTests(unittest.TestCase):
    def test_expiry(self):
        self.assertIsNone(rate([(0, 1, 5)], 3))

    def test_chain(self):
        self.assertEqual(rate([(1, 1, 5), (2, 2, 90), (2, 1, 15)], 2), 100)

    def test_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Run(42, 'en', queue.Queue())
            run.dest = Path(tmp)
            run.start = 50
            run.process = SimpleNamespace(stdout=io.StringIO(
                'Application,ProcessID,SwapChainAddress,CPUStartQPCTimeInMs,MsBetweenPresents\n'
                'secret.exe,42,0x78,51000,20\nother.exe,7,0x00,52000,30\n'
                'secret.exe,42,0x78,52000,NaN\n'))
            run.stream()
            path = run.dest / 'frames.csv'
            self.assertNotIn('exe', path.read_text())
            frames = read_frames(path, 42)
            self.assertEqual(list(frames[0]), [1.0])
            self.assertEqual(list(frames[1]), [20.0])
            report, values = save(run.dest, frames, [], [], 'en')
            self.assertEqual(values[0], 50)
            self.assertIn('Longest interval', report.read_text(encoding='utf-8'))
