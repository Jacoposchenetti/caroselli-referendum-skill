#!/usr/bin/env python
"""Piano di montaggio in Canva di un carosello a partire dalle pagine-modello del carosello 01 (vedi config: template_design_id).

    python canva_plan.py N                 # stampa la sequenza di pagine-modello per merge-designs + riepilogo
    python canva_plan.py N ids.json        # stampa, per ogni pagina, le operazioni edit-design (locator risolti)

ids.json: {"pages":[{"id":"PB..","els":["LB..", ...]}, ...]} nell'ordine delle pagine del design (solo pagine mie).
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import generate as G
from canva_ops import measure, wrap, font, PAD, YEL, BLK, M, LH

TPL = {"cover": 1, "cards": 2, "box_y": 3, "strip": 4, "plain": 5, "box_w": 6, "closing": 7}
ROLES = {1: ["photo", "logo", "wrect", "t1", "yrect", "t2"],
         2: ["logo", "intro", "shL", "cardL", "bigL", "unitL", "subL", "shR", "cardR", "bigR", "unitR", "subR"],
         3: ["logo", "chipR", "chipT", "sh", "box", "body"], 6: ["logo", "chipR", "chipT", "sh", "box", "body"],
         4: ["logo", "chipR", "chipT", "strip", "body"], 5: ["logo", "chipR", "chipT", "body"],
         7: ["logo", "big", "btnR", "btnT"]}
_af = G.ROOT / "canva" / "assets.json"
ASSETS = json.loads(_af.read_text("utf-8")) if _af.exists() else {}
CIRCLE = "M50 0A50 50 0 1 1 50 100A50 50 0 1 1 50 0Z"
RECT = "M0 0H100V100H0Z"


def L(role): return "@" + role
def rt(role, text): return {"type": "replace_text", "locator_id": L(role), "text": text}
def ft(role, size, color=None):
    f = {"font_size": int(size)}
    if color: f["color"] = color
    return {"type": "format_text", "locator_id": L(role), "formatting": f}
def pos(role, top, left): return {"type": "position_element", "locator_id": L(role), "top": round(top), "left": round(left)}
def rsz(role, w, h=None):
    o = {"type": "resize_element", "locator_id": L(role), "width": round(w)}
    if h is not None: o["height"] = round(h); o["preserve_aspect_ratio"] = False
    return o
def dele(role): return {"type": "delete_element", "locator_id": L(role)}


def fit(text, default, width, maxh, lh=LH, minsz=34):
    sz = default
    while sz > minsz:
        _, _, th = measure(text, sz, width, lh)
        if th <= maxh: break
        sz -= 2
    return sz, measure(text, sz, width, lh)[2]


def photo_geom(key, box_w, box_h, top_anchor=True):
    """geometria cover: (w,h,left,top) dell'immagine che copre il box (box_w x box_h)"""
    _, w, h = ASSETS[key]
    ar = w / h
    if ar >= box_w / box_h:
        hh = box_h; ww = hh * ar
    else:
        ww = box_w; hh = ww / ar
    return ww, hh, -(ww - box_w) / 2, 0


def slide_plan(n, sl):
    """-> dict(tpl, ops(list con @role), native(dict|None))"""
    kind, lay, label, lines = sl["kind"], sl.get("layout", "plain"), sl.get("label", ""), sl["lines"]
    key = f"{n:02d}/{sl['n']:02d}"
    photo = ASSETS.get(key) if kind != "closing" else None
    if kind == "cover":
        return cover_plan(n, sl, key, photo)
    if kind == "closing":
        return closing_plan(n, sl)
    return content_plan(n, sl, key, photo)


def cover_plan(n, sl, key, photo):
    lines = sl["lines"][:2]
    ops = []
    size = 60
    while True:
        blocks = []
        for l in lines:
            ls, mw, th = measure(l, size, 800 - 2 * PAD)
            blocks.append((l, mw + 2 * PAD, th + 2 * PAD))
        if sum(b[2] for b in blocks) + 12 * (len(blocks) - 1) <= 560 or size <= 40: break
        size -= 2
    if not photo:
        return {"tpl": 7, "native": "cover_nophoto", "blocks": blocks, "size": size, "ops": [dele("big"), dele("btnR"), dele("btnT")]}
    aid, w, h = photo
    ww, hh, l, t = photo_geom(key, 1080, 1350)
    ops += [{"type": "update_fill", "locator_id": L("photo"), "asset_type": "image", "asset_id": aid, "alt_text": "Foto copertina"},
            rsz("photo", 1080, 1350), pos("photo", 0, 0),
            {"type": "crop_media", "locator_id": L("photo"), "left": round(l), "top": 0, "width": round(ww), "height": round(hh)}]
    y = 1190 - sum(b[2] for b in blocks) - 12 * (len(blocks) - 1)
    rr = [("wrect", "t1"), ("yrect", "t2")]
    for (l_, bw, bh), (rect, txt) in zip(blocks, rr):
        left = (1080 - bw) / 2
        ops += [pos(rect, y, left), rsz(rect, bw, bh), rt(txt, l_), ft(txt, size), pos(txt, y + PAD, left + PAD), rsz(txt, bw - 2 * PAD + 14)]
        y += bh + 12
    if len(lines) == 1:
        ops += [dele("yrect"), dele("t2")]
    return {"tpl": 1, "native": None, "ops": ops}


def closing_plan(n, sl):
    lines = sl["lines"]
    big = lines[0].upper()
    btn = next((l for l in lines if re.match(r"Le (nostre|altre) proposte", l)), None)
    sub = [l for l in lines[1:] if l != btn]
    bsz, bh_ = fit(big, 70, 912, 560, lh=1.1, minsz=50)
    ops = [rt("big", big), ft("big", bsz)]
    if btn:
        t = btn.replace("→", "").strip() + "  →"
        _, _, th = measure(t, 44, 830)
        bh = th + 2 * PAD
        top = 1150 - bh
        ops += [rt("btnT", t), pos("btnR", top, 84), rsz("btnR", 912, bh), pos("btnT", top + PAD, 128), rsz("btnT", 830)]
    return {"tpl": 7, "native": "closing_sub" if sub else None, "sub": "\n".join(sub), "sub_top": 340 + bh_ + 40, "ops": ops}


def chip_geom(label):
    sz = 46
    f = font(sz)
    while f.getlength(label) + 52 > 912 and sz > 30:
        sz -= 2; f = font(sz)
    w = f.getlength(label)
    return sz, w + 52, sz * LH + 28, w + 30


def content_plan(n, sl, key, photo):
    kind, lay, label, lines = sl["kind"], sl.get("layout", "plain"), sl.get("label", ""), sl["lines"]
    hp = photo is not None and lay not in ("cards_y", "cards_w", "bars", "list")
    body = "\n\n".join(l[2:] if l.startswith("* ") else l for l in lines)
    top_r, bot_r = (235, 770) if hp else (310, 1170)
    ops = []
    if hp:
        ops += [pos("logo", 36, 451), rsz("logo", 177)]
    chip_h = chip_w = 0
    csz = 46
    if label:
        csz, chip_w, chip_h, chip_tw = chip_geom(label)
    gap = 36 if label else 0
    # ---- cards
    if lay in ("cards_y", "cards_w"):
        data = sl["data"]
        intro = "\n".join(l[2:] if l.startswith("* ") else l for l in lines)
        isz, ih = fit(intro, 44, 912, 330, minsz=30)
        cards = []
        for c in data:
            ul = len(wrap(c.get("unit", "").upper(), 36, 350))
            sub = c.get("sub", "")
            sl_ = len(wrap(sub, 28, 350)) if sub else 0
            sub_off = 154 + ul * 39.6 + 8
            ch_ = sub_off + (sl_ * 32.2 if sub else 0) + 34
            cards.append((ul, sl_, sub_off, ch_))
        chh = max(c[3] for c in cards)
        total = ih + 40 + chh + 14
        y0 = max(top_r, top_r + (bot_r - top_r - total) / 2)
        ops += [rt("intro", intro), ft("intro", isz), pos("intro", y0, 84)]
        cy = y0 + ih + 40
        for side, c, (ul, sl_, so, _) in zip("LR", data, cards):
            left = 84 if side == "L" else 552
            ops += [pos("sh" + side, cy + 14, left + 14), rsz("sh" + side, 428, chh), pos("card" + side, cy, left), rsz("card" + side, 428, chh),
                    rt("big" + side, c["big"]), ft("big" + side, 120 if len(c["big"]) <= 4 else 96), pos("big" + side, cy + 30, left + 44),
                    rt("unit" + side, c.get("unit", "").upper()), pos("unit" + side, cy + 154, left + 44)]
            if c.get("sub"):
                ops += [rt("sub" + side, c["sub"]), pos("sub" + side, cy + so, left + 44)]
            else:
                ops += [dele("sub" + side)]
        return {"tpl": 2, "native": None, "ops": ops}
    # ---- chip + body (box/strip/plain) e base per native list/bars
    default = {"box_y": 52, "box_w": 52, "strip": 54, "plain": 54}.get(lay, 54)
    if lay in ("list", "bars"):
        return native_plan(n, sl, key, label, chip_w, chip_h, csz, chip_tw if label else 0, top_r, bot_r, lines)
    if lay in ("box_y", "box_w"):
        width = 798 + 6
    elif lay == "strip":
        width = 918
    else:
        width = 912
    avail = bot_r - top_r - (chip_h + gap) - (2 * PAD + 16 if lay.startswith("box") else (2 * PAD if lay == "strip" else 0))
    sz, th = fit(body, default, width - 6 if lay.startswith("box") else width, avail)
    blk = (2 * PAD + th + 16) if lay.startswith("box") else (2 * PAD + th if lay == "strip" else th)
    total = chip_h + gap + blk
    y0 = max(top_r, top_r + (bot_r - top_r - total) / 2)
    if label:
        ops += [pos("chipR", y0, 84), rsz("chipR", chip_w, chip_h), rt("chipT", label)]
        if csz != 46: ops.append(ft("chipT", csz))
        ops += [pos("chipT", y0 + 14, 106), rsz("chipT", chip_tw)]
    by = y0 + chip_h + gap
    tpl = TPL[lay]
    if lay.startswith("box"):
        bh = th + 2 * PAD
        ops += [pos("sh", by + 16, 100), rsz("sh", 880, bh), pos("box", by, 84), rsz("box", 880, bh), rt("body", body)]
        if sz != 52: ops.append(ft("body", sz))
        ops += [pos("body", by + PAD, 128), rsz("body", 798)]
    elif lay == "strip":
        bh = th + 2 * PAD
        ops += [pos("strip", by, 0), rsz("strip", 1080, bh), rt("body", body)]
        if sz != 54: ops.append(ft("body", sz))
        ops += [pos("body", by + PAD, 84), rsz("body", 918)]
    else:
        ops += [rt("body", body)]
        if sz != 54: ops.append(ft("body", sz))
        ops += [pos("body", by, 84), rsz("body", 912)]
    if hp:
        aid, w, h = photo
        ph = 1350 - 783
        ww, hh, l, _ = photo_geom(key, 1080, ph)
        ops.append({"type": "insert_fill", "page_id": "@page", "asset_type": "image", "asset_id": aid, "alt_text": "Foto", "left": round(l), "top": 783, "width": round(ww), "height": round(hh)})
    return {"tpl": tpl, "native": None, "ops": ops}


def native_plan(n, sl, key, label, chip_w, chip_h, csz, chip_tw, top_r, bot_r, lines):
    lay = sl["layout"]
    gap = 36 if label else 0
    base = []
    if label:
        pass  # il chip resta sul modello "plain"; posizioni calcolate dopo
    if lay == "list":
        items = [l[2:] if l.startswith("* ") else l for l in lines]
        intro = ""
        if len(items) >= 3 and items[0].rstrip().endswith(":"):
            intro, items = items[0], items[1:]
        if len(items) < 3 and not intro and not any(l.startswith("* ") for l in lines):
            items = [x.strip() for x in re.split(r"(?<=[.;!?])\s+", " ".join(items)) if x.strip()]
        ih = measure(intro, 46, 912)[2] + 30 if intro else 0
        avail = bot_r - top_r - chip_h - gap - ih
        sz = 46
        while True:
            rows = [max(64, measure(t, sz, 790)[2]) for t in items]
            tot = sum(rows) + 34 * (len(rows) - 1)
            if tot <= avail or sz <= 32: break
            sz -= 2
        total = chip_h + gap + ih + tot
        y0 = max(top_r, top_r + (bot_r - top_r - total) / 2)
        return {"tpl": 5, "native": "list", "intro": intro, "ih": ih, "items": items, "rows": rows, "sz": sz, "y0": y0, "chip": (chip_w, chip_h, csz, chip_tw), "label": label, "ops": []}
    # bars
    data = sl["data"]
    intro = "\n".join(l[2:] if l.startswith("* ") else l for l in lines)
    isz, ih = fit(intro, 44, 912, 300, minsz=30)
    total = chip_h + gap + ih + 40 + len(data) * 90
    y0 = max(top_r, top_r + (bot_r - top_r - total) / 2)
    return {"tpl": 5, "native": "bars", "data": data, "intro": intro, "isz": isz, "ih": ih, "y0": y0, "chip": (chip_w, chip_h, csz, chip_tw), "label": label, "ops": []}


def build(n):
    data = G.load_all()
    slides = G.auto_layouts(n, data[n]["slides"])
    return [(sl, slide_plan(n, sl)) for sl in slides]


def sequence(n):
    plans = build(n)
    return [p["tpl"] for _, p in plans] + [8, 9]


def resolve(ops, roles, ids, page_id):
    m = {r: f"{page_id}-{e}" for r, e in zip(roles, ids)}
    out = json.loads(json.dumps(ops))
    for o in out:
        loc = o.get("locator_id")
        if loc and loc.startswith("@"):
            o["locator_id"] = m[loc[1:]]
        if o.get("page_id") == "@page":
            o["page_id"] = page_id
    return out


def native_ops(p, pg, els):
    """ops di chiamata 1 per le pagine native (list/bars) su modello plain: els = [logo, chipR, chipT, body]"""
    m = {r: f"{pg}-{e}" for r, e in zip(["logo", "chipR", "chipT", "body"], els)}
    cw, ch, csz, ctw = p["chip"]
    y0 = p["y0"]
    ops = []
    if p["label"]:
        ops += [{"type": "position_element", "locator_id": m["chipR"], "top": round(y0), "left": 84},
                {"type": "resize_element", "locator_id": m["chipR"], "width": round(cw), "height": round(ch), "preserve_aspect_ratio": False},
                {"type": "replace_text", "locator_id": m["chipT"], "text": p["label"]}]
        if csz != 46: ops.append({"type": "format_text", "locator_id": m["chipT"], "formatting": {"font_size": csz}})
        ops += [{"type": "position_element", "locator_id": m["chipT"], "top": round(y0 + 14), "left": 106},
                {"type": "resize_element", "locator_id": m["chipT"], "width": round(ctw)}]
    y = y0 + (ch + 36 if p["label"] else 0)
    txt = lambda t, l, tp, w: {"type": "add_text", "page_id": pg, "text": t, "left": round(l), "top": round(tp), "width": round(w)}
    if p["native"] == "list":
        if p["intro"]:
            ops += [{"type": "replace_text", "locator_id": m["body"], "text": p["intro"]},
                    {"type": "format_text", "locator_id": m["body"], "formatting": {"font_size": 46}},
                    {"type": "position_element", "locator_id": m["body"], "top": round(y), "left": 84},
                    {"type": "resize_element", "locator_id": m["body"], "width": 912}]
            y += p["ih"]
        else:
            ops.append({"type": "delete_element", "locator_id": m["body"]})
        for i, (t, r) in enumerate(zip(p["items"], p["rows"]), 1):
            ops += [{"type": "insert_shape", "page_id": pg, "left": 84, "top": round(y), "width": 64, "height": 64, "path": CIRCLE, "view_box_width": 100,
                     "view_box_height": 100, "color": YEL, "stroke_color": BLK, "stroke_weight": 5},
                    txt(str(i), 84, y + 10, 64), txt(t, 176, y, 790)]
            y += r + 34
    else:  # bars
        ops += [{"type": "replace_text", "locator_id": m["body"], "text": p["intro"]},
                {"type": "format_text", "locator_id": m["body"], "formatting": {"font_size": p["isz"]}},
                {"type": "position_element", "locator_id": m["body"], "top": round(y), "left": 84},
                {"type": "resize_element", "locator_id": m["body"], "width": 912}]
        y += p["ih"] + 40
        mx = max(r["v"] for r in p["data"])
        for r in p["data"]:
            bw = max(r["v"] / mx * 470, 14)
            shp = {"type": "insert_shape", "page_id": pg, "left": 410, "top": round(y), "width": round(bw), "height": 56, "path": RECT, "view_box_width": 100,
                   "view_box_height": 100, "color": YEL if r.get("hi") else BLK}
            if r.get("hi"): shp.update(stroke_color=BLK, stroke_weight=5)
            ops += [txt(r["l"], 84, y + 4, 310), shp, txt(str(r.get("show", r["v"])), 410 + bw + 18, y + 2, 160)]
            y += 90
    return ops


if __name__ == "__main__":
    n = int(sys.argv[1])
    plans = build(n)
    if len(sys.argv) == 2:
        print("merge pages (da %s):" % G.config()["template_design_id"], [p["tpl"] for _, p in plans], "+ [8, 9]")
        for sl, p in plans:
            print(sl["n"], sl["kind"], sl.get("layout"), "->", p["tpl"], p["native"] or "", len(p["ops"]), "ops")
    else:
        ids = json.loads(Path(sys.argv[2]).read_text("utf-8"))["pages"]
        for (sl, p), pg in zip(plans, ids):
            roles = ROLES[p["tpl"]]
            ops = resolve(p["ops"], roles, pg["els"], pg["id"])
            if p["native"] in ("list", "bars"):
                ops = native_ops(p, pg["id"], pg["els"])
            print(f"=== slide {sl['n']} page {pg['id']} native={p['native']}")
            print(json.dumps(ops, separators=(",", ":")))
