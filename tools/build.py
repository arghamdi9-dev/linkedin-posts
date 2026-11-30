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
    cards = ""
    for i, c in enumerate(spec["cards"], 1):
        cards += f"""
    <div class="card">
      <div class="card-top"><div class="badge">{i}</div><div class="icon">{icon(c['icon'])}</div></div>
      <div class="ar-title">{e(c['ar'])}</div>
      <div class="en-title" dir="ltr">{e(c['en'])}</div>
      <div class="rule"></div>
      <div class="ar-detail">{e(c['ar_detail'])}</div>
      <div class="en-detail" dir="ltr">{e(c['en_detail'])}</div>
    </div>"""
    if HEADSHOT.exists():
        avatar = f'<img class="avatar" src="{HEADSHOT.as_uri()}">'
    else:
        avatar = f'<div class="avatar ph">{icon("user-round", 46, "#FFFDF8", 2)}</div>'

    doc = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
{font_face(700)}
{font_face(800)}
:root {{ --bg:#F6F1E6; --card:#FFFCF5; --line:#E5DCC8;
  --olive:#6E7A4C; --olive-soft:#E9EBDC; --navy:#3E4C63; --muted:#6B7280; }}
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
.banner .ar em {{ font-style:normal; color:#C9D3A6; }}
.banner .en {{ font-size:25px; opacity:.85; margin-top:4px; }}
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
  <div class="kicker">{e(spec['kicker_ar'])}<span>|</span><bdi>{e(spec['kicker_en'])}</bdi></div>
  <h1>{e(spec['title_ar'])} <em>{e(spec.get('title_ar_em',''))}</em></h1>
  <div class="en-h1" dir="ltr">{e(spec['title_en'])}</div>
  <div class="sub"><b>{e(spec['sub_ar_bold'])}</b> {e(spec['sub_ar'])} &nbsp;·&nbsp; <bdi>{e(spec['sub_en'])}</bdi></div>
  <div class="grid">{cards}</div>
  <div class="banner">
    <div class="ar">{e(spec['banner_ar'])} <em>{e(spec.get('banner_ar_em',''))}</em></div>
    <div class="en" dir="ltr">{e(spec['banner_en'])}</div>
  </div>
  <div class="footer" id="footer">
    {avatar}
    <div class="who">
      <div class="name">عبدالرحمن الغامدي</div>
      <div class="en-name" dir="ltr">Abdulrahman ALghamdi</div>
      <div class="role">مدير العمليات &nbsp;|&nbsp; <bdi>Operations Manager</bdi></div>
    </div>
    <div class="social">
      <div><i>in</i>in/abdulrahman-alghamdi-9b4031187</div>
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
          const fits = () => { const r = f.getBoundingClientRect(); return r.bottom <= 1350 - 40 &&
             document.querySelector('.banner').getBoundingClientRect().bottom + 20 <= r.top; };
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
