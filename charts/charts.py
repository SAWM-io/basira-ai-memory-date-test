#!/usr/bin/env python3
"""Charts for the AI Memory Date Test results (same visual style as the basira-locomo chart).
Usage: python3 charts.py   -> writes date-test-leaderboard.png and date-test-by-type.png in ../assets
Figures for other systems are copied from the test's own README (terracore-kr/ai-memory-date-test); each is a
self-run result with its own setup and answer model, so the chart is not a ranking."""
import shutil, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# name, subtitle, overall, date said, corrected facts, days between, counting, ours?
SYS = [
    ("SAWM & Basira Liquid Memory", "Basira API, adaptive recall · gpt-4.1-mini", 339, 30, 60, 24, 30, True),
    ("Date-preserving experimental store", "withheld by its authors", 329, 30, 60, 15, 32, False),
    ("Belcore API", "best of four runs (ts2)", 312, 30, 60, 16, 15, False),
    ("Mem0 OSS", "2.2.1", 292, 9, 57, 2, 34, False),
    ("LangMem", "0.0.30", 290, 24, 45, 6, 34, False),
]
CSS = """<style>
.marque{font-family:"Archivo",sans-serif;font-size:30px;letter-spacing:.42em;fill:#FFF}
.titre{font-family:"Archivo",sans-serif;font-size:40px;font-weight:500;fill:#FFF}
.axe{font-family:"JetBrains Mono",monospace;font-size:17px;fill:#8A8A8A}
.nom{font-family:"Archivo",sans-serif;font-size:24px;font-weight:500;fill:#E6E6E6}
.nom.moi{font-weight:700;fill:#FFF;font-size:25px}
.sous{font-family:"Archivo",sans-serif;font-size:15px;fill:#8A8A8A;font-weight:400}
.val{font-family:"JetBrains Mono",monospace;font-size:21px;fill:#FFF}
.val.moi{fill:#000;font-weight:500}
.pan{font-family:"Archivo",sans-serif;font-size:24px;font-weight:600;fill:#FFF}
.pnom{font-family:"Archivo",sans-serif;font-size:17px;fill:#CFCFCF}
.pnom.moi{fill:#FFF;font-weight:700}
.pval{font-family:"JetBrains Mono",monospace;font-size:16px;fill:#FFF}
.pval.moi{fill:#000;font-weight:500}
.note{font-family:"JetBrains Mono",monospace;font-size:13.5px;fill:#8A8A8A}
</style>"""
W, H = 1600, 900
DEFS = ('<defs><linearGradient id="fond" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A0A0A"/><stop offset="1" stop-color="#000"/></linearGradient>'
        '<linearGradient id="moi" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9A9A9A"/><stop offset="1" stop-color="#FFFFFF"/></linearGradient>'
        '<linearGradient id="eux" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3A3A3A"/><stop offset="1" stop-color="#6A6A6A"/></linearGradient></defs>')

def head(title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
            f'<rect width="{W}" height="{H}" rx="28" fill="url(#fond)"/>',
            '<image href="sawm-flower.svg" x="1330" y="-70" width="330" height="330" opacity=".10"/>',
            '<image href="sawm-flower.svg" x="-90" y="680" width="300" height="300" opacity=".08"/>',
            '<text x="70" y="96" class="marque">SAWM &amp; BASIRA</text>',
            '<line x1="70" y1="114" x2="384" y2="114" stroke="#FFF" stroke-width="2"/>',
            f'<text x="70" y="182" class="titre">{title}</text>']

def page(parts):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..125,300..800&family=JetBrains+Mono:wght@400;500&display=block" rel="stylesheet">'
            + CSS + '<style>html,body{margin:0;background:#fff}</style></head><body>' + "\n".join(parts) + "</svg></body></html>")

def leaderboard():
    L0, L1, V0, V1, PB, BH, Y0 = 640.0, 1360.0, 70.0, 100.0, 66, 38, 250
    lx = lambda v: L0 + (v - V0) / (V1 - V0) * (L1 - L0)
    o = head("AI Memory Date Test: 360 questions, majority of 3 answers")
    ylast = Y0 + (len(SYS) - 1) * PB; gt, gb = Y0 - 18, ylast + BH + 4; ay = gb + 28
    for v in range(70, 101, 5):
        x = lx(v)
        o.append(f'<line x1="{x:.1f}" y1="{gt}" x2="{x:.1f}" y2="{gb}" stroke="rgba(255,255,255,.10)" stroke-dasharray="3 5"/>')
        o.append(f'<text x="{x:.1f}" y="{ay}" class="axe" text-anchor="middle">{v}%</text>')
    for i, (n, sub, ov, *_r, ours) in enumerate(SYS):
        yb = Y0 + i * PB; pct = ov / 360 * 100; xe = lx(pct); lab = f"{ov}/360"
        if ours:
            o += [f'<rect x="66" y="{yb-4}" width="4" height="{BH+8}" fill="#FFF"/>',
                  f'<text x="86" y="{yb+17}" class="nom moi">{n.replace("&","&amp;")}</text>',
                  f'<text x="86" y="{yb+39}" class="sous">{sub}</text>',
                  f'<rect x="{L0:.0f}" y="{yb}" width="{xe-L0:.1f}" height="{BH}" rx="7" fill="url(#moi)"/>',
                  f'<text x="{xe-14:.1f}" y="{yb+26}" class="val moi" text-anchor="end">{lab}</text>']
        else:
            o += [f'<text x="70" y="{yb+17}" class="nom">{n}</text>', f'<text x="70" y="{yb+39}" class="sous">{sub}</text>',
                  f'<rect x="{L0:.0f}" y="{yb}" width="{xe-L0:.1f}" height="{BH}" rx="7" fill="url(#eux)"/>',
                  f'<text x="{xe-14:.1f}" y="{yb+26}" class="val" text-anchor="end">{lab}</text>']
    ny = ay + 44
    for k, t in enumerate([
        "SAWM &amp; Basira: one run on the production Basira API, dated messages, adaptive recall; answer model gpt-4.1-mini, temperature 0; scored with the test's own scorer.",
        "Other systems: figures from the test's README, each self-run on its own setup. This is not a ranking; the test says so itself.",
        "Raw answers and charts: github.com/SAWM-io/basira-ai-memory-date-test"]):
        o.append(f'<text x="70" y="{ny+24*k}" class="note">{t}</text>')
    return page(o)

def by_type():
    o = head("Score by question type")
    panels = [("Date said", 3, 30), ("Corrected facts", 4, 60), ("Days between", 5, 30), ("Counting", 6, 45)]
    px, py, pw, ph = [70, 830], [230, 530], 700, 270
    for k, (title, idx, tot) in enumerate(panels):
        x0, y0 = px[k % 2], py[k // 2]
        o.append(f'<text x="{x0}" y="{y0}" class="pan">{title}</text>')
        bx, bw = x0 + 250, pw - 250 - 110
        o.append(f'<line x1="{bx}" y1="{y0+14}" x2="{bx}" y2="{y0+14+5*40}" stroke="rgba(255,255,255,.25)"/>')
        for i, s in enumerate(SYS):
            v = s[idx]; yb = y0 + 22 + i * 40; w = max(2, bw * v / tot); ours = s[-1]
            nm = s[0].replace("&", "&amp;").replace("Date-preserving experimental store", "Date-preserving store").replace("SAWM &amp; Basira Liquid Memory", "SAWM &amp; Basira")
            o.append(f'<text x="{x0}" y="{yb+19}" class="pnom{" moi" if ours else ""}">{nm}</text>')
            o.append(f'<rect x="{bx}" y="{yb}" width="{w:.1f}" height="26" rx="5" fill="url(#{"moi" if ours else "eux"})"/>')
            if w > 90 and ours: o.append(f'<text x="{bx+w-10:.1f}" y="{yb+19}" class="pval moi" text-anchor="end">{v}/{tot}</text>')
            else: o.append(f'<text x="{bx+w+10:.1f}" y="{yb+19}" class="pval">{v}/{tot}</text>')
    o.append('<text x="70" y="845" class="note">Counting: the question about clubs, courses, trips and groups is ambiguous (the test says so); SAWM &amp; Basira scores 0/15 on it and 30/30 on the other two.</text>')
    o.append('<text x="70" y="870" class="note">Self-run figures from the test README for the other systems; not a ranking. Details: github.com/SAWM-io/basira-ai-memory-date-test</text>')
    return page(o)

def render(html_text, name):
    html = HERE / f"{name}.html"; html.write_text(html_text, encoding="utf-8")
    profile = Path(tempfile.mkdtemp(prefix=".chrome-profile-", dir=HERE))
    try:
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={profile}", "--hide-scrollbars", "--window-size=1600,900",
                        "--force-device-scale-factor=2", "--virtual-time-budget=15000", f"--screenshot={ASSETS / (name + '.png')}", html.as_uri()], check=True)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    html.unlink()
    # keep the HTML out of the repo; the PNG is the deliverable

if __name__ == "__main__":
    shutil.copy(HERE / "sawm-flower.svg", HERE / "sawm-flower.svg") if False else None
    for name, fn in (("date-test-leaderboard", leaderboard), ("date-test-by-type", by_type)):
        render(fn(), name)
