"""Kareİz / local Windows game performance reports."""
import argparse
import csv
import hashlib
import math
import os
import statistics as st
import subprocess
import time
from array import array
from collections import Counter
from datetime import datetime
from pathlib import Path

from sensors import COUNTERS, GPU, Sensors
from report import render

ROOT = Path(__file__).resolve().parent
PM = 'PresentMon-2.6.1-x64.exe'
SHA = '809c339627136cb618b1c702a330045614d90bed42a9a4c74f0d817d8142845a'


def read_frames(path, pid=None, origin=None):
    """Use only the dominant PID/swap chain. Never mix game and overlay."""
    counts = Counter()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if not {'ProcessID', 'SwapChainAddress', 'MsBetweenPresents'} <= set(reader.fieldnames or []):
            raise ValueError('PresentMon CSV format / CSV biçimi')
        for r in reader:
            if pid is None or r['ProcessID'] == str(pid):
                counts[r['ProcessID'], r['SwapChainAddress']] += 1
        if not counts:
            raise ValueError('No matching frames / Eşleşen kare yok')
        key = counts.most_common(1)[0][0]
        stream.seek(0)
        ms, seconds = array('d'), array('d')
        for r in csv.DictReader(stream):
            if (r['ProcessID'], r['SwapChainAddress']) != key:
                continue
            try:
                value = float(r['MsBetweenPresents'])
                t = (float(r['CPUStartQPCTimeInMs']) / 1000 - origin
                     if origin is not None else float(r['TimeInSeconds']))
            except (ValueError, TypeError, KeyError):
                continue
            if math.isfinite(value) and value > 0 and math.isfinite(t) and t >= 0:
                seconds.append(t)
                ms.append(value)
    if not ms:
        raise ValueError('No valid intervals / Geçerli kare aralığı yok')
    return seconds, ms


def stats(ms):
    b = sorted(ms)
    n = len(b)
    return [1000 / st.fmean(b),
            1000 / st.fmean(b[-math.ceil(n / 100):]) if n >= 100 else None,
            st.fmean(b), b[math.ceil(.99 * n) - 1]]


def capture(folder, args):
    import msvcrt
    sensors = Sensors()
    rows, marks = [], []
    try:
        start = time.perf_counter()
        if args.pid:
            exe = ROOT / 'tools' / PM
            if hashlib.sha256(exe.read_bytes()).hexdigest() != SHA:
                raise ValueError('Unexpected binary / PresentMon özeti eşleşmedi')
            flags = ['--process_id', str(args.pid), '--session_name', 'KareIz' + str(os.getpid()),
                     '--qpc_time_ms', '--no_track_input', '--no_track_gpu', '--no_track_display',
                     '--no_console_stats', '--terminate_on_proc_exit', '--timed', str(args.seconds),
                     '--terminate_after_timed', '--output_file', str(folder / 'frames.csv')]
            os.startfile(str(exe), 'runas', subprocess.list2cmdline(flags), str(exe.parent), 0)
        print('D = FPS drop / düşüş   R = reconnect / yeniden bağlantı')
        end = time.perf_counter() + args.seconds
        with (folder / 'system.csv').open('x', newline='') as f, (folder / 'events.csv').open('x', newline='') as e:
            writer = csv.DictWriter(f, ['s', *COUNTERS, *GPU])
            writer.writeheader()
            events = csv.writer(e)
            events.writerow(['s', 'event'])
            due = time.perf_counter() + .95
            while time.perf_counter() < end:
                now = time.perf_counter()
                elapsed = round(now - start, 3)
                if msvcrt.kbhit():
                    key = msvcrt.getwch().lower()
                    if key in ('d', 'r'):
                        marks.append((elapsed, key))
                        events.writerow(marks[-1])
                        e.flush()
                        print(elapsed, key)
                if now >= due:
                    rows.append(dict(s=elapsed, **sensors.sample()))
                    writer.writerow(rows[-1])
                    f.flush()
                    due += 1
                time.sleep(.05)
    finally:
        sensors.close()
    frames = None
    if args.pid:
        for attempt in range(16):
            try:
                frames = read_frames(folder / 'frames.csv', args.pid, start)
                break
            except (OSError, ValueError) as exc:
                if attempt == 15:
                    print('FPS unavailable / FPS alınamadı', exc)
                else:
                    time.sleep(1)
    return frames, rows, marks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', choices=['tr', 'en'], default='tr')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--csv', type=Path, help='PresentMon CSV')
    mode.add_argument('--seconds', type=int, help='Windows capture / Windows ölçümü (3–14400)')
    mode.add_argument('--demo', action='store_true')
    parser.add_argument('--pid', type=int, help='game process ID / oyun işlem kimliği')
    parser.add_argument('--output', type=Path, default=ROOT / 'runs')
    args = parser.parse_args()
    if args.pid is not None and (args.pid <= 0 or args.demo):
        parser.error('PID')
    if args.seconds is not None and (os.name != 'nt' or not 3 <= args.seconds <= 14400):
        parser.error('Windows, 3–14400 s')
    folder = args.output.resolve() / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    rows, marks = [], []
    if args.demo:
        ms = [16 if 3000 <= i < 4200 else 6 + (i % 5) for i in range(7200)]
        from itertools import accumulate
        frames = ([x / 1000 for x in accumulate(ms)], ms)
        marks = [(24, 'd'), (43.2, 'r')]
    elif args.csv:
        frames = read_frames(args.csv, args.pid)
    else:
        frames, rows, marks = capture(folder, args)
    summary = stats(frames[1]) if frames else []
    report = folder / 'report.html'
    with report.open('x', encoding='utf-8') as stream:
        stream.write(render(args.lang, args.demo, frames, summary, rows, marks))
    print(report, summary)
    return report


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, csv.Error) as error:
        raise SystemExit(str(error))
