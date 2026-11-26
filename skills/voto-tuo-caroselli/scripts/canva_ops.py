#!/usr/bin/env python
"""Traduce un carosello (content/carosello-NN.json + layout) in operazioni per edit-design di Canva.

    python canva_ops.py 1            # scrive canva/ops-01.json  (una lista per slide: {"n", "bg", "ops"})

Gli elementi sono nativi Canva (forme, testi, immagini): modificabili a mano.
Limite noto: i testi nuovi escono in Arial; il font brand si imposta poi in Canva (seleziona i testi -> Oswald/Anton).
I box sono dimensionati misurando il testo, con lo STESSO spazio sopra, sotto e ai lati (PAD).
"""
import json, re, sys
from pathlib import Path
from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import generate as G  # noqa: E402

YEL, BLK = "#FFD95A", "#111111"
W, H, M = 1080, 1350, 84
PAD = 44          # distanza testo-bordo, uguale su tutti e 4 i lati dei box
LH = 1.2
FONT = "C:/Windows/Fonts/arialbd.ttf"
RECT = "M0 0H100V100H0Z"
LOGO_ID = G.config()["logo_asset_id"]  # logo caricato su Canva (vedi config)
FM, META = [], {}


def font(sz):
    return ImageFont.truetype(FONT, int(sz))


def wrap(text, sz, maxw):
    f, out = font(sz), []
    for para in text.split("\n"):
        cur = ""
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if f.getlength(t) <= maxw or not cur:
                cur = t
            else:
                out.append(cur); cur = w
        out.append(cur)
    return out


def measure(text, sz, maxw, lh=LH):
    lines = wrap(text, sz, maxw)
    return lines, max(font(sz).getlength(l) for l in lines), len(lines) * sz * lh


def shape(page, l, t, w, h, color, rounding=0, stroke=0):
    o = {"type": "insert_shape", "page_id": page, "left": round(l), "top": round(t), "width": round(w), "height": round(h),
         "path": RECT, "view_box_width": 100, "view_box_height": 100, "color": color}
    if rounding: o["corner_rounding"] = rounding
    if stroke: o.update(stroke_color=BLK, stroke_weight=stroke)
    return o


def text(page, s, l, t, w, sz, color=BLK, align=None, lh=LH):
    FM.append({"text": s, "fmt": {"font_size": int(sz), "font_weight": "bold", "color": color, "line_height": lh}})
    return [{"type": "add_text", "page_id": page, "text": s, "left": round(l), "top": round(t), "width": round(w),
             "_h": len(wrap(s, sz, w - 6)) * sz * lh}]


def logo(page, small=False):
    h = 170 if small else 220
    w = h * 485 / 466
    return {"type": "insert_fill", "page_id": page, "asset_type": "image", "asset_id": LOGO_ID, "alt_text": "Il voto è tuo",
            "left": round((W - w) / 2), "top": 36 if small else 54, "width": round(w), "height": h}


def boxed_text(page, s, left, top, width, sz, fill, shadow=True, rounding=38, align_center=False):
    """Box con testo: bordo equidistante dal testo. Ritorna (ops, altezza_totale)."""
    lines, _, th = measure(s, sz, width - 2 * PAD)
    bh = th + 2 * PAD
    ops = []
    if shadow:
        ops.append(shape(page, left + 16, top + 16, width, bh, BLK, rounding))
    ops.append(shape(page, left, top, width, bh, fill, rounding, 6))
    ops += text(page, s, left + PAD, top + PAD, width - 2 * PAD + 6, sz)
    return ops, bh


def chip(page, s, left, top, sz=46):
    f = font(sz); w = f.getlength(s); p = 22
    h = sz * LH + 2 * 14
    return [shape(page, left, top, w + 2 * p + 8, h, YEL), *text(page, s, left + p, top + 14, w + 24, sz)], h


def build_slide(n, sl, total_pages_placeholder, page):
    """Ritorna (ops grezze, colore_sfondo). ops grezze: dict | ("fmt", ...) dopo ogni add_text."""
    FM.clear(); META.clear(); META["photo"] = None
    kind, lay = sl["kind"], sl.get("layout", "plain")
    lines, label = sl["lines"], sl.get("label", "")
    bg = "#FFFFFF"
    ops = []
    if kind == "cover":
        photo = G.find_photo(n, sl["n"])
        META["photo"] = {"file": str(photo), "mode": "full"} if photo else None
        if not photo:
            bg = YEL
        ops.append(logo(page, small=True))
        # titoli dal basso verso l'alto
        blocks = []
        for i, l in enumerate(lines[:2]):
            fill = "#FFFFFF" if i == 0 else YEL
            lines_, mw, th = measure(l, 60, 800 - 2 * PAD)
            blocks.append((l, fill, mw + 2 * PAD, th + 2 * PAD, lines_))
        y = 1190 - sum(b[3] for b in blocks) - 12 * (len(blocks) - 1)
        for l, fill, bw, bh, _ in blocks:
            left = (W - bw) / 2
            ops.append(shape(page, left, y, bw, bh, fill))
            ops += text(page, l, left + PAD, y + PAD, bw - 2 * PAD + 14, 60)
            y += bh + 12
        return ops, bg
    if kind == "closing":
        bg = YEL
        ops.append(logo(page))
        big = lines[0].upper()
        _, _, bh = measure(big, 70, 912)
        ops += text(page, big, M, 340, 912, 70, lh=1.1)
        sub = "\n".join(l for l in lines[1:] if not l.startswith("Le nostre") and not l.startswith("Le altre"))
        y = 340 + len(wrap(big, 70, 912)) * 70 * 1.1 + 40
        if sub:
            ops += text(page, sub, M, y, 912, 42)
        btn = next((l for l in lines if re.match(r"Le (nostre|altre) proposte", l)), None)
        if btn:
            btn = btn.replace("→", "").strip() + "  →"
            ls, _, th = measure(btn, 44, 912 - 2 * PAD)
            bh = th + 2 * PAD
            top = 1150 - bh
            ops.append(shape(page, M, top, 912, bh, BLK, 24))
            ops += text(page, btn, M + PAD, top + PAD, 912 - 2 * PAD + 6, 44, color="#FFFFFF")
        return ops, bg

    # ---- content
    y = 330
    photo = G.find_photo(n, sl["n"])
    if lay in ("box_w", "cards_w") or re.search(r"propost", label, re.I):
        bg = YEL
    ops.append(logo(page, small=bool(photo)))
    if photo:
        META["photo"] = {"file": str(photo), "mode": "bottom"}
        y = 235
    if label:
        c, ch = chip(page, label, M, y)
        ops += c; y += ch + 36
    body = "\n\n".join(l[2:] if l.startswith("* ") else l for l in lines)
    if lay in ("box_y", "box_w"):
        o, bh = boxed_text(page, body, M, y, 880, 52, YEL if lay == "box_y" else "#FFFFFF")
        ops += o
    elif lay == "strip":
        ls, _, th = measure(body, 54, 912 - 2 * 0)
        bh = th + 2 * PAD
        ops.append(shape(page, 0, y, W, bh, YEL))
        ops += text(page, body, M, y + PAD, 912 + 6, 54)
    elif lay in ("cards_y", "cards_w"):
        intro = "\n".join(lines)
        ls, _, th = measure(intro, 44, 912)
        ops += text(page, intro, M, y, 912, 44)
        y += th + 40
        cw = (912 - 40) / 2 - 8
        for i, c in enumerate(sl["data"]):
            left = M + i * (cw + 40)
            big_h, unit, sub = 130, c.get("unit", "").upper(), c.get("sub", "")
            _, _, uh = measure(unit, 36, cw - 2 * PAD, 1.1)
            _, _, sh = measure(sub, 28, cw - 2 * PAD, 1.15) if sub else (0, 0, 0)
            ch_ = PAD + big_h + 8 + uh + (8 + sh if sub else 0) + PAD
            fill = "#FFFFFF" if lay == "cards_w" else YEL
            ops.append(shape(page, left + 14, y + 14, cw, ch_, BLK, 30))
            ops.append(shape(page, left, y, cw, ch_, fill, 30, 6))
            ops += text(page, c["big"], left + PAD, y + PAD - 14, cw - 2 * PAD + 10, 120, lh=1.0)
            ops += text(page, unit, left + PAD, y + PAD + 110, cw - 2 * PAD + 10, 36, lh=1.1)
            if sub:
                ops += text(page, sub, left + PAD, y + PAD + 110 + uh + 8, cw - 2 * PAD + 10, 28, lh=1.15)
    else:  # plain
        ops += text(page, body, M, y, 912, 54)
    # centra verticalmente il blocco nello spazio sotto il logo (300..1170)
    if kind == "content":
        els = [o for o in ops if o["type"] != "insert_fill"]
        top = min(o["top"] for o in els)
        bot = max(o["top"] + (o.get("_h") or o.get("height", 0)) for o in els)
        avail_top, avail_bot = (560, 1180) if META.get("photo") else (310, 1170)
        if META.get("photo"):
            avail_top, avail_bot = 235, 700
        dy = round(((avail_top + avail_bot) - (top + bot)) / 2)
        dy = max(dy, avail_top - top)
        for o in els:
            o["top"] = o["top"] + dy
    return ops, bg


def finalize(ops):
    """Sostituisce ("fmt",...) con format_text (serve il locator reale: lo si risolve dopo l'inserimento)."""
    out = []
    for o in ops:
        out.append(o)
    return out


def main(n):
    data = G.load_all()
    slides = G.auto_layouts(n, data[n]["slides"])
    res = []
    for sl in slides:
        ops, bg = build_slide(n, sl, 0, "PAGE")
        res.append({"n": sl["n"], "kind": sl["kind"], "layout": sl.get("layout"), "bg": bg, "photo": META["photo"], "ops": ops, "formats": list(FM)})
    out = G.ROOT / "canva"
    out.mkdir(exist_ok=True)
    for r in res:
        for o in r["ops"]:
            o.pop("_h", None)
    (out / f"ops-{n:02d}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    for r in res:
        print(r["n"], r["kind"], r["layout"], r["bg"], len(r["ops"]), "ops")


if __name__ == "__main__":
    main(int(sys.argv[1]))
