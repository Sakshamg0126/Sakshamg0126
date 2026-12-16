#!/usr/bin/env python3
"""Builds assets/contributions.svg from your public GitHub contribution calendar.

Standard library only. Run from anywhere:  python scripts/build_contrib.py
The GitHub Action in .github/workflows/ runs this on a schedule.
"""
import datetime
import html
import os
import re
import sys
import urllib.request

USER = "sakshamg0126"

BG = "#0a1628"
PANEL = "#0d2040"
GRID = "#12305a"
LINE = "#3b8fe0"
ACCENT = "#38bdf8"
TEAL = "#2dd4bf"
TEXT = "#e6f1ff"
MUTED = "#7ea6d6"
MONO = "'Courier New', Consolas, monospace"
LEVELS = ["#0f2447", "#164e7a", "#1f7bb0", "#2ea4dd", "#8fe3ff"]

e = html.escape


def fetch():
    url = f"https://github.com/users/{USER}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile-readme)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(page):
    cells = re.findall(
        r'<td[^>]*?data-date="(\d{4}-\d{2}-\d{2})"[^>]*?id="([^"]+)"[^>]*?data-level="(\d)"', page
    )
    tips = dict(re.findall(r'<tool-tip[^>]*?for="([^"]+)"[^>]*>\s*([^<]*)', page))
    days = {}
    for date, cid, level in cells:
        m = re.match(r"(\d+)\s+contribution", tips.get(cid, "").strip())
        days[datetime.date.fromisoformat(date)] = (int(m.group(1)) if m else 0, int(level))
    if not days:
        sys.exit("Could not parse the contribution calendar; leaving the old SVG untouched.")
    return days


def stats(days):
    dates = sorted(days)
    total = sum(c for c, _ in days.values())
    longest = run = 0
    for d in dates:
        run = run + 1 if days[d][0] > 0 else 0
        longest = max(longest, run)
    current = 0
    i = len(dates) - 1
    if days[dates[i]][0] == 0:  # today may not have activity yet
        i -= 1
    while i >= 0 and days[dates[i]][0] > 0:
        current += 1
        i -= 1
    best_d = max(dates, key=lambda d: days[d][0])
    return total, current, longest, days[best_d][0], best_d


def text(x, y, s, size=12, fill=TEXT, weight="normal", anchor="start", spacing="1"):
    return (
        f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}">{e(str(s))}</text>'
    )


def render(days):
    W = 1200
    pitch, cell = 20, 16
    dates = sorted(days)
    first = dates[0] - datetime.timedelta(days=(dates[0].weekday() + 1) % 7)  # Sunday on/before
    weeks = (dates[-1] - first).days // 7 + 1
    x0 = (W - weeks * pitch) // 2 + 14
    gy = 142
    H = 336
    total, current, longest, best, best_d = stats(days)

    b = [
        f'<rect x="2" y="2" width="{W-4}" height="{H-4}" fill="{PANEL}" stroke="{LINE}" stroke-width="1.5"/>',
    ]
    # stat strip
    items = [
        ("CONTRIBUTIONS · LAST 12 MONTHS", total),
        ("CURRENT STREAK", f"{current} {'DAY' if current == 1 else 'DAYS'}"),
        ("LONGEST STREAK", f"{longest} {'DAY' if longest == 1 else 'DAYS'}"),
        ("BEST DAY", f"{best} · {best_d.strftime('%b %d').upper()}"),
    ]
    cw = (W - 4) / 4
    for i, (label, value) in enumerate(items):
        x = 2 + i * cw
        if i:
            b.append(f'<path d="M{x} 2V86" stroke="{LINE}" stroke-width="1"/>')
        b.append(text(x + 24, 34, label, 10.5, MUTED, spacing="1.5"))
        b.append(text(x + 24, 68, value, 24, TEXT, "bold", spacing="0.5"))
    b.append(f'<path d="M2 86H{W-2}" stroke="{LINE}" stroke-width="1.5"/>')

    # month labels
    last_w, last_m = -9, None
    for w in range(weeks):
        d0 = first + datetime.timedelta(days=7 * w)
        if d0.month != last_m and w - last_w >= 3:
            b.append(text(x0 + w * pitch, gy - 12, d0.strftime("%b").upper(), 10.5, MUTED, spacing="1.5"))
            last_w = w
        last_m = d0.month
    # weekday labels
    for row, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        b.append(text(x0 - 12, gy + row * pitch + 12, name, 9.5, MUTED, anchor="end", spacing="1"))

    # cells
    b.append('<defs><clipPath id="gc"><rect x="%d" y="%d" width="%d" height="%d"/></clipPath>'
             '<linearGradient id="scan" x1="0" x2="1" y1="0" y2="0">'
             f'<stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="{ACCENT}" stop-opacity="0.28"/></linearGradient></defs>'
             % (x0 - 4, gy - 4, weeks * pitch + 4, 7 * pitch + 4))
    for d, (count, level) in days.items():
        w = (d - first).days // 7
        r = (d.weekday() + 1) % 7
        b.append(
            f'<rect x="{x0 + w*pitch}" y="{gy + r*pitch}" width="{cell}" height="{cell}" rx="2" '
            f'fill="{LEVELS[level]}"{" stroke=" + chr(34) + GRID + chr(34) if level == 0 else ""}/>'
        )
    # scan line
    b.append(
        '<g clip-path="url(#gc)">'
        f'<rect x="{x0 - 120}" y="{gy - 4}" width="120" height="{7*pitch+4}" fill="url(#scan)">'
        f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{weeks*pitch+140} 0" '
        'dur="9s" repeatCount="indefinite"/></rect></g>'
    )

    # footer row
    b.append(f'<path d="M2 {H-46}H{W-2}" stroke="{GRID}" stroke-width="1"/>')
    b.append(text(24, H - 18, f"SOURCE: GITHUB PUBLIC CALENDAR · UPDATED {datetime.date.today().isoformat()}", 10.5, MUTED, spacing="1.5"))
    lx = W - 24 - 5 * 20 - 90
    b.append(text(lx, H - 18, "LESS", 10.5, MUTED, anchor="end", spacing="1.5"))
    for i, col in enumerate(LEVELS):
        b.append(f'<rect x="{lx + 12 + i*20}" y="{H-30}" width="14" height="14" rx="2" fill="{col}"'
                 f'{" stroke=" + chr(34) + GRID + chr(34) if i == 0 else ""}/>')
    b.append(text(lx + 12 + 5 * 20 + 4, H - 18, "MORE", 10.5, MUTED, spacing="1.5"))

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{e(USER)} contribution activity, {total} contributions in the last year">\n'
        f'<title>Contribution activity</title>\n'
        f'<rect width="{W}" height="{H}" fill="{BG}"/>\n' + "\n".join(b) + "\n</svg>\n"
    )
    return svg


def main():
    days = parse(fetch())
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "contributions.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(days))
    print("wrote", os.path.normpath(path))


if __name__ == "__main__":
    main()
