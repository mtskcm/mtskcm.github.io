"""Krátky report z panelu (panel/index.html) – pre naplánované úlohy.
  python3 panel_report.py index.html weekly   → týždenné zhrnutie (pondelok)
  python3 panel_report.py index.html alerts   → videá nad 10 000 zhliadnutí zverejnené za posledné 3 dni (prázdny výstup = nič)"""
import datetime as dt, json, re, statistics as S, sys

src = open(sys.argv[1], encoding='utf-8').read()
i = src.index('const D = ') + len('const D = ')
D, _ = json.JSONDecoder().raw_decode(src[i:])
mode = sys.argv[2] if len(sys.argv) > 2 else 'weekly'
B = [c for c in D['clients'] if not c.get('all') and not c.get('demo')]
PL = {'youtube': 'YouTube', 'tiktok': 'TikTok', 'instagram': 'Instagram', 'facebook': 'Facebook'}
num = lambda x: float(x) if isinstance(x, (int, float)) else float(x or 0) if str(x or '').replace('.', '', 1).isdigit() else 0.0
fmt = lambda n: f'{round(n):,}'.replace(',', ' ') if n < 10000 else (f'{n / 1e6:.2f}'.replace('.', ',') + ' mil.' if n >= 1e6 else f'{round(n / 1000)} tis.')
eur = lambda x: f'{x:.2f}'.replace('.', ',') + ' €'
pub = lambda v: dt.date.fromisoformat(v['published'][:10])
last = max(pub(v) for c in B for v in c['videos'] if v.get('published'))

if mode == 'alerts':
    out = []
    for c in B:
        for v in c['videos']:
            if v.get('published') and (last - pub(v)).days <= 3 and num(v.get('views')) >= 10000:
                out.append((num(v['views']), f"{c['name']} · {PL.get(v['platform'], v['platform'])}: „{(v.get('title') or 'video bez názvu')[:70]}“ – {fmt(num(v['views']))} zhl."))
    if out:
        print('🚀 Nad 10 tis. zhliadnutí (videá z posledných 3 dní):')
        for _, t in sorted(out, reverse=True)[:8]:
            print('• ' + t)
    sys.exit(0)

# týždenný report: posledných 7 dní (podľa dňa zverejnenia) vs. 7 dní predtým
w1 = [last - dt.timedelta(days=k) for k in range(7)]
lines = [f"📊 Týždeň {w1[-1].day}. {w1[-1].month}. – {last.day}. {last.month}. {last.year}"]
TE = TP = 0
for c in sorted(B, key=lambda c: -sum(num(v.get('views')) for v in c['videos'] if v.get('published') and (last - pub(v)).days < 7)):
    rate = (c.get('earn_per_100_views') or 0.01) / 100
    cur = [v for v in c['videos'] if v.get('published') and (last - pub(v)).days < 7]
    prev = [v for v in c['videos'] if v.get('published') and 7 <= (last - pub(v)).days < 14]
    vc, vp = sum(num(v.get('views')) for v in cur), sum(num(v.get('views')) for v in prev)
    bon = sum(num(b.get('amount')) for b in c.get('bonuses') or [] if 0 <= (last - dt.date.fromisoformat(b['date'])).days < 7)
    e = vc * rate + bon; TE += e; TP += vp * rate
    ch = f" ({'+' if vc >= vp else '−'}{abs(round((vc / vp - 1) * 100))} %)" if vp else ''
    top = max(cur, key=lambda v: num(v.get('views')), default=None)
    lines.append(f"\n{c['name']}: {eur(e)} · {fmt(vc)} zhl.{ch} · {len(cur)} príspevkov")
    if top:
        lines.append(f"  najlepšie: „{(top.get('title') or 'bez názvu')[:60]}“ ({PL.get(top['platform'])}, {fmt(num(top['views']))})")
    for p in PL:  # trend: videá staré 2–8 dní vs. 9–15 dní (čerstvé videá ešte len rastú)
        age = lambda v: (last - pub(v)).days
        a = [num(v.get('views')) for v in c['videos'] if v.get('published') and v['platform'] == p and 2 <= age(v) <= 8]
        b = [num(v.get('views')) for v in c['videos'] if v.get('published') and v['platform'] == p and 9 <= age(v) <= 15]
        if len(a) >= 3 and len(b) >= 3 and S.median(b) >= 100:
            r = S.median(a) / S.median(b) - 1
            if abs(r) >= 0.4:
                lines.append(f"  {PL[p]} {'rastie' if r > 0 else 'slabne'} (videá staré 2–8 dní): medián {fmt(S.median(a))} vs. {fmt(S.median(b))} ({'+' if r > 0 else '−'}{abs(round(r * 100))} %)")
    cm = c.get('comments') or {}
    if cm.get('total'):
        lines.append(f"  komentáre: {cm.get('week', 0)} za 7 dní (stiahnuté {cm.get('fetched')})")
lines.insert(1, f"Spolu zárobok {eur(TE)} (týždeň predtým {eur(TP)} bez bonusov)")
lines.append('\nPanel: https://mtskcm.github.io/panel/')
print('\n'.join(lines))
