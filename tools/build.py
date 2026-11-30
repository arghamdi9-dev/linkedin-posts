"""Build a bilingual LinkedIn infographic (1080x1350, rendered at 2x) from a JSON spec.

Usage:  python3 build.py post.json out.png

Setup (once per session, in the folder holding this script):
  npm i @fontsource/baloo-bhaijaan-2 lucide-static
  curl -o headshot.jpg https://raw.githubusercontent.com/arghamdi9-dev/linkedin-posts/main/assets/headshot.jpg
  Needs python playwright and Chrome at /usr/bin/google-chrome.

JSON spec:
{
  "kicker_ar": "إدارة المرافق", "kicker_en": "Facility Management",
  "title_ar": "النص العادي", "title_ar_em": "الجزء الملوّن",
  "title_en": "English title",
  "sub_ar_bold": "أربعة أسباب", "sub_ar": "بقية السطر", "sub_en": "English subline",
  "cards": [ {"icon": "lucide-name", "ar": "", "en": "", "ar_detail": "", "en_detail": ""}, ... 4 items ],
  "banner_ar": "", "banner_ar_em": "", "banner_en": ""
}
Occasion layout (national days, Eid/Ramadan, awareness days, conferences): add "layout": "occasion"
{
  "layout": "occasion", "accent": "green" | "olive",
  "kicker_ar": "مناسبة وطنية", "kicker_en": "National Occasion",
  "date_ar": "22 فبراير", "date_en": "22 February",
  "hero_icon": "lucide-name",
  "title_ar": "", "title_ar_em": "", "title_en": "",
  "message_ar": "سطران أو ثلاثة", "message_en": "One or two lines",
  "pillars": [ {"icon": "", "ar": "", "en": ""}, ... 0 or 3 items ],
  "banner_ar": "", "banner_ar_em": "", "banner_en": ""   (banner optional)
}
Never draw the Saudi flag, official event logos or emblems; use icons and colour only.
The title shrinks automatically if the layout would overflow.
"""
import json, pathlib, re, sys, html as h
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent
FONTS = ROOT / "node_modules/@fontsource/baloo-bhaijaan-2/files"
ICONS = ROOT / "node_modules/lucide-static/icons"
HEADSHOT = ROOT / "headshot.jpg"
e = h.escape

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

def render(spec, out_png):
    layout = spec.get("layout", "cards")
    accent = {"olive": ("#6E7A4C", "#E9EBDC", "#C9D3A6"),
              "green": ("#1E6B47", "#DDEBE2", "#BFE0CB")}[spec.get("accent", "olive")]
    cards = ""
    for i, c in enumerate(spec.get("cards", []), 1):
        cards += f"""
    <div class="card">
      <div class="card-top"><div class="badge">{i}</div><div class="icon">{icon(c['icon'])}</div></div>
      <div class="ar-title">{e(c['ar'])}</div>
      <div class="en-title" dir="ltr">{e(c['en'])}</div>
      <div class="rule"></div>
      <div class="ar-detail">{e(c['ar_detail'])}</div>
      <div class="en-detail" dir="ltr">{e(c['en_detail'])}</div>
    </div>"""
    banner = ""
    if spec.get("banner_ar"):
        banner = f"""<div class="banner">
    <div class="ar">{e(spec['banner_ar'])} <em>{e(spec.get('banner_ar_em',''))}</em></div>
    <div class="en" dir="ltr">{e(spec.get('banner_en',''))}</div>
  </div>"""
    kicker = f"""<div class="kicker">{e(spec['kicker_ar'])}<span>|</span><bdi>{e(spec['kicker_en'])}</bdi></div>"""
    title = f"""<h1>{e(spec['title_ar'])} <em>{e(spec.get('title_ar_em',''))}</em></h1>
  <div class="en-h1" dir="ltr">{e(spec['title_en'])}</div>"""
    if layout == "occasion":
        pillars = "".join(f"""<div class="pillar"><div class="p-icon">{icon(pl['icon'], 40, accent[0])}</div>
      <div class="p-ar">{e(pl['ar'])}</div><div class="p-en" dir="ltr">{e(pl['en'])}</div></div>"""
                          for pl in spec.get("pillars", []))
        main = f"""<div class="main occ">
  {kicker}
  <div class="date-chip">{e(spec['date_ar'])}<span>·</span><bdi>{e(spec['date_en'])}</bdi></div>
  <div class="hero"><div class="ring"><div class="disc">{icon(spec['hero_icon'], 96, accent[0], 1.6)}</div></div></div>
  {title}
  <div class="msg"><div class="ar">{e(spec['message_ar'])}</div><div class="en" dir="ltr">{e(spec['message_en'])}</div></div>
  {f'<div class="pillars">{pillars}</div>' if pillars else ''}
  {banner}
  </div>"""
    else:
        main = f"""{kicker}
  {title}
  <div class="sub"><b>{e(spec['sub_ar_bold'])}</b> {e(spec['sub_ar'])} &nbsp;·&nbsp; <bdi>{e(spec['sub_en'])}</bdi></div>
  <div class="grid">{cards}</div>
  {banner}"""
    if HEADSHOT.exists():
        avatar = f'<img class="avatar" src="{HEADSHOT.as_uri()}">'
    else:
        avatar = f'<div class="avatar ph">{icon("user-round", 46, "#FFFDF8", 2)}</div>'

    doc = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
{font_face(700)}
{font_face(800)}
:root {{ --bg:#F6F1E6; --card:#FFFCF5; --line:#E5DCC8;
  --olive:{accent[0]}; --olive-soft:{accent[1]}; --navy:#3E4C63; --muted:#6B7280; --on-navy:{accent[2]}; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1080px; height:1350px; background:var(--bg); overflow:hidden;
  font-family:'Baloo Bhaijaan 2'; font-weight:700; color:var(--navy);
  padding:56px 60px 44px; display:flex; flex-direction:column; }}
.kicker {{ align-self:center; background:var(--olive-soft); color:var(--olive);
  border-radius:999px; padding:8px 26px 4px; font-size:22px; }}
.kicker span {{ opacity:.55; margin:0 10px; }}
h1 {{ text-align:center; font-weight:800; font-size:70px; line-height:1.15; margin-top:22px; }}
h1 em {{ font-style:normal; color:var(--olive); }}
.en-h1 {{ text-align:center; font-size:36px; color:var(--olive); margin-top:2px; }}
.sub {{ text-align:center; font-size:25px; color:var(--muted); margin-top:12px; }}
.sub b {{ color:var(--navy); }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:26px; margin-top:36px; }}
.card {{ background:var(--card); border:2px solid var(--line); border-radius:28px; padding:26px 30px 24px; }}
.card-top {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; }}
.badge {{ width:62px; height:62px; border-radius:50%; background:var(--olive); color:#FFFCF5;
  font-size:34px; font-weight:800; display:flex; align-items:center; justify-content:center; padding-top:6px; }}
.icon {{ width:72px; height:72px; border-radius:20px; background:var(--olive-soft);
  display:flex; align-items:center; justify-content:center; }}
.ar-title {{ font-size:36px; font-weight:800; line-height:1.25; }}
.en-title {{ font-size:25px; color:var(--olive); text-align:right; line-height:1.2; }}
.rule {{ height:2px; background:var(--line); margin:14px 0 12px; }}
.ar-detail {{ font-size:23px; color:var(--navy); opacity:.85; line-height:1.35; }}
.en-detail {{ font-size:20px; color:var(--muted); text-align:right; line-height:1.3; margin-top:2px; }}
.banner {{ margin-top:30px; background:var(--navy); border-radius:28px; color:#FFFCF5;
  padding:24px 30px 20px; text-align:center; }}
.banner .ar {{ font-size:40px; font-weight:800; line-height:1.2; }}
.banner .ar em {{ font-style:normal; color:var(--on-navy); }}
.banner .en {{ font-size:25px; opacity:.85; margin-top:4px; }}
.main.occ {{ flex:1; min-height:0; overflow:hidden; display:flex; flex-direction:column;
  align-items:center; justify-content:center; text-align:center; }}
.date-chip {{ margin-top:14px; color:var(--navy); font-size:24px; border:2px solid var(--line);
  border-radius:999px; padding:6px 24px 2px; background:var(--card); }}
.date-chip span {{ margin:0 10px; color:var(--olive); }}
.hero {{ margin-top:26px; }}
.ring {{ width:212px; height:212px; border-radius:50%; border:3px dashed var(--olive); opacity:1;
  display:flex; align-items:center; justify-content:center; }}
.disc {{ width:178px; height:178px; border-radius:50%; background:var(--olive-soft);
  display:flex; align-items:center; justify-content:center; }}
.occ h1 {{ margin-top:22px; }}
.msg {{ margin-top:22px; max-width:860px; }}
.msg .ar {{ font-size:30px; line-height:1.45; color:var(--navy); }}
.msg .en {{ font-size:23px; line-height:1.35; color:var(--muted); margin-top:8px; }}
.pillars {{ display:grid; grid-template-columns:repeat(3,1fr); gap:20px; margin-top:34px; width:100%; }}
.pillar {{ background:var(--card); border:2px solid var(--line); border-radius:24px; padding:20px 16px 16px; }}
.p-icon {{ width:64px; height:64px; margin:0 auto 10px; border-radius:18px; background:var(--olive-soft);
  display:flex; align-items:center; justify-content:center; }}
.p-ar {{ font-size:27px; font-weight:800; line-height:1.25; }}
.p-en {{ font-size:19px; color:var(--olive); line-height:1.25; }}
.occ .banner {{ width:100%; }}
.footer {{ margin-top:auto; display:flex; align-items:center; gap:20px;
  border-top:2px solid var(--line); padding-top:24px; }}
.avatar {{ width:86px; height:86px; border-radius:50%; object-fit:cover; border:3px solid var(--olive); }}
.avatar.ph {{ background:var(--olive); display:flex; align-items:center; justify-content:center; }}
.who .name {{ font-size:30px; font-weight:800; line-height:1.2; }}
.who {{ white-space:nowrap; }}
.who .en-name {{ color:var(--muted); font-size:22px; line-height:1.2; text-align:right; }}
.who .role {{ font-size:23px; color:var(--olive); }}
.social {{ margin-right:auto; display:flex; flex-direction:column; gap:10px; direction:ltr; }}
.social div {{ display:flex; align-items:center; gap:10px; font-size:20px; white-space:nowrap; color:var(--navy); line-height:1; }}
.social i {{ font-style:normal; width:34px; height:34px; border-radius:9px; background:var(--navy); color:#FFFCF5;
  display:flex; align-items:center; justify-content:center; font-size:19px; font-weight:800; padding-top:3px; }}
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
      <div><i>X</i>@ABDURAHMANALG10</div>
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
        # Shrink the title until the footer fits inside the canvas (min 46px).
        size = pg.evaluate("""() => {
          const h1 = document.querySelector('h1'), f = document.getElementById('footer');
          let s = 70;
          const fits = () => { const r = f.getBoundingClientRect(), m = f.previousElementSibling;
             return r.bottom <= 1350 - 40 && m.scrollHeight <= m.clientHeight + 1 &&
                    (m.classList.contains('main') ? m.lastElementChild : m).getBoundingClientRect().bottom + 20 <= r.top; };
          while (!fits() && s > 46) { s -= 2; h1.style.fontSize = s + 'px'; }
          return fits() ? s : -s;
        }""")
        pg.screenshot(path=str(out_png), full_page=False)
        b.close()
    if size < 0:
        sys.exit(f"OVERFLOW: content does not fit even at title {-size}px; shorten the text")
    print(f"ok {out_png} title={size}px")

if __name__ == "__main__":
    render(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")), sys.argv[2])
