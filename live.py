"""One local session. Only selected game PID and numeric counters are retained."""
import csv
import ctypes as c
import hashlib
import os
import queue
import subprocess as sp
import sys
import threading
import time
import uuid
from collections import Counter, deque
from datetime import datetime
from pathlib import Path
from statistics import fmean

from kareiz import PM, SHA, read_frames, stats
from report import render
from sensors import Sensors, COUNTERS, GPU

HOME = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
GAMES = {'dota2.exe': 'Dota 2', 'league of legends.exe': 'League of Legends',
         'cs2.exe': 'Counter-Strike 2', 'valorant-win64-shipping.exe': 'VALORANT',
         'r5apex.exe': 'Apex Legends', 'gta5.exe': 'GTA V', 'eldenring.exe': 'Elden Ring',
         'fortniteclient-win64-shipping.exe': 'Fortnite', 'rocketleague.exe': 'Rocket League'}


def games():
    exe = Path(os.environ['SystemRoot']) / 'System32' / 'tasklist.exe'
    out = sp.check_output([str(exe), '/FO', 'CSV', '/NH'], creationflags=sp.CREATE_NO_WINDOW,
                          timeout=8).decode('mbcs', errors='replace')
    return {f'{GAMES[r[0].lower()]}  ·  {r[1]}': int(r[1]) for r in csv.reader(out.splitlines())
            if len(r) > 1 and r[0].lower() in GAMES and r[1].isdigit()}


def save(folder, frames, rows, events, lang):
    scores = stats(frames[1]) if frames else []
    path = folder / 'report.html'
    with path.open('x', encoding='utf-8') as f:
        f.write(render(lang, False, frames, scores, rows, events))
    return path, scores


def folder():
    dest = HOME / 'runs' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    dest.mkdir(parents=True)
    return dest


def pm_path():
    path = HOME / 'tools' / PM
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError('PresentMon 2.6.1 SHA-256')
    return str(path)


def ram():
    data = (c.c_uint64 * 8)()
    data[0] = 64
    if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(data)) and data[1]:
        return round(100 * (1 - data[2] / data[1]), 1)


def rate(points, now):
    recent = [(chain, v) for t, chain, v in points if now - 2 <= t <= now]
    if not recent:
        return None
    leader = Counter(k for k, v in recent).most_common(1)[0][0]
    return 1000 / fmean(v for k, v in recent if k == leader)


class Run:
    def __init__(self, pid, lang, messages):
        self.pid, self.lang, self.send = pid, lang, messages.put
        self.stop = threading.Event()
        self.events = queue.Queue()
        self.points = deque(maxlen=20000)
        self.lock = threading.Lock()
        self.session = 'KareIz' + uuid.uuid4().hex
        self.process = None

    def stream(self):
        with self.process.stdout as src, (self.dest / 'frames.csv').open('x', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['ProcessID', 'SwapChainAddress', 'TimeInSeconds', 'MsBetweenPresents'])
            for line in csv.DictReader(src):
                try:
                    if int(line['ProcessID']) != self.pid:
                        continue
                    t = float(line['CPUStartQPCTimeInMs']) / 1000 - self.start
                    ms = float(line['MsBetweenPresents'])
                    chain = int(line['SwapChainAddress'], 0)
                    if not (0 <= t < 15000 and 0 < ms < 15000000):
                        continue
                except (ValueError, KeyError, TypeError):
                    continue
                writer.writerow([self.pid, chain, round(t, 6), ms])
                with self.lock:
                    self.points.append((t, chain, ms))

    def collect(self):
        self.dest = folder()
        sensor = Sensors()
        rows, marks = [], []
        self.start = time.perf_counter()
        try:
            if self.pid:
                flags = [pm_path(), '--process_id', str(self.pid), '--session_name', self.session,
                         '--qpc_time_ms', '--no_track_input', '--no_track_gpu', '--no_track_display',
                         '--no_console_stats', '--output_stdout', '--terminate_on_proc_exit',
                         '--timed', '14400', '--terminate_after_timed']
                self.process = sp.Popen(flags, stdout=sp.PIPE, stderr=sp.DEVNULL, text=True,
                                        errors='replace', creationflags=sp.CREATE_NO_WINDOW)
                reader = threading.Thread(target=self.stream, daemon=True)
                reader.start()
            with (self.dest / 'system.csv').open('x', newline='') as f, (
                    self.dest / 'events.csv').open('x', newline='') as e:
                writer = csv.DictWriter(f, ['s', *COUNTERS, *GPU, 'ram_pct'])
                writer.writeheader()
                markers = csv.writer(e)
                markers.writerow(['s', 'event'])
                due = 1
                while True:
                    now = time.perf_counter() - self.start
                    while not self.events.empty():
                        ts, key = self.events.get()
                        marks.append((ts - self.start, key))
                        markers.writerow(marks[-1])
                        e.flush()
                    if self.stop.is_set() or now >= 14400:
                        break
                    if now >= due:
                        row = dict(s=round(now, 3), **sensor.sample())
                        usage = ram()
                        if usage is not None:
                            row['ram_pct'] = usage
                        rows.append(row)
                        writer.writerow(row)
                        f.flush()
                        with self.lock:
                            fps = rate(self.points, now)
                        self.send(('tick', row, fps))
                        due = now + 1
                    if self.process and self.process.poll() is not None:
                        if self.process.returncode or not self.points:
                            self.send(('pm_error', self.process.returncode))
                            self.pid = None
                            break
                        break
                    self.stop.wait(.08)
        finally:
            sensor.close()
            if self.process:
                if self.process.poll() is None:
                    sp.run([pm_path(), '--session_name', self.session, '--terminate_existing_session'],
                           creationflags=sp.CREATE_NO_WINDOW, timeout=12, check=True)
                self.process.wait(timeout=12)
                reader.join(10)
                if reader.is_alive():
                    raise TimeoutError('PresentMon CSV')
        if not self.pid and not rows:
            return None, []
        frames = read_frames(self.dest / 'frames.csv', self.pid) if self.pid and self.points else None
        return save(self.dest, frames, rows, marks, self.lang)
