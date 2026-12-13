import tempfile
import unittest
from pathlib import Path

from kareiz import read_frames, stats
from report import render


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'data.csv'
        self.path.write_text(
            'Application,ProcessID,SwapChainAddress,TimeInSeconds,CPUStartQPCTimeInMs,MsBetweenPresents\n'
            'private.exe,1,A,1,11000,10\nprivate.exe,1,A,2,12000,20\n'
            'private.exe,1,B,3,13000,50\nother.exe,2,A,4,14000,80\n'
            'private.exe,1,A,4,14000,nan\nprivate.exe,1,A,5,15000,0\n')

    def test_dominant_chain(self):
        self.assertEqual(list(read_frames(self.path)[1]), [10, 20])

    def test_pid(self):
        self.assertEqual(list(read_frames(self.path, 2)[1]), [80])

    def test_missing(self):
        with self.assertRaises(ValueError):
            read_frames(self.path, 3)

    def test_qpc(self):
        self.assertEqual(list(read_frames(self.path, 1, 10)[0]), [1, 2])

    def test_stats(self):
        self.assertEqual(stats([10] * 99 + [50]), [1000/10.4, 20, 10.4, 10])

    def test_short(self):
        self.assertIsNone(stats([10] * 99)[1])

    def test_empty(self):
        self.path.write_text('')
        with self.assertRaises(ValueError):
            read_frames(self.path)

    def test_privacy(self):
        frames = read_frames(self.path)
        html = render('en', False, frames, stats(frames[1]), [], [(1, 'd')])
        self.assertIn('FPS drop', html)
        self.assertNotIn('private.exe', html)
        self.assertNotIn('https:', html)

    def test_missing_sensors(self):
        html = render('tr', False, None, [], [{'s': 1, 'cpu_pct': 25}], [])
        self.assertIn('FPS hesaplanmadı', html)
        self.assertNotIn('gpu_C', html)
