#!/usr/bin/env python
"""Pipeline caroselli Instagram "Il voto è tuo" (@voto.tuo).

    python generate.py                 # tutti i caroselli
    python generate.py 1 4             # solo carosello 1 e 4
    python generate.py --reparse       # rigenera i JSON da content/Caroselli.txt (sovrascrive le modifiche!)

Flusso:
  content/Caroselli.txt -> content/carosello-NN.json (modificabile a mano)
  -> HTML (stile brand) -> PNG 1080x1350 in output/carosello-NN/
  -> in coda le 2 slide fisse (assets/final_proposte.png, assets/final_cta.png)

Foto opzionali: photos/NN/SS.jpg|png|webp  (NN = carosello, SS = numero slide, 2 cifre).
"""
import html, json, os, re, sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("VT_WORKDIR") or os.getcwd())
CONTENT, OUT, PHOTOS = (ROOT / d for d in ("content", "output", "photos"))
ASSETS, FONTS = SKILL_DIR / "assets", SKILL_DIR / "fonts"
W, H = 1080, 1350
YELLOW, BLACK = "#FFD95A", "#111111"
def config():
    """config.json della cartella di lavoro, altrimenti config.default.json della skill"""
    for p in (ROOT / "config.json", SKILL_DIR / "config.default.json"):
        if p.exists():
            return json.loads(p.read_text("utf-8"))
    raise SystemExit("config.default.json mancante")


FINAL_SLIDES = [ASSETS / "final_proposte.png", ASSETS / "final_cta.png"]


# ---------------------------------------------------------------- parsing
def parse_txt(path: Path):
    """Ritorna {n: [slide...]}. slide = {"n", "label", "lines"}; placeholder 'Incolla...' scartati."""
    caros, cur, slide = {}, None, None
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        if m := re.match(r"^Carosello\s+(\d+)", line):
            cur, slide = int(m[1]), None
            caros[cur] = []
            continue
        if cur is None:
            continue
        if m := re.match(r"^Slide\s+(\d+)\s*[,–\-:]?\s*(.*)$", line):
            slide = {"n": int(m[1]), "label": m[2].strip(), "lines": []}
            caros[cur].append(slide)
            continue
        if re.search(r"incolla", line, re.I):
            continue
        if slide is None:  # testo prima di "Slide 1" (es. carosello 10): è la copertina
            slide = {"n": 1, "label": "copertina", "lines": []}
            caros[cur].append(slide)
        line = re.sub(r"\s*\((?:freccia|[^)]*rimanda)[^)]*\)", "", line).strip()  # note di regia
        slide["lines"].append(line)
    # scarta slide rimaste vuote (i placeholder delle 2 slide fisse)
    return {k: [s for s in v if s["lines"]] for k, v in caros.items() if v}


def classify(slides):
    """Assegna un 'kind' a ogni slide: cover | closing | content."""
    for i, s in enumerate(slides):
        text = " ".join(s["lines"])
        if i == 0:
            s["kind"] = "cover"
        elif "Rendiamo stabili le regole" in text:
            s["kind"] = "closing"
        else:
            s["kind"] = "content"
        s["label"] = "" if s["kind"] in ("cover", "closing") else s["label"]
        if s["label"]:
            s["label"] = s["label"][0].upper() + s["label"][1:]
    return slides


def load_all(reparse=False):
    CONTENT.mkdir(exist_ok=True)
    src = CONTENT / "Caroselli.txt"
    parsed = None
    for n in range(1, 100):
        f = CONTENT / f"carosello-{n:02d}.json"
        if reparse or not f.exists():
            parsed = parsed or parse_txt(src)
            if n in parsed:
                f.write_text(json.dumps({"n": n, "slides": classify(parsed[n])}, ensure_ascii=False, indent=2), "utf-8")
    return {int(p.stem.split("-")[1]): json.loads(p.read_text("utf-8")) for p in sorted(CONTENT.glob("carosello-*.json"))}


# ---------------------------------------------------------------- html
def esc(t):
    return html.escape(t)


def body_html(lines):
    out = []
    for ln in lines:
        bullet = ln.startswith("* ")
        ln = ln[2:] if bullet else ln
        m = re.match(r"^([^:.]{2,16}):\s+(.*)$", ln)
        if m:
            inner = f'<span class="tag">{esc(m[1])}</span> {esc(m[2])}'
        else:
            inner = esc(ln)
        out.append(f'<p class="{"bl" if bullet else ""}">{inner}</p>')
    return "\n".join(out)


def find_photo(n, s):
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = PHOTOS / f"{n:02d}" / f"{s:02d}.{ext}"
        if p.exists():
            return p.as_uri()
    return None


CSS = f"""
@font-face {{ font-family:Oswald; src:url('{(FONTS/'Oswald.ttf').as_uri()}'); font-weight:200 700; }}
@font-face {{ font-family:Anton;  src:url('{(FONTS/'Anton.ttf').as_uri()}'); }}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:{W}px;height:{H}px;overflow:hidden;font-family:Oswald,sans-serif;color:{BLACK};background:#fff;position:relative}}
.bg{{position:absolute;inset:0}}
.yellow{{background:{YELLOW}}}
.dots{{background:{YELLOW} radial-gradient(rgba(0,0,0,.09) 3px,transparent 3.5px) 0 0/34px 34px}}
.logo{{position:absolute;top:54px;left:50%;transform:translateX(-50%);height:220px;z-index:5}}
.photo{{position:absolute;left:0;right:0;bottom:0;height:46%;background-size:cover;background-position:center 22%}}
.photo.full{{top:0;height:100%}}
.shade{{position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,.05),rgba(0,0,0,.45))}}
.content{{position:absolute;left:84px;right:84px;top:330px;z-index:4}}
.content.haspic{{bottom:calc(46% + 20px)}}
.content.nopic{{bottom:150px;display:flex;flex-direction:column;justify-content:center;top:300px}}
.chip{{display:inline-block;align-self:flex-start;background:{YELLOW};font-weight:700;font-size:58px;line-height:1.1;padding:6px 20px;transform:rotate(-1.6deg);margin-bottom:34px;transform-origin:left}}
.txt p{{font-weight:500;line-height:1.22;margin-bottom:.55em}}
.txt p.bl{{padding-left:1em;text-indent:-1em}} .txt p.bl::before{{content:'•  '}}
.tag{{background:{YELLOW};font-weight:700;padding:0 10px;margin-right:4px}}
.hp .logo{{height:170px;top:36px}} .hp .content{{top:235px}} .hp .photo{{height:42%}} .hp .content.haspic{{bottom:calc(42% + 16px)}}
.hp .chip{{font-size:50px;margin-bottom:24px}}
.pager{{background:#fff;padding:4px 16px;border-radius:30px;position:absolute;right:56px;bottom:46px;font-weight:600;font-size:34px;z-index:6;display:flex;gap:14px;align-items:center}}
.pager .ar{{font-size:46px}}
/* layout */
.box{{border:6px solid {BLACK};border-radius:38px;box-shadow:16px 16px 0 {BLACK};padding:46px 52px}}
.box.y{{background:{YELLOW}}} .box.w{{background:#fff}}
.hl p{{margin-bottom:.35em}} .hl p span{{background:{YELLOW};box-decoration-break:clone;-webkit-box-decoration-break:clone;padding:2px 14px;line-height:1.5}}
.li{{display:flex;gap:30px;align-items:flex-start;margin-bottom:.6em}}
.li .n{{flex:none;width:1.5em;height:1.5em;border-radius:50%;background:{YELLOW};border:5px solid {BLACK};font-weight:700;font-size:.75em;display:flex;align-items:center;justify-content:center;margin-top:.12em}}
.li .t{{font-weight:500;line-height:1.2}}
.intro{{font-weight:500;line-height:1.22;margin-bottom:34px}}
.cards{{display:flex;gap:34px}}
.card{{flex:1;background:{YELLOW};border:6px solid {BLACK};border-radius:34px;box-shadow:13px 13px 0 {BLACK};padding:26px 28px 30px}}
.card.w{{background:#fff}}
.card .big{{font-family:Anton;font-size:128px;line-height:1}} .card .unit{{font-weight:700;font-size:42px;text-transform:uppercase;line-height:1.05;margin-top:6px}}
.card .sub{{font-weight:500;font-size:32px;line-height:1.15;margin-top:8px}}
.bars{{width:100%}}
.brow{{display:flex;align-items:center;gap:22px;margin-bottom:26px;font-size:40px}}
.brow .bl{{flex:none;width:300px;font-weight:500;line-height:1.05}}
.brow .bt{{flex:1;position:relative;height:56px}}
.brow .bb{{height:100%;background:{BLACK};border-radius:6px}} .brow.hi .bb{{background:{YELLOW};border:5px solid {BLACK}}}
.brow .bv{{flex:none;width:130px;font-weight:700;font-size:46px;text-align:right}}
/* standard (feedback team social): 2 titoletti gialli storti + frase, foto in basso a destra */
.std .wrap{{position:absolute;left:84px;right:84px;top:350px;z-index:4}}
.std .chip,.std .t{{font-family:Anton,Oswald,sans-serif;font-weight:400;letter-spacing:.01em}}
.cover .t1,.cover .t2,.cover .t3{{font-family:Anton,Oswald,sans-serif;font-weight:400;letter-spacing:.01em}}
.std .chip{{font-size:calc(54px*var(--k,1));transform:rotate(-2deg);margin-bottom:calc(26px*var(--k,1));padding:6px 20px}}
.std.ybg .chip{{background:#fff}}
.std .t{{font-weight:400;color:#111}}
.std .b1 .t{{font-size:calc(42px*var(--k,1));line-height:1.25;margin-bottom:calc(40px*var(--k,1))}}
.std .b2 .t{{font-size:calc(60px*var(--k,1));line-height:1.15}}
.std .slot{{position:absolute;right:0;bottom:0;width:600px;height:460px;background-size:contain;background-repeat:no-repeat;background-position:right bottom;z-index:2}}
/* cover */
.crows{{position:absolute;left:0;right:0;bottom:150px;z-index:4}}
.crow{{display:table;margin:0 auto;white-space:nowrap;font-family:Anton,Oswald,sans-serif;color:#111;letter-spacing:.01em;padding:16px 40px;line-height:1.1}}
.crow.r1{{background:#fff;font-size:70px;padding-bottom:34px;position:relative;z-index:1}}
.crow.r2{{background:{YELLOW};color:#111;font-size:86px;transform:rotate(-1deg);padding:22px 56px 32px;position:relative;z-index:2;margin-top:-14px}}
.crow.r3{{background:#fff;font-size:46px;padding-top:34px;position:relative;z-index:3;margin-top:-14px}}
.cover.nopic .bgph{{background:#3b3b3b}}

.cover .titles{{position:absolute;left:60px;right:60px;bottom:150px;z-index:4;text-align:center}}
.cover .t1,.cover .t2,.cover .t3{{display:inline-block;margin:12px 0}}
.cover .t1{{background:#fff;font-size:64px;line-height:1.2;padding:12px 40px;transform:rotate(-1.5deg)}}
.cover .t2{{background:{YELLOW};font-size:64px;line-height:1.2;padding:12px 40px;transform:rotate(-2.5deg)}}
.cover .t3{{background:#fff;font-size:38px;line-height:1.3;padding:10px 32px;transform:rotate(1deg)}}
.cover.nopic .t2{{background:#111;color:#fff}}
.cover.nopic .logo{{top:70px}}
/* chiusura */
.closing .big{{font-family:Anton;font-size:88px;line-height:1.08;text-transform:uppercase}}
.closing .sub{{font-weight:500;font-size:46px;line-height:1.25;margin-top:36px}}
.closing .btn{{position:absolute;left:84px;right:84px;bottom:90px;background:{BLACK};color:#fff;font-weight:700;font-size:52px;padding:26px 36px;border-radius:22px;display:flex;justify-content:space-between;align-items:center}}
"""

FIT_JS = """
(() => {
  const box = document.querySelector('.content'); const txt = document.querySelector('.txt');
  if (!box || !txt) return;
  const maxH = box.getBoundingClientRect().height;
  let size = parseFloat(txt.dataset.max);
  const min = 30;
  while (size > min) {
    txt.style.fontSize = size + 'px';
    if (box.scrollHeight <= maxH + 1) break;
    size -= 2;
  }
  const chip = box.querySelector('.chip');
  // se ancora non entra, riduci anche il chip
  if (box.scrollHeight > maxH + 1 && chip) chip.style.fontSize = '46px';
})();
"""


FIT_STD = r"""
(async () => {
  const w = document.querySelector('.std .wrap'); if (!w) return;
  let sr = null;
  const slot = document.querySelector('.std .slot');
  if (slot) {
    const m = getComputedStyle(slot).backgroundImage.match(/url\(["']?(.*?)["']?\)/);
    if (m) {
      const im = new Image(); im.src = m[1];
      await new Promise(r => { im.onload = r; im.onerror = r; });
      const R = slot.getBoundingClientRect();
      const sc = Math.min(R.width / im.naturalWidth, R.height / im.naturalHeight);
      const iw = im.naturalWidth * sc, ih = im.naturalHeight * sc;
      sr = {l: R.right - iw, t: R.bottom - ih, r: R.right, b: R.bottom};
    }
  }
  const hit = () => {
    if (!sr) return false;
    for (const e of w.querySelectorAll('.chip,.t')) {
      const rg = document.createRange(); rg.selectNodeContents(e);
      for (const q of rg.getClientRects()) {
        if (q.width > 1 && q.right > sr.l - 14 && q.left < sr.r && q.bottom > sr.t - 14 && q.top < sr.b) return true;
      }
    }
    return false;
  };
  let k = 1;
  while (k > 0.55) {
    document.body.style.setProperty('--k', k);
    if (w.getBoundingClientRect().bottom <= 905 && !hit()) break;
    k -= 0.03;
  }
})();
"""

FIT_CLOSING = """
(() => {
  const c = document.querySelector('.closing .content'); if (!c) return;
  const big = c.querySelector('.big'), sub = c.querySelector('.sub'), b = document.querySelector('.closing .btn');
  const limit = (b ? b.getBoundingClientRect().top : 1260) - 36;
  let k = 1;
  while (k > 0.5) {
    big.style.fontSize = (88 * k) + 'px'; sub.style.fontSize = (46 * k) + 'px'; sub.style.marginTop = (36 * k) + 'px';
    if (sub.getBoundingClientRect().bottom <= limit) break;
    k -= 0.04;
  }
})();
"""

QA_JS = r"""
(async () => {
  const out = [];
  const lines = (sel) => { const r = []; document.querySelectorAll(sel).forEach(e => {
    const rg = document.createRange(); rg.selectNodeContents(e);
    for (const q of rg.getClientRects()) if (q.width > 1 && q.height > 1) r.push({n: sel, l: q.left, t: q.top, r: q.right, b: q.bottom, txt: (e.textContent || '').slice(0, 24)});
  }); return r; };
  const T = [...lines('.chip'), ...lines('.t'), ...lines('.crow'), ...lines('.big'), ...lines('.sub'), ...lines('.btn span'), ...lines('.txt')];
  const box = (sel) => { const e = document.querySelector(sel); if (!e) return null; const q = e.getBoundingClientRect(); return {l: q.left, t: q.top, r: q.right, b: q.bottom}; };
  const logo = box('.logo'), btn = box('.btn');
  let sr = null; const slot = document.querySelector('.slot');
  if (slot) {
    const m = getComputedStyle(slot).backgroundImage.match(/url\(["']?(.*?)["']?\)/);
    if (m) { const im = new Image(); im.src = m[1]; await new Promise(r => { im.onload = r; im.onerror = r; });
      const R = slot.getBoundingClientRect(); const sc = Math.min(R.width / im.naturalWidth, R.height / im.naturalHeight);
      sr = {l: R.right - im.naturalWidth * sc, t: R.bottom - im.naturalHeight * sc, r: R.right, b: R.bottom}; }
  }
  const x = (a, b, m = 0) => a && b && a.r > b.l + m && a.l < b.r - m && a.b > b.t + m && a.t < b.b - m;
  for (const t of T) {
    if (t.l < 20 || t.r > 1060 || t.t < 20 || t.b > 1330) out.push('testo fuori margine: ' + t.txt);
    if (logo && x(t, logo, 2) && !document.body.classList.contains('cover')) out.push('testo sul logo: ' + t.txt);
    if (sr && x(t, sr, 2)) out.push('testo sulla foto: ' + t.txt);
    if (btn && !t.n.includes('btn') && x(t, btn, 2)) out.push('testo sotto il bottone: ' + t.txt);
  }
  return [...new Set(out)];
})();
"""


NL = chr(10)


def _titles():
    f = CONTENT / "titles.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else {}


def blocks_for(n, sl):
    """Schema standard: [{"title","text"}, ...] (max 2 blocchi).
    Priorità: marcatori '# Titolo' nel copy > content/titles.json (titolo 2) > titolo automatico."""
    lines = [l[2:] if l.startswith("* ") else l for l in sl["lines"]]
    t1_auto = sl.get("label") or "In breve"
    marks = [i for i, l in enumerate(lines) if l.startswith("# ")]
    if marks:
        out, cur = [], None
        for l in lines:
            if l.startswith("# "):
                cur = {"title": l[2:].strip(), "text": []}; out.append(cur)
            elif cur is None:
                cur = {"title": t1_auto, "text": [l]}; out.append(cur)
            else:
                cur["text"].append(l)
        return [{"title": b["title"], "text": NL.join(b["text"])} for b in out][:2]
    ov = _titles().get(f"{n:02d}/{sl['n']:02d}") or [None, None]
    t1 = ov[0] or t1_auto
    t2 = ov[1] or "In sintesi"
    if len(lines) >= 2:
        a, b = lines[0], NL.join(lines[1:])
    else:
        parts = re.split(r"(?<=[.!?])\s+", lines[0], maxsplit=1)
        if len(parts) < 2:
            return [{"title": t1, "text": lines[0]}]
        a, b = parts
    m = re.match(r"^Per te vuol dire che\s+(.*)$", b)
    if m:
        t2, b = "Per te vuol dire", m[1][0].upper() + m[1][1:]
    return [{"title": t1, "text": a}, {"title": t2, "text": b}]


def std_html(n, sl, logo_uri, photo):
    ybg = sl.get("ybg")
    blocks = "".join(
        f'<div class="b{i}"><div class="chip">{esc(b["title"])}</div><div class="t">{esc(b["text"]).replace(chr(10), "<br>")}</div></div>'
        for i, b in enumerate(sl["blocks"], 1))
    slot = f'<div class="slot" style="background-image:url({photo})"></div>' if photo else ""
    return (f'<body class="std {"ybg" if ybg else ""}"><div class="bg {"yellow" if ybg else ""}"></div>'
            f'<img class="logo" src="{logo_uri}">{slot}<div class="wrap">{blocks}</div></body>')


def cover_rows(n, lines):
    """Copertina = 3 righe attaccate: bianca dritta / gialla obliqua / bianca dritta.
    Righe da content/titles.json ("NN/01": [r1, r2, r3]) oppure dal copy (prime 3 righe)."""
    ov = _titles().get(f"{n:02d}/01")
    rows = ov if ov else list(lines[:3])
    return [r for r in rows if r]


FIT_COVER = """
(() => { document.querySelectorAll('.crow').forEach(e => {
  let s = parseFloat(getComputedStyle(e).fontSize);
  while (e.offsetWidth > 960 && s > 24) { s -= 2; e.style.fontSize = s + 'px'; }
}); })();
"""


def slide_html(n, sl, total, logo_uri):
    kind, photo = sl["kind"], find_photo(n, sl["n"])
    lines, label = sl["lines"], sl.get("label", "")
    pager = f'<div class="pager"><span>{sl["n"]}/{total}</span><span class="ar">→</span></div>'
    logo = f'<img class="logo" src="{logo_uri}">'

    if kind == "cover":
        rows = cover_rows(n, lines)
        bg = (f'<div class="photo full" style="background-image:url({photo})"></div><div class="shade"></div>'
              if photo else '<div class="bg bgph"></div>')
        rh = "".join(f'<div class="crow r{i}">{esc(t)}</div>' for i, t in enumerate(rows, 1))
        return (f'<body class="cover {"haspic" if photo else "nopic"}">{bg}{logo}<div class="crows">{rh}</div></body>')

    if kind == "closing":
        big, *rest = lines
        arrow = [l for l in rest if "→" in l or re.match(r"^Le (nostre|altre) proposte", l)]
        sub = "".join(f"<p>{esc(l)}</p>" for l in rest if l not in arrow)
        btn = (f'<div class="btn"><span>{esc(arrow[0].replace("→","").strip())}</span><span>→</span></div>' if arrow else "")
        return (f'<body class="closing"><div class="bg yellow"></div>{logo}'
                f'<div class="content nopic" style="top:360px"><div class="big">{esc(big)}</div>'
                f'<div class="sub">{sub}</div></div>{btn}</body>')

    # content
    if sl.get("layout") == "std":
        return std_html(n, sl, logo_uri, photo)
    layout = sl.get("layout", "plain")
    data = sl.get("data")
    bgcls = "yellow" if (layout in ("box_w", "cards_w") or re.search(r"propost", label, re.I)) else ""
    pic = f'<div class="photo" style="background-image:url(\'{photo}\')"></div>' if photo else ""
    chip = f'<div class="chip">{esc(label)}</div>' if label else ""
    hp = "hp" if photo else ""
    if layout in ("box_y", "box_w"):
        inner = f'<div class="box {layout[-1]}"><div class="txt" data-max="60">{body_html(lines)}</div></div>'
    elif layout == "strip":
        inner = '<div class="txt hl" data-max="58">' + "".join(f"<p><span>{esc(l)}</span></p>" for l in lines) + "</div>"
    elif layout == "list":
        items = [l[2:] if l.startswith("* ") else l for l in lines]
        if len(items) < 3:  # un solo paragrafo: spezza per frase
            items = [x.strip() for x in re.split(r"(?<=[.;!?])\s+", " ".join(items)) if x.strip()]
        inner = '<div class="txt" data-max="54">' + "".join(
            f'<div class="li"><span class="n">{i}</span><span class="t">{esc(t)}</span></div>' for i, t in enumerate(items, 1)) + "</div>"
    elif layout in ("cards_y", "cards_w"):
        cards = "".join(
            f'<div class="card {"w" if layout=="cards_w" else ""}"><div class="big">{esc(c["big"])}</div>'
            f'<div class="unit">{esc(c.get("unit",""))}</div><div class="sub">{esc(c.get("sub",""))}</div></div>' for c in data)
        inner = f'<div class="txt intro" data-max="52">{body_html(lines)}</div><div class="cards">{cards}</div>'
    elif layout == "bars":
        mx = max(r["v"] for r in data) or 1
        rows = "".join(
            f'<div class="brow {"hi" if r.get("hi") else ""}"><span class="bl">{esc(r["l"])}</span>'
            f'<span class="bt"><div class="bb" style="width:{max(r["v"]/mx*100,2):.1f}%"></div></span>'
            f'<span class="bv">{esc(str(r.get("show", r["v"])))}</span></div>' for r in data)
        inner = f'<div class="txt intro" data-max="46">{body_html(lines)}</div><div class="bars">{rows}</div>'
    else:
        inner = f'<div class="txt" data-max="68">{body_html(lines)}</div>'
    return (f'<body class="{hp}"><div class="bg {bgcls}"></div>{pic}{logo}'
            f'<div class="content {"haspic" if photo else "nopic"}">{chip}{inner}</div>{pager}</body>')


def auto_layouts(n, slides):
    """Default: schema STANDARD (2 titoletti gialli + frase, foto in basso a destra, ogni 3ª slide su giallo).
    Il vecchio mix di layout resta con VT_LEGACY=1."""
    if not os.environ.get("VT_LEGACY"):
        c = 0
        for sl in slides:
            if sl["kind"] != "content":
                continue
            sl["layout"] = "std"
            sl["blocks"] = blocks_for(n, sl)
            sl["ybg"] = c % 3 == 2
            c += 1
        return slides
    # --- legacy ---
    over = json.loads((CONTENT / "layouts.json").read_text("utf-8")) if (CONTENT / "layouts.json").exists() else {}
    cyc, c = ["box_y", "strip", "plain", "box_w", "list", "strip", "box_y", "plain"], 0
    for sl in slides:
        if sl["kind"] != "content":
            continue
        key = f"{n:02d}/{sl['n']:02d}"
        if key in over:
            sl.update(over[key]); continue
        if sl.get("layout"):
            continue
        has_photo = find_photo(n, sl["n"]) is not None
        multi = len(sl["lines"]) >= 2 or sum(len(l) for l in sl["lines"]) > 170
        if any(l.startswith("* ") for l in sl["lines"]) and len(sl["lines"]) >= 3:
            sl["layout"] = "list"
        elif has_photo:
            sl["layout"] = "strip" if c % 2 else "plain"
        else:
            lay = cyc[c % len(cyc)]
            sl["layout"] = "plain" if lay == "list" and not multi else lay
        c += 1
    return slides


# ---------------------------------------------------------------- render
WARN = []


def render(selected, reparse=False):
    from playwright.sync_api import sync_playwright

    data = load_all(reparse)
    logo_uri = (ASSETS / "logo.png").as_uri()
    todo = [n for n in data if not selected or n in selected]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for n in todo:
            slides = auto_layouts(n, data[n]["slides"])
            d = OUT / f"carosello-{n:02d}"
            d.mkdir(parents=True, exist_ok=True)
            for old in d.glob("*.png"):
                old.unlink()
            total = len(slides) + len(FINAL_SLIDES)
            for i, sl in enumerate(slides, 1):
                doc = f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>{slide_html(n, sl, total, logo_uri)}'
                tmp = OUT / "_tmp.html"
                tmp.write_text(doc, "utf-8")
                page.goto(tmp.as_uri())
                page.evaluate("document.fonts.ready")
                page.evaluate(FIT_JS)
                page.evaluate(FIT_STD)
                page.evaluate(FIT_COVER)
                page.evaluate(FIT_CLOSING)
                for msg in page.evaluate(QA_JS):
                    WARN.append(f"carosello {n:02d} slide {i}: {msg}")
                page.screenshot(path=str(d / f"{i:02d}.png"))
            for j, f in enumerate(FINAL_SLIDES, len(slides) + 1):
                (d / f"{j:02d}.png").write_bytes(f.read_bytes())
            (OUT / "_tmp.html").unlink(missing_ok=True)
            print(f"carosello {n:02d}: {total} slide -> {d}")
        browser.close()
    if WARN:
        print("\nATTENZIONE: da controllare/sistemare a mano")
        for w in WARN:
            print("  -", w)
    else:
        print("\nControllo automatico: nessuna sovrapposizione di testo.")
    rows = "".join(
        f'<h2>{d.name}</h2><div class="r">' + "".join(f'<img src="{d.name}/{f.name}" loading="lazy">' for f in sorted(d.glob("*.png"))) + "</div>"
        for d in sorted(OUT.glob("carosello-*")))
    (OUT / "anteprima.html").write_text(
        '<meta charset="utf-8"><title>Anteprima caroselli</title><style>body{font-family:sans-serif;background:#222;color:#fff;margin:16px}'
        'h2{margin:24px 0 8px}.r{display:flex;gap:8px;overflow-x:auto;padding-bottom:8px}img{height:520px;border-radius:4px}</style>' + rows, "utf-8")
    (OUT / "qa-report.txt").write_text("\n".join(WARN) or "ok", "utf-8")


if __name__ == "__main__":
    args = sys.argv[1:]
    reparse = "--reparse" in args
    render({int(a) for a in args if a.isdigit()}, reparse)
