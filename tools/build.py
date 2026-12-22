"""Build a bilingual LinkedIn image (1080x1350, rendered at 2x) from a JSON spec.

Usage:  python3 build.py post.json out.png

Setup (once per session, in the folder holding this script):
  npm i @fontsource/baloo-bhaijaan-2 lucide-static
  curl -o headshot.jpg https://raw.githubusercontent.com/arghamdi9-dev/linkedin-posts/main/assets/headshot.jpg
  Needs python playwright and Chrome at /usr/bin/google-chrome.

Six layouts (set "layout"); each has a default colour theme, override with "theme":
  cards    (olive)       4 numbered cards in a 2x2 grid            -- the original series design
  steps    (terracotta)  vertical numbered process / 5 Whys chain
  compare  (night)       two columns side by side (A vs B), 3-4 rows
  kpi      (teal)        indicator: gauge + formula + 3 tips        -- uses an illustrative example value
  chart    (slate)       indicator: stacked bar chart + 3 insights  -- illustrative data only
  occasion (olive/green) national days, Eid/Ramadan, awareness days, events
Themes: olive, green, teal, terracotta, night, slate.
Rotate layouts so consecutive image posts never share a design (see content/cadence.md).

Common fields (all layouts except occasion):
  "kicker_ar", "kicker_en", "title_ar", "title_ar_em", "title_en",
  "sub_ar_bold", "sub_ar", "sub_en"            (sub line optional in steps/compare/kpi/chart)
  "banner_ar", "banner_ar_em", "banner_en"     (optional)

cards:   "cards": [ {"icon", "ar", "en", "ar_detail", "en_detail"} x4 ]
steps:   "steps": [ {"ar", "en", "tag_ar"?, "icon"?} x4-6 ]   icon -> circle shows icon instead of a number
compare: "cols": [ {"ar", "en", "icon"}, {"ar", "en", "icon"} ]   first = right column, second = left (highlighted)
         "rows": [ {"label_ar", "label_en", "a_ar", "a_en", "b_ar", "b_en"} x3-4 ]
kpi:     "gauge": {"value": 75, "text": "75%", "sub_ar": "9 من 12", "sub_en": "9 of 12",
                   "caption_ar": "مثال توضيحي", "caption_en": "Illustrative example"}
         "formula": {"title_ar", "top_ar", "bottom_ar", "times": "× 100", "en"}
         "tips": [ {"icon", "ar", "en"} x3 ]
chart:   "chart": {"categories": [...], "unit": "%", "max": 100,
                   "series": [ {"ar", "en", "values": [...]} x1-2 ],   stacked bottom-up
                   "caption_ar": "بيانات توضيحية", "caption_en": "Illustrative data"}
         "insights": [ {"icon", "ar", "en"} x3 ]
occasion: "accent": "green" | "olive", "date_ar", "date_en", "hero_icon",
          "message_ar", "message_en", "pillars": [ {"icon", "ar", "en"} x0 or x3 ]

Indicator layouts (kpi, chart) must never show real-looking statistics: numbers are worked
examples or illustrative data, and the caption chip always says so.
Never draw the Saudi flag, official event logos or emblems; use icons and colour only.
The title shrinks automatically if the layout would overflow; OVERFLOW means shorten the text.
"""
import json, pathlib, re, sys, html as h
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent
FONTS = ROOT / "node_modules/@fontsource/baloo-bhaijaan-2/files"
ICONS = ROOT / "node_modules/lucide-static/icons"
HEADSHOT = ROOT / "headshot.jpg"
e = h.escape

THEMES = {
    "olive":      dict(bg="#F6F1E6", card="#FFFCF5", line="#E5DCC8", accent="#6E7A4C", accent2="#C08552",
                       soft="#E9EBDC", ink="#3E4C63", muted="#6B7280", band="#3E4C63", band_ink="#FFFCF5",
                       band_em="#C9D3A6", badge_ink="#FFFCF5"),
    "green":      dict(bg="#F6F1E6", card="#FFFCF5", line="#E5DCC8", accent="#1E6B47", accent2="#C08552",
                       soft="#DDEBE2", ink="#3E4C63", muted="#6B7280", band="#3E4C63", band_ink="#FFFCF5",
                       band_em="#BFE0CB", badge_ink="#FFFCF5"),
    "teal":       dict(bg="#EDF4F3", card="#FFFFFF", line="#D2E3E1", accent="#1F6F78", accent2="#E0A23B",
                       soft="#D5EAE8", ink="#1E3340", muted="#5B6F77", band="#1E3340", band_ink="#FFFFFF",
                       band_em="#9FD6D2", badge_ink="#FFFFFF"),
    "terracotta": dict(bg="#FAF3EC", card="#FFFDFA", line="#EBDACB", accent="#B0583B", accent2="#4F6B5A",
                       soft="#F4E0D5", ink="#3A2E29", muted="#7A6960", band="#3A2E29", band_ink="#FFFDFA",
                       band_em="#F2B9A2", badge_ink="#FFFDFA"),
    "night":      dict(bg="#1E2838", card="#273347", line="#3A4861", accent="#E2B45F", accent2="#7FB3A6",
                       soft="#33415A", ink="#F3EFE6", muted="#A8B2C2", band="#E2B45F", band_ink="#1E2838",
                       band_em="#7A4A0C", badge_ink="#1E2838"),
    "slate":      dict(bg="#F0F2F7", card="#FFFFFF", line="#DAE0EA", accent="#35598C", accent2="#D8834F",
                       soft="#DEE6F2", ink="#23304A", muted="#636E86", band="#23304A", band_ink="#FFFFFF",
                       band_em="#AFC6EA", badge_ink="#FFFFFF"),
}
DEFAULT_THEME = {"cards": "olive", "occasion": "olive", "steps": "terracotta",
                 "compare": "night", "kpi": "teal", "chart": "slate"}


def icon(name, size=46, color="#3E4C63", stroke=2):
    svg = (ICONS / f"{name}.svg").read_text()
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    svg = re.sub(r'width="\d+"', f'width="{size}"', svg, count=1)
    svg = re.sub(r'height="\d+"', f'height="{size}"', svg, count=1)
    svg = svg.replace('stroke="currentColor"', f'stroke="{color}"')
    svg = re.sub(r'stroke-width="[\d.]+"', f'stroke-width="{stroke}"', svg)
    return svg


def font_face(weight):
    out = []
    for subset in ("arabic", "latin", "latin-ext"):
        f = FONTS / f"baloo-bhaijaan-2-{subset}-{weight}-normal.woff2"
        out.append(f"@font-face{{font-family:'Baloo Bhaijaan 2';font-weight:{weight};"
                   f"src:url('{f.as_uri()}') format('woff2');}}")
    return "\n".join(out)


# ---------- shared pieces ----------
def kicker(s):
    return f'<div class="kicker">{e(s["kicker_ar"])}<span>|</span><bdi>{e(s["kicker_en"])}</bdi></div>'


def title(s):
    return (f'<h1>{e(s["title_ar"])} <em>{e(s.get("title_ar_em", ""))}</em></h1>'
            f'<div class="en-h1" dir="ltr">{e(s["title_en"])}</div>')


def sub(s):
    if not s.get("sub_ar_bold") and not s.get("sub_ar"):
        return ""
    return (f'<div class="sub"><b>{e(s.get("sub_ar_bold", ""))}</b> {e(s.get("sub_ar", ""))}'
            f' &nbsp;·&nbsp; <bdi>{e(s.get("sub_en", ""))}</bdi></div>')


def banner(s):
    if not s.get("banner_ar"):
        return ""
    return (f'<div class="banner"><div class="ar">{e(s["banner_ar"])} <em>{e(s.get("banner_ar_em", ""))}</em></div>'
            f'<div class="en" dir="ltr">{e(s.get("banner_en", ""))}</div></div>')


def header(s):
    return kicker(s) + title(s) + sub(s)


def pillars(items, t, cls="pillars"):
    if not items:
        return ""
    cells = "".join(f'<div class="pillar"><div class="p-icon">{icon(p["icon"], 40, t["accent"])}</div>'
                    f'<div class="p-ar">{e(p["ar"])}</div><div class="p-en" dir="ltr">{e(p["en"])}</div></div>'
                    for p in items)
    return f'<div class="{cls}">{cells}</div>'


# ---------- layouts ----------
def body_cards(s, t):
    cards = ""
    for i, c in enumerate(s.get("cards", []), 1):
        cards += f"""
    <div class="card">
      <div class="card-top"><div class="badge">{i}</div><div class="icon">{icon(c['icon'], 46, t['ink'])}</div></div>
      <div class="ar-title">{e(c['ar'])}</div>
      <div class="en-title" dir="ltr">{e(c['en'])}</div>
      <div class="rule"></div>
      <div class="ar-detail">{e(c['ar_detail'])}</div>
      <div class="en-detail" dir="ltr">{e(c['en_detail'])}</div>
    </div>"""
    return f'{header(s)}<div class="grid">{cards}</div>{banner(s)}'


def body_occasion(s, t):
    return f"""<div class="main occ">
  {kicker(s)}
  <div class="date-chip">{e(s['date_ar'])}<span>·</span><bdi>{e(s['date_en'])}</bdi></div>
  <div class="hero"><div class="ring"><div class="disc">{icon(s['hero_icon'], 96, t['accent'], 1.6)}</div></div></div>
  {title(s)}
  <div class="msg"><div class="ar">{e(s['message_ar'])}</div><div class="en" dir="ltr">{e(s['message_en'])}</div></div>
  {pillars(s.get('pillars', []), t)}
  {banner(s)}
  </div>"""


def body_steps(s, t):
    rows, n = "", 0
    for st in s["steps"]:
        if st.get("icon"):
            badge = f'<div class="num alt">{icon(st["icon"], 32, t["band_ink"], 2.2)}</div>'
        else:
            n += 1
            badge = f'<div class="num">{n}</div>'
        tag = f'<div class="tag">{e(st["tag_ar"])}</div>' if st.get("tag_ar") else ""
        rows += f"""<div class="step">{badge}<div class="sbody">{tag}<div class="stext">
      <div class="ar">{e(st['ar'])}</div><div class="en" dir="ltr">{e(st['en'])}</div></div></div></div>"""
    return f'<div class="main">{header(s)}<div class="steps">{rows}</div>{banner(s)}</div>'


def body_compare(s, t):
    a, b = s["cols"]
    head = (f'<div></div>'
            f'<div class="chead"><div class="ci">{icon(a["icon"], 34, t["ink"])}</div>'
            f'<div><div class="ar">{e(a["ar"])}</div><div class="en" dir="ltr">{e(a["en"])}</div></div></div>'
            f'<div class="chead hi"><div class="ci">{icon(b["icon"], 34, t["badge_ink"])}</div>'
            f'<div><div class="ar">{e(b["ar"])}</div><div class="en" dir="ltr">{e(b["en"])}</div></div></div>')
    rows = ""
    for r in s["rows"]:
        rows += (f'<div class="clabel"><div class="ar">{e(r["label_ar"])}</div><div class="en" dir="ltr">{e(r["label_en"])}</div></div>'
                 f'<div class="cell"><div class="ar">{e(r["a_ar"])}</div><div class="en" dir="ltr">{e(r["a_en"])}</div></div>'
                 f'<div class="cell hi"><div class="ar">{e(r["b_ar"])}</div><div class="en" dir="ltr">{e(r["b_en"])}</div></div>')
    return f'<div class="main">{header(s)}<div class="cmp">{head}{rows}</div>{banner(s)}</div>'


def gauge_svg(value, text, t, w=380, r=150, sw=34):
    cx, cy = w / 2, r + sw / 2 + 4
    d = f"M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
    v = max(0, min(100, value))
    return f"""<svg width="{w}" height="{cy + 34}" viewBox="0 0 {w} {cy + 34}">
  <path d="{d}" fill="none" stroke="{t['line']}" stroke-width="{sw}" stroke-linecap="round"/>
  <path d="{d}" fill="none" stroke="{t['accent']}" stroke-width="{sw}" stroke-linecap="round"
        pathLength="100" stroke-dasharray="{v} 100"/>
  <text x="{cx}" y="{cy - 22}" text-anchor="middle" font-family="Baloo Bhaijaan 2" font-weight="800"
        font-size="76" fill="{t['ink']}">{e(text)}</text>
  <text x="{cx - r}" y="{cy + 32}" text-anchor="middle" font-family="Baloo Bhaijaan 2" font-weight="700"
        font-size="20" fill="{t['muted']}">0</text>
  <text x="{cx + r}" y="{cy + 32}" text-anchor="middle" font-family="Baloo Bhaijaan 2" font-weight="700"
        font-size="20" fill="{t['muted']}">100%</text>
</svg>"""


def body_kpi(s, t):
    g, f = s["gauge"], s["formula"]
    gauge = f"""<div class="kcard gauge">
    <div class="chip">{e(g.get('caption_ar', 'مثال توضيحي'))}<span>·</span><bdi>{e(g.get('caption_en', 'Illustrative example'))}</bdi></div>
    {gauge_svg(g['value'], g.get('text', f"{g['value']}%"), t)}
    <div class="gsub">{e(g.get('sub_ar', ''))}<span>·</span><bdi>{e(g.get('sub_en', ''))}</bdi></div></div>"""
    formula = f"""<div class="kcard formula">
    <div class="ftitle">{e(f.get('title_ar', 'طريقة الحساب'))}</div>
    <div class="frac"><div class="fpart">{e(f['top_ar'])}</div><div class="fbar"></div>
      <div class="fpart">{e(f['bottom_ar'])}</div></div>
    <div class="ftimes" dir="ltr">{e(f.get('times', '× 100'))}</div>
    <div class="fen" dir="ltr">{e(f['en'])}</div></div>"""
    return (f'<div class="main">{header(s)}<div class="ktop">{gauge}{formula}</div>'
            f'{pillars(s.get("tips", []), t)}{banner(s)}</div>')


def chart_svg(c, t, w=900, hgt=330):
    cats, series = c["categories"], c["series"]
    unit = c.get("unit", "")
    sums = [sum(sr["values"][i] for sr in series) for i in range(len(cats))]
    vmax = c.get("max") or max(sums)
    L, R, T, B = 64, 8, 12, 46
    pw, ph = w - L - R, hgt - T - B
    colors = [t["accent"], t["accent2"]]
    out = [f'<svg width="{w}" height="{hgt}" viewBox="0 0 {w} {hgt}" font-family="Baloo Bhaijaan 2" font-weight="700">']
    for k in range(5):
        val = vmax * k / 4
        y = T + ph - ph * k / 4
        out.append(f'<line x1="{L}" y1="{y}" x2="{w - R}" y2="{y}" stroke="{t["line"]}" stroke-width="2"/>')
        out.append(f'<text x="{L - 12}" y="{y + 7}" text-anchor="end" font-size="19" fill="{t["muted"]}">{val:g}{e(unit)}</text>')
    n = len(cats)
    slot = pw / n
    bw = min(86, slot * 0.58)
    for i, cat in enumerate(cats):
        x = L + slot * i + (slot - bw) / 2
        base = T + ph
        for j, sr in enumerate(series):
            v = sr["values"][i]
            hh = ph * v / vmax
            y = base - hh
            rx = 8 if j == len(series) - 1 else 0
            out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{hh}" fill="{colors[j % 2]}" rx="{rx}"/>')
            if hh > 34:
                out.append(f'<text x="{x + bw / 2}" y="{y + hh / 2 + 8}" text-anchor="middle" font-size="20" '
                           f'fill="#FFFFFF">{v:g}{e(unit)}</text>')
            base = y
        out.append(f'<text x="{x + bw / 2}" y="{T + ph + 34}" text-anchor="middle" font-size="21" '
                   f'fill="{t["ink"]}" direction="rtl">{e(cat)}</text>')
    out.append("</svg>")
    return "".join(out)


def body_chart(s, t):
    c = s["chart"]
    colors = [t["accent"], t["accent2"]]
    legend = "".join(f'<div class="lg"><i style="background:{colors[j % 2]}"></i>{e(sr["ar"])}'
                     f'<span class="sep">·</span><bdi>{e(sr["en"])}</bdi></div>' for j, sr in enumerate(c["series"]))
    card = f"""<div class="chart-card">
    <div class="chart-head"><div class="legend">{legend}</div>
      <div class="chip">{e(c.get('caption_ar', 'بيانات توضيحية'))}<span>·</span><bdi>{e(c.get('caption_en', 'Illustrative data'))}</bdi></div></div>
    <div class="chart-svg" dir="ltr">{chart_svg(c, t)}</div></div>"""
    return f'<div class="main">{header(s)}{card}{pillars(s.get("insights", []), t)}{banner(s)}</div>'


BODIES = {"cards": body_cards, "occasion": body_occasion, "steps": body_steps,
          "compare": body_compare, "kpi": body_kpi, "chart": body_chart}

CSS = """
* { box-sizing:border-box; margin:0; padding:0; }
body { width:1080px; height:1350px; background:var(--bg); overflow:hidden;
  font-family:'Baloo Bhaijaan 2'; font-weight:700; color:var(--ink);
  padding:56px 60px 44px; display:flex; flex-direction:column; }
.kicker { align-self:center; background:var(--soft); color:var(--accent);
  border-radius:999px; padding:8px 26px 4px; font-size:22px; }
.kicker span { opacity:.55; margin:0 10px; }
h1 { text-align:center; font-weight:800; font-size:70px; line-height:1.15; margin-top:22px; }
h1 em { font-style:normal; color:var(--accent); }
.en-h1 { text-align:center; font-size:36px; color:var(--accent); margin-top:2px; }
.sub { text-align:center; font-size:25px; color:var(--muted); margin-top:12px; }
.sub b { color:var(--ink); }
.main { flex:1; min-height:0; overflow:hidden; display:flex; flex-direction:column; }
.main:not(.occ) { padding-bottom:26px; }
.main > .kicker { align-self:center; }
.banner { margin-top:30px; background:var(--band); border-radius:28px; color:var(--band-ink);
  padding:24px 30px 20px; text-align:center; }
.banner .ar { font-size:40px; font-weight:800; line-height:1.2; }
.banner .ar em { font-style:normal; color:var(--band-em); }
.banner .en { font-size:25px; opacity:.85; margin-top:4px; }
.main:not(.occ) > .banner { margin-top:30px; }
.chip { display:inline-block; font-size:19px; color:var(--accent); background:var(--soft);
  border-radius:999px; padding:5px 16px 1px; white-space:nowrap; }
.chip span { margin:0 8px; opacity:.6; }

/* cards */
.grid { display:grid; grid-template-columns:1fr 1fr; gap:26px; margin-top:36px; }
.card { background:var(--card); border:2px solid var(--line); border-radius:28px; padding:26px 30px 24px; }
.card-top { display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; }
.badge { width:62px; height:62px; border-radius:50%; background:var(--accent); color:var(--badge-ink);
  font-size:34px; font-weight:800; display:flex; align-items:center; justify-content:center; padding-top:6px; }
.icon { width:72px; height:72px; border-radius:20px; background:var(--soft);
  display:flex; align-items:center; justify-content:center; }
.ar-title { font-size:36px; font-weight:800; line-height:1.25; }
.en-title { font-size:25px; color:var(--accent); text-align:right; line-height:1.2; }
.rule { height:2px; background:var(--line); margin:14px 0 12px; }
.ar-detail { font-size:23px; color:var(--ink); opacity:.85; line-height:1.35; }
.en-detail { font-size:20px; color:var(--muted); text-align:right; line-height:1.3; margin-top:2px; }

/* occasion */
.main.occ { align-items:center; justify-content:center; text-align:center; }
.occ .banner { width:100%; margin-top:30px; }
.date-chip { margin-top:14px; color:var(--ink); font-size:24px; border:2px solid var(--line);
  border-radius:999px; padding:6px 24px 2px; background:var(--card); }
.date-chip span { margin:0 10px; color:var(--accent); }
.hero { margin-top:26px; }
.ring { width:212px; height:212px; border-radius:50%; border:3px dashed var(--accent);
  display:flex; align-items:center; justify-content:center; }
.disc { width:178px; height:178px; border-radius:50%; background:var(--soft);
  display:flex; align-items:center; justify-content:center; }
.occ h1 { margin-top:22px; }
.msg { margin-top:22px; max-width:860px; }
.msg .ar { font-size:30px; line-height:1.45; color:var(--ink); }
.msg .en { font-size:23px; line-height:1.35; color:var(--muted); margin-top:8px; }
.pillars { display:grid; grid-template-columns:repeat(3,1fr); gap:20px; margin-top:30px; width:100%; }
.pillar { background:var(--card); border:2px solid var(--line); border-radius:24px; padding:20px 16px 16px; text-align:center; }
.p-icon { width:64px; height:64px; margin:0 auto 10px; border-radius:18px; background:var(--soft);
  display:flex; align-items:center; justify-content:center; }
.p-ar { font-size:26px; font-weight:800; line-height:1.25; }
.p-en { font-size:19px; color:var(--muted); line-height:1.25; margin-top:2px; }

/* steps */
.steps { margin-top:30px; flex:1; display:flex; flex-direction:column; justify-content:space-around; gap:14px; position:relative; }
.steps::before { content:''; position:absolute; right:32px; top:40px; bottom:40px; width:4px;
  background:var(--line); border-radius:2px; }
.step { display:flex; align-items:center; gap:20px; }
.num { flex:none; width:68px; height:68px; border-radius:50%; background:var(--accent); color:var(--badge-ink);
  font-size:34px; font-weight:800; display:flex; align-items:center; justify-content:center; padding-top:5px;
  position:relative; z-index:1; border:5px solid var(--bg); }
.num.alt { background:var(--band); padding-top:0; }
.sbody { flex:1; background:var(--card); border:2px solid var(--line); border-radius:22px;
  padding:12px 24px 10px; display:flex; align-items:center; gap:18px; }
.tag { flex:none; font-size:21px; color:var(--accent); background:var(--soft); border-radius:999px;
  padding:5px 16px 1px; }
.stext .ar { font-size:28px; font-weight:800; line-height:1.3; }
.stext .en { font-size:19px; color:var(--muted); text-align:right; line-height:1.25; }

/* compare */
.cmp { margin-top:30px; flex:1; display:grid; grid-template-columns:190px 1fr 1fr; grid-template-rows:auto;
  grid-auto-rows:1fr; gap:14px 16px; align-items:stretch; }
.chead { display:flex; align-items:center; gap:14px; background:var(--soft); border-radius:22px; padding:14px 20px 10px; }
.chead .ci { width:56px; height:56px; border-radius:16px; background:var(--card); display:flex;
  align-items:center; justify-content:center; flex:none; }
.chead .ar { font-size:28px; font-weight:800; line-height:1.2; }
.chead .en { font-size:19px; color:var(--muted); text-align:right; }
.chead.hi { background:var(--accent); color:var(--badge-ink); }
.chead.hi .ci { background:rgba(0,0,0,.12); }
.chead.hi .en { color:var(--badge-ink); opacity:.8; }
.clabel { display:flex; flex-direction:column; justify-content:center; padding:0 4px; }
.clabel .ar { font-size:24px; font-weight:800; color:var(--accent); line-height:1.25; }
.clabel .en { font-size:17px; color:var(--muted); text-align:right; line-height:1.2; }
.cell { background:var(--card); border:2px solid var(--line); border-radius:20px; padding:14px 20px 10px;
  display:flex; flex-direction:column; justify-content:center; }
.cell.hi { border-color:var(--accent); }
.cell .ar { font-size:27px; line-height:1.3; }
.cell .en { font-size:19px; color:var(--muted); text-align:right; line-height:1.25; margin-top:2px; }

/* kpi */
.ktop { flex:1; display:grid; grid-template-columns:1fr 1fr; gap:22px; margin-top:30px; }
.kcard { background:var(--card); border:2px solid var(--line); border-radius:28px; padding:22px 24px 20px;
  display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }
.gauge svg { margin-top:12px; }
.gsub { font-size:22px; color:var(--muted); margin-top:4px; }
.gsub span { margin:0 8px; }
.ftitle { font-size:22px; color:var(--accent); background:var(--soft); border-radius:999px; padding:5px 18px 1px; }
.frac { margin-top:22px; width:100%; }
.fpart { font-size:27px; font-weight:800; line-height:1.3; }
.fbar { height:4px; background:var(--accent); border-radius:2px; margin:12px 20px; }
.ftimes { font-size:32px; font-weight:800; color:var(--accent); margin-top:12px; }
.fen { font-size:18px; color:var(--muted); line-height:1.3; margin-top:10px; }

/* chart */
.chart-card { margin-top:28px; flex:1; display:flex; flex-direction:column; background:var(--card);
  border:2px solid var(--line); border-radius:28px; padding:20px 22px 8px; }
.chart-svg { flex:1; display:flex; align-items:center; justify-content:center; }
.chart-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }
.legend { display:flex; gap:24px; }
.lg { display:flex; align-items:center; gap:10px; font-size:22px; }
.lg i { width:22px; height:22px; border-radius:6px; display:inline-block; }
.lg bdi { color:var(--muted); font-size:19px; }
.lg .sep { color:var(--muted); margin:0 -2px; }

/* footer */
.footer { margin-top:auto; display:flex; align-items:center; gap:20px;
  border-top:2px solid var(--line); padding-top:24px; }
.avatar { width:86px; height:86px; border-radius:50%; object-fit:cover; border:3px solid var(--accent); }
.avatar.ph { background:var(--accent); display:flex; align-items:center; justify-content:center; }
.who { white-space:nowrap; }
.who .name { font-size:30px; font-weight:800; line-height:1.2; }
.who .en-name { color:var(--muted); font-size:22px; line-height:1.2; text-align:right; }
.who .role { font-size:23px; color:var(--accent); }
.social { margin-right:auto; display:flex; flex-direction:column; gap:10px; direction:ltr; }
.social div { display:flex; align-items:center; gap:10px; font-size:20px; white-space:nowrap; color:var(--ink); line-height:1; }
.social i { font-style:normal; width:34px; height:34px; border-radius:9px; background:var(--ink); color:var(--bg);
  display:flex; align-items:center; justify-content:center; font-size:19px; font-weight:800; padding-top:3px; }
"""


def render(spec, out_png):
    layout = spec.get("layout", "cards")
    theme = spec.get("theme") or (spec.get("accent") if layout == "occasion" else None) or DEFAULT_THEME[layout]
    t = THEMES[theme]
    main = BODIES[layout](spec, t)
    if HEADSHOT.exists():
        avatar = f'<img class="avatar" src="{HEADSHOT.as_uri()}">'
    else:
        avatar = f'<div class="avatar ph">{icon("user-round", 46, t["badge_ink"], 2)}</div>'
    root = ";".join(f"--{k.replace('_', '-')}:{v}" for k, v in t.items())
    doc = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
{font_face(700)}
{font_face(800)}
:root {{ {root} }}
{CSS}
</style></head><body>
  {main}
  <div class="footer" id="footer">
    {avatar}
    <div class="who">
      <div class="name">عبدالرحمن الغامدي</div>
      <div class="en-name" dir="ltr">Abdulrahman ALghamdi</div>
      <div class="role">مدير العمليات &nbsp;|&nbsp; <bdi>Operations Manager</bdi></div>
    </div>
    <div class="social">
      <div><i>in</i>in/abdulrahman-m-alghamdi</div>
      <div><i>X</i>@A_MAlghamdi</div>
    </div>
  </div>
</body></html>"""

    out_html = pathlib.Path(out_png).resolve().with_suffix(".html")
    out_html.write_text(doc, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=2)
        pg.goto(out_html.as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        # Shrink the title until everything fits above the footer (min 46px).
        size = pg.evaluate("""() => {
          const h1 = document.querySelector('h1'), f = document.getElementById('footer');
          let s = 70;
          const fits = () => { const r = f.getBoundingClientRect(), m = f.previousElementSibling;
             const last = m.classList.contains('main') ? m.lastElementChild : m;
             const overflow = [...document.querySelectorAll('.sbody,.cell,.chead,.kcard,.pillar,.card')]
               .some(el => el.scrollWidth > el.clientWidth + 1);
             return r.bottom <= 1350 - 40 && m.scrollHeight <= m.clientHeight + 1 && !overflow &&
                    last.getBoundingClientRect().bottom + 20 <= r.top; };
          while (!fits() && s > 46) { s -= 2; h1.style.fontSize = s + 'px'; }
          return fits() ? s : -s;
        }""")
        pg.screenshot(path=str(out_png), full_page=False)
        b.close()
    if size < 0:
        sys.exit(f"OVERFLOW: content does not fit even at title {-size}px; shorten the text")
    print(f"ok {out_png} layout={layout} theme={theme} title={size}px")


if __name__ == "__main__":
    render(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")), sys.argv[2])
