"""Offline HTML. Only numeric observations and fixed labels leave the parser."""
from collections import defaultdict
from statistics import fmean

from sensors import COUNTERS, GPU


def render(lang, demo, frames, summary, rows, marks):
    def tr(a, b):
        return a if lang == 'tr' else b

    title = tr('Oyun performansı', 'Game performance')
    tag = tr('SENTETİK ÖRNEK', 'SYNTHETIC DEMO') if demo else tr('YEREL RAPOR', 'LOCAL REPORT')
    html = f"""<!doctype html><html lang="{lang}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kareİz · {title}</title><style>
body{{background:#0d141b;color:#ebf2f7;font:16px system-ui;margin:5vh auto;max-width:960px;padding:0 5vw}}
header,b{{color:#60e6c6;letter-spacing:2px}}section{{display:flex;flex-wrap:wrap;gap:10px}}
article,svg{{background:#16222f;border-radius:12px}}article{{padding:18px;flex:1;min-width:140px}}
strong{{display:block;font-size:29px;margin-top:6px}}p,small{{color:#acc1d1;line-height:1.6}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:9px 3px;text-align:right;border-bottom:1px solid #293744}}
td:first-child,th:first-child{{text-align:left}}svg{{width:100%}}h2{{margin-top:32px;font-size:19px}}
</style><header>KAREİZ　/　{tag}</header><h1>{title}</h1>"""
    if frames:
        seconds, ms = frames
        labels = ['FPS', tr('%1 düşük', '1% low'), tr('Ortalama ms', 'Mean ms'), 'P99 ms']
        html += '<section>'
        for label, value in zip(labels, summary):
            num = '—' if value is None else f'{value:.2f}'
            html += f'<article>{label}<strong>{num}</strong></article>'
        html += '</section><h2>FPS · ' + tr('zaman (s)', 'time (s)') + '</h2>'
        bins = defaultdict(list)
        width = max(1, int(max(seconds) / 240) + 1)
        for t, v in zip(seconds, ms):
            bins[int(t / width)].append(v)
        data = {k: 1000 / fmean(v) for k, v in bins.items()}
        peak = max(data.values())
        dx = 900 / (max(data) + 1)
        html += '<svg viewBox="0 0 940 225" role="img" aria-label="FPS">'
        for i, fps in data.items():
            h = 174 * fps / peak
            html += f'<rect x="{20+i*dx}" y="{192-h}" width="{dx*.93}" height="{h}" fill="#60e6c6"><title>{i*width}–{(i+1)*width} s · {fps:.1f} FPS</title></rect>'
        for t, key in marks:
            x = 20 + dx * t / width
            if x <= 920:
                html += f'<path d="M{x} 8v184" stroke="#ff997c" stroke-width="2"/>'
        for j in range(5):
            html += f'<text x="{20+j*225}" y="213" text-anchor="middle" fill="#bed0e2" font-size="12">{round(j*(max(data)+1)*width/4)}</text>'
        html += '</svg><p>' + str(len(ms)) + tr(' kare aralığı. Çubukların üzerine gelerek FPS değerini görebilirsin. Menü ve Alt+Tab dahil olabilir.', ' present intervals. Hover over bars for FPS. Menus and focus changes may be included.') + '</p>'
    else:
        html += '<p>' + tr('Kare verisi yok. FPS hesaplanmadı.', 'No frame data. FPS unavailable.') + '</p>'
    if frames:
        slow = sum(v > 1000/60 for v in ms)
        worst = max(range(len(ms)), key=ms.__getitem__)
        html += '<h2>' + tr('Kare analizi', 'Frame analysis') + '</h2>'
        html += '<p>' + tr('16,67 ms üzeri kare aralıkları', 'Intervals above 16.67 ms')
        html += f'　{slow} / {len(ms)} ({100*slow/len(ms):.2f}%)</p>'
        html += '<p>' + tr('En uzun aralık', 'Longest interval') + f'　{ms[worst]:.2f} ms · {seconds[worst]:.2f} s</p>'
    for t, key in marks:
        label = tr('FPS düşüşü', 'FPS drop') if key == 'd' else tr('Yeniden bağlantı', 'Reconnect')
        html += f'<p>{t:.1f} s · {label}'
        if frames:
            for start, end in [(-30, 0), (0, 30)]:
                part = [v for x, v in zip(seconds, ms) if t + start <= x < t + end]
                if part:
                    html += f'　{start:+}…{end:+} s　{1000/fmean(part):.1f} FPS'
        html += '</p>'
    if rows:
        html += '<h2>' + tr('Sistem ölçümleri', 'System samples') + '</h2><table><tr><th>' + tr('Sayaç', 'Counter') + '</th><th>n</th><th>Min</th><th>' + tr('Ort.', 'Avg') + '</th><th>Max</th></tr>'
        for k in [*COUNTERS, *GPU, 'ram_pct']:
            a = [r[k] for r in rows if k in r]
            if a:
                html += f'<tr><td>{k}</td><td>{len(a)}</td><td>{min(a):.2f}</td><td>{fmean(a):.2f}</td><td>{max(a):.2f}</td></tr>'
        html += '</table>'
    return html + '<p>Kareİz · 0.2.0 preview</p></html>'
