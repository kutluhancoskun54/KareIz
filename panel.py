"""Kareİz desktop panel."""
import os
import sys
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk
from pathlib import Path

from live import HOME, Run, games, folder, read_frames, save

BG, BOX, INK, DIM, EDGE = '#0b1019', '#141d2b', '#f1f6ff', '#99abc4', '#283548'
MINT, BLUE, LILAC, GOLD = '#53ebbf', '#75b6ff', '#b198ff', '#ffbe77'
COLORS = [MINT, BLUE, LILAC, GOLD]


class Panel:
    def __init__(self, root):
        self.root = root
        root.title('Kareİz   /   0.2.0 preview')
        root.configure(bg=BG)
        root.geometry('960x640')
        root.minsize(850, 600)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.lang = 'tr'
        self.bus = queue.Queue()
        self.run = self.report = None
        self.busy = self.closing = False
        self.history, self.marks, self.targets = [], [], {}
        self.note = ''
        self.error = False
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda e: self.draw())
        self.controls = {}
        for name, fn in [('lang', self.language), ('csv', self.load), ('refresh', self.refresh),
                         ('record', self.toggle), ('drop', lambda: self.mark('d')),
                         ('back', lambda: self.mark('r')), ('report', self.open_report)]:
            self.controls[name] = tk.Button(root, command=fn, font=('Segoe UI', -13, 'bold'),
                                            relief='flat', bd=0, cursor='hand2', disabledforeground='#657895',
                                            activebackground=BLUE, activeforeground=BG)
        self.target = ttk.Combobox(root, font=('Segoe UI', -14), state='normal')
        self.target.set('Sistem')
        self.refresh()
        self.draw()
        self.poll()

    def tr(self, a, b):
        return a if self.lang == 'tr' else b

    def language(self):
        self.lang = 'en' if self.lang == 'tr' else 'tr'
        self.note = ''
        self.draw()

    def refresh(self):
        def scan():
            try:
                self.bus.put(('games', games()))
            except Exception as exc:
                self.bus.put(('scan', str(exc)))
        threading.Thread(target=scan, daemon=True).start()

    def mark(self, key):
        if self.run and not self.run.stop.is_set():
            self.run.events.put((time.perf_counter(), key))
            self.marks.append((len(self.history), key))
            self.note = self.tr('İşaret eklendi', 'Marker saved') + '  ·  ' + key.upper()
            self.draw()

    def work(self, fn):
        self.busy = True
        self.report = None
        self.error = False
        self.note = ''
        self.draw()

        def job():
            try:
                self.bus.put(('done', *fn()))
            except Exception as exc:
                self.bus.put(('error', str(exc)))
        threading.Thread(target=job, daemon=True).start()

    def toggle(self):
        if self.run:
            self.run.stop.set()
            self.note = self.tr('Rapor hazırlanıyor…', 'Preparing report…')
            self.draw()
            return
        value = self.target.get().strip()
        pid = self.targets.get(value)
        if value not in ('Sistem', 'System') and not pid:
            if not value.isascii() or not value.isdigit() or not 0 < int(value) < 2**32:
                self.note = self.tr('Listeden seçim yap veya geçerli PID gir.', 'Choose a target or enter a valid PID.')
                self.draw()
                return
            pid = int(value)
        self.history.clear()
        self.marks.clear()
        self.run = Run(pid, self.lang, self.bus)
        self.work(self.run.collect)

    def load(self):
        path = filedialog.askopenfilename(filetypes=[('PresentMon', '*.csv')])
        if path:
            self.history.clear()
            self.marks.clear()
            self.work(lambda: save(folder(), read_frames(Path(path)), [], [], self.lang))

    def open_report(self):
        if self.report:
            os.startfile(str(self.report))

    def close(self):
        if self.busy:
            self.closing = True
            if self.run:
                self.toggle()
        else:
            self.root.destroy()

    def poll(self):
        while not self.bus.empty():
            kind, *data = self.bus.get()
            if kind == 'games' and not self.busy:
                self.targets = data[0]
                self.target['values'] = ['Sistem', *self.targets]
                self.target.set(next(iter(self.targets), 'Sistem'))
            elif kind == 'scan':
                self.note = self.tr('PID elle girilebilir.', 'Enter PID manually.')
            elif kind == 'tick':
                row, fps = data
                self.history.append([fps, row.get('cpu_pct'), row.get('gpu_pct'), row.get('ram_pct')])
            elif kind == 'pm_error':
                self.error = True
                self.note = self.tr('FPS alınamadı. Oyun PID ve ETW iznini kontrol et.',
                                    'No FPS. Check the game PID and ETW access.') + f'  ({data[0]})'
            elif kind in ('done', 'error'):
                self.busy = False
                self.run = None
                if kind == 'error':
                    self.error = True
                    self.note = data[0][:95]
                else:
                    self.report, scores = data
                    if not self.error:
                        self.note = self.tr('Rapor hazır', 'Report ready') if self.report else self.tr('Örnek yok', 'No samples')
                        if scores:
                            self.note += f'   ·   {scores[0]:.1f} FPS'
                            if scores[1]:
                                self.note += f'   ·   1% low   {scores[1]:.1f}'
                if self.closing:
                    self.root.destroy()
                    return
            self.draw()
        self.root.after(160, self.poll)

    def draw(self):
        c = self.canvas
        c.delete('all')
        w, h = max(c.winfo_width(), 850), max(c.winfo_height(), 600)
        tr = self.tr
        def txt(x, y, value, size=14, color=INK, bold=False, anchor='w'):
            c.create_text(x, y, text=value, anchor=anchor, fill=color,
                          font=('Segoe UI', -size, 'bold' if bold else 'normal'))
        def box(x, y, right, bottom, fill=BOX):
            c.create_rectangle(x+6, y+6, right-6, bottom-6, fill=fill, outline=fill, width=11)
        def button(name, text, x, y, width, enabled=True, fill=EDGE, color=INK):
            b = self.controls[name]
            b.config(text=text, state='normal' if enabled else 'disabled', bg=fill, fg=color)
            b.place(x=x, y=y, width=width, height=36)
        c.create_line(30, 45, 39, 45, 46, 24, 55, 54, 62, 36, 73, 36, fill=MINT, width=4)
        txt(87, 38, 'Kareİz', 26, INK, True)
        txt(183, 40, '0.2   /   PREVIEW', 11, DIM, True)
        button('lang', 'EN' if self.lang == 'tr' else 'TR', w-81, 21, 51, not self.busy)
        button('csv', tr('CSV aç', 'Open CSV'), w-195, 21, 104, not self.busy)
        txt(30, 90, tr('Oyun veya PID', 'Game or PID'), 13, DIM, True)
        self.target.place(x=155, y=73, width=w-490, height=35)
        self.target.config(state='disabled' if self.busy else 'normal')
        if self.target.get() in ('Sistem', 'System'):
            self.target.set(tr('Sistem', 'System'))
            self.target['values'] = [tr('Sistem', 'System'), *self.targets]
        button('refresh', tr('Yenile', 'Refresh'), w-325, 73, 94, not self.busy)
        button('record', tr('Kaydı bitir', 'Stop recording') if self.run else tr('Kaydı başlat', 'Start recording'),
               w-220, 73, 190, not self.busy or bool(self.run and not self.run.stop.is_set()),
               GOLD if self.run else MINT, BG)
        span = (w-48)/4
        sample = self.history[-1] if self.history else [None]*4
        for i, label in enumerate(['FPS', 'CPU', 'GPU', 'RAM']):
            x = 30+i*span
            box(x, 133, x+span-12, 231)
            txt(x+17, 157, label, 13, COLORS[i], True)
            value = sample[i]
            txt(x+16, 199, '—' if value is None else f'{value:.0f}' + ('%' if i else ''), 32, INK, True)
        box(30, 248, w-30, h-116)
        txt(50, 275, tr('Son 60 örnek', 'Last 60 samples'), 16, INK, True)
        txt(w-50, 275, tr('KAYITTA', 'RECORDING') if self.run else tr('BEKLEMEDE', 'IDLE'),
            12, MINT if self.run else DIM, True, 'e')
        top, bottom = 312, h-148
        visible = self.history[-60:]
        peak = max([120] + [int(v[0] / 30 + 1)*30 for v in visible if v[0]])
        for j in range(5):
            y = top+(bottom-top)*j/4
            txt(50, y, f'{100-j*25}%', 11, DIM)
            txt(w-50, y, f'{peak*(4-j)/4:.0f}', 11, MINT, False, 'e')
            c.create_line(95, y, w-95, y, fill=EDGE)
        dx = (w-190)/59
        for i, color in enumerate(COLORS):
            last = None
            for j, obs in enumerate(visible):
                v = obs[i]
                if v is None:
                    last = None
                    continue
                xy = (95+j*dx, bottom-(bottom-top)*min(1, v/(100 if i else peak)))
                if last:
                    c.create_line(*last, *xy, fill=color, width=2)
                last = xy
        for index, key in self.marks:
            x = 95+dx*(index-max(0,len(self.history)-60))
            if 95 <= x <= w-95:
                c.create_line(x, top, x, bottom, fill=GOLD, dash=(3, 4))
                txt(x, top-10, key.upper(), 11, GOLD, True)
        if not visible:
            txt(w/2, (top+bottom)/2, tr('Canlı grafik için kaydı başlat', 'Start a session to see live data'),
                16, DIM, False, 'center')
        button('drop', tr('D  ·  FPS düştü', 'D  ·  FPS drop'), 30, h-97, 156, bool(self.run))
        button('back', tr('R  ·  Yeniden bağlandım', 'R  ·  Reconnected'), 196, h-97, 195, bool(self.run))
        button('report', tr('Raporu aç', 'Open report'), w-220, h-97, 190, bool(self.report), BLUE, BG)
        txt(30, h-30, self.note or tr('FPS için bir oyun seç. Sistem modu yalnızca donanım sayaçlarını kaydeder.',
                                     'Choose a game for FPS. System mode records system metrics only.'),
            13, GOLD if self.error else DIM)


if __name__ == '__main__':
    root = tk.Tk()
    if '--self-test' in sys.argv:
        root.withdraw()
    panel = Panel(root)
    if '--self-test' in sys.argv:
        panel.target.set('Sistem')
        panel.toggle()
        root.after(4200, panel.close)
    for key in ('d', 'r'):
        root.bind(key, lambda event: panel.mark(event.char) if panel.run else None)
    root.mainloop()
