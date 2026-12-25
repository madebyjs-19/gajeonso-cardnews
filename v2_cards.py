"""하마준수 카드 디자인 V2 'Navy Blueprint' (deck.json 에 "design": "v2").

큰 제목·넓은 여백·얇은 구분선. 상자·크롭 마크·콘센트 심볼은 쓰지 않는다.
글꼴: 한글 Noto Sans KR, 부제 Noto Serif KR, 영문·숫자 Manrope. 카드 유형(type)과 항목은 design "lab" 과 같다.
표지 로고는 이 파일이 직접 넣으므로 stamp_logo.py 를 쓰지 않는다.
"""
import itertools, os, re, urllib.request
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.environ.get("GAJEONSO_FONT_DIR", os.path.join(HERE, "fonts"))
LOGO = os.path.join(HERE, "hamajunsu_logo.png")
ART_DIR = os.path.join(HERE, "assets", "blueprints_v2")
QR_URL = "http://pf.kakao.com/_sxbyeX/chat"
W, H, S = 1080, 1350, 2
L, R = 84, 996           # 좌우 여백 84px
CW = R - L
FOOT = 1172              # 내용 카드 하단 구분선


def _hex(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def _mix(a, b, t): return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


NAVY, ICE, ROYAL, ORANGE = _hex("1A294B"), _hex("DDE8F7"), _hex("264A79"), _hex("FF8A3D")
WHITE, SLATE, HAIR = _hex("FDFFFF"), _hex("68798C"), _hex("CBD9E6")
NOTE = _hex("53647A")    # 작은 글씨용으로 조금 진하게 한 Muted Slate
BG = {"navy": NAVY, "ice": ICE, "white": WHITE, "orange": ORANGE, "blue": ROYAL}
T = {
    "ice":    dict(title=NAVY, sub=NAVY, label=ROYAL, note=NOTE, rule=NAVY, hair=_mix(ICE, ROYAL, .28), grid=_mix(ICE, ROYAL, .075), num=NAVY, pop=ORANGE, art="light"),
    "white":  dict(title=NAVY, sub=NAVY, label=ROYAL, note=NOTE, rule=NAVY, hair=HAIR, grid=None, num=NAVY, pop=ORANGE, art="light"),
    "navy":   dict(title=WHITE, sub=ICE, label=ICE, note=_mix(NAVY, ICE, .7), rule=_mix(NAVY, ICE, .4), hair=_mix(NAVY, ICE, .25), grid=_mix(NAVY, ICE, .06), num=WHITE, pop=ORANGE, art="dark"),
    "blue":   dict(title=WHITE, sub=ICE, label=ICE, note=_mix(ROYAL, ICE, .8), rule=_mix(ROYAL, ICE, .5), hair=_mix(ROYAL, ICE, .3), grid=None, num=WHITE, pop=ORANGE, art="dark"),
    "orange": dict(title=NAVY, sub=NAVY, label=NAVY, note=NAVY, rule=NAVY, hair=_mix(ORANGE, NAVY, .35), grid=None, num=NAVY, pop=WHITE, art="orange"),
}
CONTENT_BG = {"table": "ice", "compare": "ice", "contact": "ice"}
LABEL = {"formula": "FORMULA", "table": "SPEC SHEET", "checklist": "CHECKLIST", "compare": "COMPARE", "steps": "PROCESS",
         "contact": "CONTACT", "review": "REVIEW", "deal": "DEAL", "product": "PRODUCT", "poster": "NOTICE", "cover": "NOTE", "product_cover": "NOTE"}
KIND_TAG = {"stick_vacuum": "VACUUM", "robot_vacuum": "ROBOT", "fridge": "FRIDGE", "kimchi_fridge": "KIMCHI", "washer_drum": "WASHER",
            "washer_top": "WASHER", "dryer": "DRYER", "tv": "TV", "aircon": "AIRCON", "stand_aircon": "AIRCON", "air_purifier": "AIR",
            "microwave": "MICROWAVE", "dishwasher": "DISHWASHER", "styler": "CLOTHCARE", "water_purifier": "WATER", "induction": "COOKTOP"}
LANDSCAPE = {"robot_vacuum", "tv", "aircon", "microwave", "induction"}
ILLUST_NOTE = "※ 이해를 돕기 위한 일러스트입니다"

# ---------- 글꼴 ----------
_GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {"sans": ("NotoSansKR.ttf", _GF + "notosanskr/NotoSansKR%5Bwght%5D.ttf", 5_000_000),
         "serif": ("NotoSerifKR.ttf", _GF + "notoserifkr/NotoSerifKR%5Bwght%5D.ttf", 10_000_000),
         "latin": ("Manrope.ttf", _GF + "manrope/Manrope%5Bwght%5D.ttf", 100_000)}


def ensure_fonts():
    """글꼴이 없으면 내려받는다. 하나라도 실패하면 다른 글꼴로 대충 만들지 않고 멈춘다."""
    os.makedirs(FONT_DIR, exist_ok=True)
    for name, url, size in FONTS.values():
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p) and os.path.getsize(p) > size:
            continue
        for i in range(3):
            try:
                urllib.request.urlretrieve(url, p + ".part"); os.replace(p + ".part", p); break
            except Exception as e:
                if i == 2:
                    raise RuntimeError(f"V2_FONT_ERROR: {name} 내려받기 실패 - {e}")


@lru_cache(maxsize=None)
def font(fam, wt, px):
    f = ImageFont.truetype(os.path.join(FONT_DIR, FONTS[fam][0]), round(px * S), layout_engine=ImageFont.Layout.BASIC)
    f.set_variation_by_axes([min(wt, 800) if fam == "latin" else wt])
    return f


class St:
    """글자 모양: 크기·굵기·자간. 한글은 Noto, 영문·숫자는 Manrope(명조는 전부 Noto Serif)."""
    def __init__(self, px, wt=500, track=-0.02, serif=False):
        self.px, self.wt, self.track, self.serif = px, wt, track, serif

    def f(self, ch):
        if self.serif: return font("serif", self.wt, self.px)
        if ord(ch) < 0x250: return font("latin", 800 if self.wt >= 700 else self.wt, self.px)
        return font("sans", self.wt, self.px)

    def adv(self, ch): return _adv(self.f(ch), ch) / S + self.track * self.px
    def w(self, s): return sum(self.adv(c) for c in s) - (self.track * self.px if s else 0)


@lru_cache(maxsize=None)
def _adv(f, ch): return f.getlength(ch)


# ---------- 줄바꿈: 어절 단위, 줄 길이가 고르게, 쉼표 뒤를 우선 ----------
def _tokens(s):
    out = []
    for word in re.sub(r" ([·→~\-]) ", "\u00a0\\1 ", s).split(" "):  # 가운뎃점은 앞 어절에 붙인다(줄 첫머리에 오지 않게)
        word = word.replace("\u00a0", " ")
        parts = [p for p in re.split(r"(?<=[·+/])(?=[가-힣A-Za-z0-9])", word) if p] or [""]
        for i, p in enumerate(parts):
            out.append((p, i == 0))  # (글자, 앞에 띄어쓰기)
    return out


def _join(tk): return "".join((" " if sp and i else "") + t for i, (t, sp) in enumerate(tk))


def _wrap1(s, st, mw):
    if st.w(s) <= mw: return [s]
    tk = []
    for t, sp in _tokens(s):  # 한 어절이 칸보다 길면 글자 단위로 자른다
        while st.w(t) > mw and len(t) > 1:
            n = len(t)
            while n > 1 and st.w(t[:n]) > mw: n -= 1
            tk.append((t[:n], sp)); t, sp = t[n:], False
        tk.append((t, sp))
    lines, cur = [], []
    for t in tk:
        if cur and st.w(_join(cur + [t])) > mw: lines.append(cur); cur = [t]
        else: cur.append(t)
    lines.append(cur); n = len(lines)
    if n > 5 or len(tk) > 18: return [_join(x) for x in lines]
    best = None
    for cut in itertools.combinations(range(1, len(tk)), n - 1):
        b = (0,) + cut + (len(tk),)
        ls = [_join(tk[b[i]:b[i + 1]]) for i in range(n)]
        ws = [st.w(x) for x in ls]
        if max(ws) > mw: continue
        cost = sum((max(ws) - x) ** 2 for x in ws) / max(ws) ** 2
        for i, c in enumerate(cut):
            if not tk[c][1]: cost += .35
            elif ls[i][-1] in ",.?!:·": cost -= .3
            if _join(tk[:c]).count("'") % 2: cost += .5  # 따옴표 안에서는 끊지 않는다
            if tk[c][0] in ("줄", "수", "것", "곳", "때", "등", "번"): cost += .5
            if tk[c - 1][0] in ("우리", "안", "못", "더", "꼭"): cost += .4
            if re.fullmatch(r"vs|약|최대|최소|총|월|연", tk[c - 1][0]): cost += .3
            if re.match(r"\d", tk[c - 1][0]) and tk[c][0][:1] in "원만개년일월시분회장": cost += .5
        if best is None or cost < best[0]: best = (cost, ls)
    return best[1] if best else [_join(x) for x in lines]


def wrap(s, st, mw): return [x for p in str(s).split("\n") for x in _wrap1(p.strip(), st, mw)]


def title_check(s, where):
    """제목이 조사·서술어가 있는 문장인지 거칠게 본다(ROUTINE_PROMPT.md [제목 문장 규칙])."""
    s = " ".join(str(s).split()); why = []
    if re.search(r"(^|\s)vs\.?(\s|$)", s, re.I): why.append('"vs" 는 "와/과, (이)랑"으로 풀어 쓰세요')
    if not re.search(r"(까|요|다|죠|나|가)[?.!]?$", s): why.append("문장으로 끝나지 않습니다")
    if len(re.sub(r"\W", "", s)) < 11: why.append("너무 짧습니다. 무엇의 무엇이 궁금한지 드러내세요")
    if why: print(f"TITLE_CHECK {where}: {' / '.join(why)} - {s}")
    return not why


def fit(s, mw, max_lines, sizes, wt=700, track=-0.045, max_h=None, lh=1.2, serif=False):
    """줄 수·높이 안에 드는 가장 큰 크기. 문구에 줄바꿈이 있고 84px 이상으로 그 줄 수가 지켜지면 그대로 둔다."""
    sizes = list(sizes); want = str(s).count("\n") + 1
    if 1 < want < max_lines:
        for px in (x for x in sizes if x >= 84):
            st = St(px, wt, track, serif); ls = wrap(s, st, mw)
            if len(ls) == want and (max_h is None or len(ls) * px * lh <= max_h): return st, ls
    for px in sizes:
        st = St(px, wt, track, serif); ls = wrap(s, st, mw)
        if len(ls) <= max_lines and (max_h is None or len(ls) * px * lh <= max_h): break
    else: print(f"V2_OVERFLOW: 글이 자리보다 깁니다. 줄이세요 - {s[:30]}")
    return st, ls


# ---------- 캔버스 ----------
class Card:
    def __init__(self, bg, w=W, h=H, clear=False):
        """w·h: 릴스는 1080x1920. clear=True 면 투명 바탕(영상 위에 얹는 자막·QR 패널)."""
        self.bg, self.t, self.w, self.h = bg, T[bg], w, h
        self.img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)) if clear else Image.new("RGB", (w * S, h * S), BG[bg])
        self.d = ImageDraw.Draw(self.img)
        self.illust = False

    def grid(self):
        if self.t["grid"]:
            for p in range(L - 2, self.w, 84): self.rect(p, 0, p + 2, self.h, self.t["grid"])
            for p in range(L - 2, self.h, 84): self.rect(0, p, self.w, p + 2, self.t["grid"])

    def rect(self, x1, y1, x2, y2, col): self.d.rectangle((round(x1 * S), round(y1 * S), round(x2 * S) - 1, round(y2 * S) - 1), fill=col)
    def rule(self, y, col=None, w=2, x1=L, x2=R): self.rect(x1, y, x2, y + w, col or self.t["rule"])
    def circle(self, cx, cy, r, col): self.d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=col)

    def text(self, x, base, s, st, col, a="l"):
        """기준선(base) 위에 한 줄. a: l 왼쪽 / r 오른쪽 / c 가운데"""
        if a != "l": x -= st.w(s) / (1 if a == "r" else 2)
        for ch in s:
            self.d.text((x * S, base * S), ch, font=st.f(ch), fill=col, anchor="ls"); x += st.adv(ch)
        return x

    def lines(self, x, y, ls, st, col, lh=1.3, a="l", vs=None):
        """y 는 글 상자 위쪽. 다음 y 를 돌려준다."""
        h = st.px * lh
        for ln in ls:
            b = y + h / 2 + st.px * .36
            if vs and re.search(r"(^| )vs( |$)", ln):
                xx = x
                for part in re.split(r"(\bvs\b)", ln): xx = self.text(xx, b, part, st, vs if part == "vs" else col)
            else: self.text(x, b, ln, st, col, a)
            y += h
        return y

    def paste(self, im, x, y): self.img.paste(im, (round(x * S), round(y * S)), im if im.mode == "RGBA" else None)

    def out(self): return self.img.resize((self.w, self.h), Image.LANCZOS)

    def save(self, base):
        o = self.img.resize((W, H), Image.LANCZOS); o.save(base + ".png"); o.save(base + ".jpg", quality=95, subsampling=0)


def qr_img(px):
    import qrcode  # Actions(릴스 합성)에는 없으므로 카드의 QR 을 그릴 때만 부른다
    q = qrcode.QRCode(border=0, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M); q.add_data(QR_URL); q.make(fit=True)
    m = q.make_image(fill_color="black", back_color="white").convert("RGB"); pad = round(px * .09)
    out = Image.new("RGB", (px * S, px * S), "white"); n = (px - 2 * pad) * S
    out.paste(m.resize((n, n), Image.NEAREST), (pad * S, pad * S)); return out


@lru_cache(maxsize=None)
def logo_img(h, face=False):
    """로고 원본에서 흰 바탕만 투명하게(모양·비율 그대로)."""
    g = Image.open(LOGO).convert("L"); n = g.width / 700
    g = g.crop(tuple(round(v * n) for v in ((179, 74, 521, 503) if face else (170, 72, 530, 668))))
    im = Image.new("RGBA", g.size, NAVY + (0,)); im.putalpha(g.point(lambda v: max(0, min(255, round((245 - v) * 255 / 185)))))
    return im.resize((round(im.width * h * S / im.height), h * S), Image.LANCZOS)


def cover_logo(c):
    if c.bg in ("navy", "blue"):  # 어두운 배경: 반전하지 않고 밝은 배지 위에
        lg = logo_img(166); w = lg.width / S + 44
        c.d.rounded_rectangle(((R - w) * S, 52 * S, R * S, 252 * S), radius=24 * S, fill=ICE); c.paste(lg, R - w + 22, 69)
    else:
        lg = logo_img(200); c.paste(lg, R - lg.width / S, 54)


# ---------- 제품 그림 ----------
def kind_of(v):
    if isinstance(v, str) and v.startswith("illust:"):
        k = v.split(":", 1)[1]; k = {"washer": "washer_drum"}.get(k, k)
        return k if os.path.exists(os.path.join(ART_DIR, f"{k}_light.png")) else "generic"


def is_land(v):
    k = kind_of(v)
    if k: return k in LANDSCAPE
    with Image.open(v) as im: return im.width / im.height > 1.25


def visual(c, v, box, full=False):
    """도면 또는 제품 컷을 box 안 바닥에 맞춰 넣는다."""
    x1, y1, x2, y2 = box; k = kind_of(v)
    if k:
        c.illust = True
        im = Image.open(os.path.join(ART_DIR, f"{k}_{c.t['art']}.png")).convert("RGBA")
        if not full: im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
        z = min((x2 - x1) * S / im.width, (y2 - y1) * S / im.height)
        im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS)
        c.paste(im, x1 + ((x2 - x1) - im.width / S) / 2, y2 - im.height / S); return
    im = Image.open(v).convert("RGBA"); bb = im.getchannel("A").getbbox(); im = im.crop(bb) if bb else im
    fy = y2 - 14; col = c.t["label"]
    z = min((x2 - x1 - 56) / im.width, (fy - y1) / im.height, 1.8); w, h = im.width * z, im.height * z
    x = x1 + 40 + (x2 - x1 - 40 - w) / 2
    c.paste(im.resize((round(w * S), round(h * S)), Image.LANCZOS), x, fy - h)
    c.rect(x1, fy, x2, fy + 2, col); vx = x - 22
    for hx in range(int(x1) + 16, int(x2), 28): c.d.line((hx * S, fy * S, (hx - 10) * S, (fy + 12) * S), fill=col, width=2 * S)
    c.rect(vx - 1, fy - h, vx + 1, fy, col); c.rect(vx - 9, fy - h, vx + 9, fy - h + 2, col)


# ---------- 공통 틀 ----------
HD = St(30, 700, -.01); HDL = St(30, 500, -.01); PG = St(26, 700, 0); SM = St(23, 400, -.01)


def head(c, left, right="", y=112, right_b=False):
    c.text(L, y, left, HD, c.t["title"])
    if right: c.text(R, y, right, HD if right_b else HDL, c.t["label"], "r")
    c.rule(148)


def foot(c, n, total, src=None, qr=True):
    c.rule(FOOT)
    if qr:
        c.paste(qr_img(116), R - 116, 1192)
        c.text(R - 136, 1240, "CONSULT", St(22, 700, 0), c.t["label"], "r"); c.text(R - 136, 1276, "상담문의 · 하마준수", St(25, 700, -.02), c.t["title"], "r")
    if src:
        ls = wrap(src, SM, 540 if qr else CW)
        if len(ls) > 2: print(f"V2_OVERFLOW: 출처·주석은 2줄까지 들어갑니다. 줄이세요 - {src[:30]}")
        c.lines(L, 1188, ls[:2], SM, c.t["note"], 1.42)
    c.text(L, 1296, f"{n:02d}/{total:02d}", PG, c.t["title"])


def cover_head(c, spec, ctx, tag):
    x = c.text(L, 126, "하마준수 LAB", HD, c.t["title"])
    c.text(x + 14, 126, f"·  FILE {ctx['run']}  ·  {tag}", HDL, c.t["label"]); cover_logo(c)


def cover_foot(c, ctx):
    c.rule(1212); c.text(L, 1264, f"01/{ctx['total']:02d}", PG, c.t["title"]); c.text(R, 1264, "SWIPE →", PG, c.t["title"], "r")
    if c.illust: c.text(W / 2, 1262, ILLUST_NOTE, St(22, 400, -.01), c.t["note"], "c")


def cover(c, spec, n, ctx):
    """표지: 도면(위 또는 오른쪽) + 아래에 맞춘 태그·큰 제목·명조 부제."""
    vis = list(spec.get("visuals") or ([spec["image"]] if spec.get("image") else []))[:2]
    kinds = [k for k in map(kind_of, vis) if k]
    tag = spec.get("file_tag") or (KIND_TAG.get(kinds[0], "REPORT") if kinds else "REPORT")
    land = len(vis) == 1 and is_land(vis[0]); side = bool(vis) and not land
    c.grid(); cover_head(c, spec, ctx, tag)
    if land: visual(c, vis[0], (L, 262, L + 900, 622) if kinds else (L, 280, R, 640), full=bool(kinds))
    elif len(vis) == 1: visual(c, vis[0], (566, 222, R + 4, 1182) if kinds else (580, 330, R, 1176), full=bool(kinds))
    elif vis:
        visual(c, vis[0], (610, 290, R, 660)); visual(c, vis[1], (610, 780, R, 1170))
        c.circle(803, 720, 36, ORANGE if c.bg != "orange" else NAVY)
        c.text(803, 729, spec.get("badge") or "VS", St(26, 700, 0), NAVY if c.bg != "orange" else WHITE, "c")
    cw = 476 if side else CW
    title = re.sub(r"\s+(?:vs\.?|VS\.?)\s+", " vs ", spec.get("title", ""))
    if side: title = title.replace("\n", " ")
    top = 660 if land else 300; subs = St(38 if not side else 34, 500, -.02, True)
    sl = wrap(spec.get("subtitle") or spec.get("label") or "", subs, cw)[:2] if (spec.get("subtitle") or spec.get("label")) else []
    sh = len(sl) * subs.px * 1.4 + (26 if sl else 0); th = 62 if spec.get("tag") else 0
    st, ls = fit(title, cw, 6 if side else 4, range(120 if not vis else (104 if land else 94), 50, -2), max_h=1172 - top - sh - th)
    y = 1172 - sh - th - len(ls) * st.px * 1.2
    if spec.get("tag"):
        ts, tl = fit(spec["tag"], cw, 1, (32, 30, 28, 26, 24), track=-.02); c.lines(L, y, tl, ts, c.t["label"]); y += th
    y = c.lines(L, y, ls, st, c.t["title"], 1.2, vs=c.t["pop"])
    c.lines(L, y + 26, sl, subs, c.t["sub"], 1.4); cover_foot(c, ctx)


def brand_cover(c, spec, n, ctx):
    """브랜드 소개 표지(cover + logo:true): 로고를 크게."""
    lg = logo_img(470); c.paste(lg, (W - lg.width / S) / 2, 150)
    st, ls = fit(spec.get("title", ""), CW, 2, range(96, 50, -2)); y = 720
    if spec.get("tag"): c.lines(W / 2, y, [spec["tag"]], St(32, 700), c.t["label"], a="c"); y += 62
    y = c.lines(W / 2, y, ls, st, c.t["title"], 1.2, "c")
    if spec.get("subtitle"): ss = St(38, 500, -.02, True); c.lines(W / 2, y + 26, wrap(spec["subtitle"], ss, CW)[:2], ss, c.t["sub"], 1.4, "c")
    cover_foot(c, ctx)


# ---------- 내용 카드 본문: b(k, y, dry, ex) → 높이 ----------
def _run(b, top, bottom, rows, cap):
    for k in (1, .94, .88, .82, .76, .7, .64):
        h = b(k, top, True, 0)
        if h <= bottom - top: break
    else: print("V2_OVERFLOW: 내용이 너무 길어 카드에 다 들어가지 않습니다. 문구를 줄이세요")
    b(k, top, False, max(0, min(cap, (bottom - top - h) / max(1, rows))))


def _cell(c, x, y, h, ls, st, col, lh=1.3): c.lines(x, y + (h - len(ls) * st.px * lh) / 2, ls, st, col, lh)


def table(c, spec, top, bottom):
    rows = spec["rows"][:6]
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3)
        for i, (a, v) in enumerate(rows):
            sa, sv = St(29 * k, 500), St(44 * k, 700, -.035); la, lv = wrap(a, sa, 262), wrap(v, sv, CW - 290)
            h = max(len(la) * sa.px, len(lv) * sv.px) * 1.3 + 44 * k + ex
            if not dry:
                if i: c.rule(y, c.t["hair"])
                _cell(c, L, y, h, la, sa, c.t["label"]); _cell(c, L + 290, y, h, lv, sv, c.t["title"])
            y += h
        return y - y0
    _run(b, top, bottom, len(rows), 64)


def compare(c, spec, top, bottom):
    rows = spec["rows"][:5]; ca, cb = spec["cols"][:2]; XA, XB = L + 200, L + 512
    def b(k, y, dry, ex):
        y0 = y
        s1, l1 = fit(ca, XB - XA - 84, 1, range(42, 16, -2), track=-.03); s2, l2 = fit(cb, R - XB, 1, range(42, 16, -2), track=-.03)
        px = min(s1.px, s2.px); sh = St(px, 700, -.03); hh = 124
        if not dry:
            for x, t, nm in ((XA, "A", ca), (XB, "B", cb)):
                c.text(x, y + 38, t, St(24, 700, 0), c.t["label"]); c.lines(x, y + 48, [nm], sh, c.t["title"])
            c.circle(XB - 48, y + 66, 32, c.t["pop"]); c.text(XB - 48, y + 75, "VS", St(25, 700, 0), NAVY, "c"); c.rule(y + hh, w=3)
        y += hh + 3
        for i, r in enumerate(rows):
            r = (list(r) + ["", "", ""])[:3]; sl, sa, sb = St(28 * k, 500), St(35 * k, 500), St(35 * k, 700)
            ll, la, lb = wrap(r[0], sl, 180), wrap(r[1], sa, XB - XA - 24), wrap(r[2], sb, R - XB)
            h = max(len(ll) * sl.px, len(la) * sa.px, len(lb) * sb.px) * 1.3 + 40 * k + ex
            if not dry:
                if i: c.rule(y, c.t["hair"])
                for x, ls, st, col in ((L, ll, sl, c.t["label"]), (XA, la, sa, c.t["title"]), (XB, lb, sb, c.t["title"])): _cell(c, x, y, h, ls, st, col)
            y += h
        return y - y0
    _run(b, top, bottom, len(rows), 48)


def formula(c, spec, top, bottom):
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3)
        y += 44 * k + ex
        if spec.get("kicker"):
            s = St(34 * k, 500); ls = wrap(spec["kicker"], s, CW)
            if not dry: c.lines(L, y, ls, s, c.t["label"], 1.4)
            y += len(ls) * s.px * 1.4 + 6 * k
        s = St(66 * k, 700, -.045); one = s.w(spec["big"]) <= CW
        if one: s, ls = fit(spec["big"], CW, 1, [x * k for x in range(190, 64, -4)], track=-.045)
        else: s, ls = fit(spec["big"], CW, 2, [x * k for x in range(120, 50, -4)], track=-.045)
        if not dry: c.lines(L, y, ls, s, c.t["num"], 1.2)
        y += len(ls) * s.px * 1.2 + 8 * k
        if spec.get("tail"):
            s = St(34 * k, 500); ls = wrap(spec["tail"], s, CW)
            if not dry: c.lines(L, y, ls, s, c.t["title"], 1.45)
            y += len(ls) * s.px * 1.45
        y += 48 * k + ex
        if spec.get("example"):
            s = St(36 * k, 700, -.03); ls = wrap(spec["example"], s, CW - 88); h = len(ls) * s.px * 1.5 + 72 * k
            if not dry: c.rect(L, y, R, y + h, NAVY if c.bg != "navy" else ROYAL); c.lines(L + 44, y + 36 * k, ls, s, WHITE, 1.5)
            y += h
        return y + 20 * k - y0
    _run(b, top, bottom, 2.4, 64)


def _rows(c, items, top, bottom, name, right=0, sub=None, ns=42, last_pop=False, tail=None, cap=60):
    """번호 + 제목(+설명) 줄. 체크리스트·단계·혜택이 함께 쓴다."""
    X = L + 116
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3)
        for i, it in enumerate(items):
            s1, s2 = St(ns * k, 700, -.035), St(29 * k, 400, -.02); mw = R - X - right
            l1 = wrap(name(it), s1, mw); l2 = wrap(sub(it), s2, mw) if sub and sub(it) else []
            th = len(l1) * s1.px * 1.3 + (len(l2) * s2.px * 1.45 + 6 * k if l2 else 0); h = th + 52 * k + ex
            if not dry:
                if i: c.rule(y, c.t["hair"])
                ty = y + (h - th) / 2; pop = last_pop and i == len(items) - 1
                c.lines(L, ty + (s1.px - 50 * k) * .65, [f"{i + 1:02d}"], St(50 * k, 700, -.03), c.t["pop"] if pop else c.t["label"])
                yy = c.lines(X, ty, l1, s1, c.t["title"]); c.lines(X, yy + 6 * k, l2, s2, c.t["note"], 1.45)
                if tail: tail(it, y, h, k)
            y += h
        return y - y0
    _run(b, top, bottom, len(items), cap)


def checklist(c, spec, top, bottom):
    def box(it, y, h, k):
        s = 52 * k; c.d.rectangle(((R - s) * S, (y + h / 2 - s / 2) * S, R * S, (y + h / 2 + s / 2) * S), outline=c.t["title"], width=3 * S)
    _rows(c, spec["items"][:5], top, bottom, lambda i: i, right=96, ns=42, tail=box)


def steps(c, spec, top, bottom):
    _rows(c, [(list(s) + [""])[:2] for s in spec["steps"][:4]], top, bottom, lambda i: i[0], sub=lambda i: i[1], ns=44, last_pop=True)


def contact(c, spec, top, bottom):
    items = [(list(i) + ["", "", ""])[:3] for i in spec["items"][:4]]
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3)
        for i, (nm, sub, num) in enumerate(items):
            sn, _ = fit(num, 430, 1, [x * k for x in range(68, 32, -2)], track=-.03); mw = CW - sn.w(num) - 40
            s1, s2 = St(42 * k, 700, -.03), St(27 * k, 400); l1, l2 = wrap(nm, s1, mw), wrap(sub, s2, mw) if sub else []
            th = len(l1) * s1.px * 1.3 + len(l2) * s2.px * 1.45; h = max(th, sn.px * 1.2) + 56 * k + ex
            if not dry:
                if i: c.rule(y, c.t["hair"])
                yy = c.lines(L, y + (h - th) / 2, l1, s1, c.t["title"]); c.lines(L, yy, l2, s2, c.t["note"], 1.45)
                c.text(R, y + h / 2 + sn.px * .36, num, sn, c.t["title"], "r")
            y += h
        return y - y0
    _run(b, top, bottom, len(items), 64)


def review(c, spec, top, bottom):
    def b(k, y, dry, ex):
        y0 = y
        if spec.get("tag"):
            if not dry: c.lines(L, y, [spec["tag"]], St(32 * k, 700), c.t["label"])
            y += 80 * k + ex
        s = St(62 * k, 500, -.03, True); ls = wrap("“" + spec.get("quote", "").strip("“”\"") + "”", s, CW)
        if not dry: c.lines(L, y, ls, s, c.t["title"], 1.45)
        y += len(ls) * s.px * 1.45 + 50 * k + ex
        if spec.get("meta"):
            s = St(32 * k, 500); ls = wrap(spec["meta"], s, CW)
            if not dry: c.rule(y, c.t["hair"]); c.lines(L, y + 34 * k, ls, s, c.t["title"], 1.45)
            y += len(ls) * s.px * 1.45 + 68 * k
        if not dry: c.lines(L, y, [spec.get("name", "고객님")], St(34 * k, 700), c.t["title"]); c.lines(L, y + 48 * k, ["하마준수 상담 고객"], St(27 * k, 400), c.t["note"])
        return y + 90 * k - y0
    _run(b, top, bottom, 2, 60)


def deal(c, spec, top, bottom):
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3)
        y += 44 * k + ex / 2
        if spec.get("tag"):
            if not dry: c.lines(L, y, [spec["tag"]], St(32 * k, 700), c.t["label"])
            y += 58 * k
        s = St(60 * k, 700, -.04); ls = wrap(spec.get("product", ""), s, CW)
        if not dry: c.lines(L, y, ls, s, c.t["title"], 1.25)
        y += len(ls) * s.px * 1.25 + 44 * k + ex
        if not dry: c.rule(y, c.t["hair"])
        y += 40 * k + ex
        if spec.get("original"):
            so = St(42 * k, 500, -.03)
            if not dry:
                x = c.text(L, y + 40 * k, "정가  ", St(30 * k, 500), c.t["label"]); x2 = c.text(x + 8, y + 40 * k, spec["original"], so, c.t["note"])
                c.rect(x + 8, y + 24 * k, x2, y + 27 * k, c.t["note"])
            y += 72 * k
        pw = 0
        if spec.get("pct"):
            sp = St(56 * k, 700, -.03); pw = sp.w(spec["pct"]) + 48 * k
            if not dry: c.rect(R - pw, y + 24 * k, R, y + 120 * k, ORANGE); c.text(R - pw / 2, y + 92 * k, spec["pct"], sp, NAVY, "c")
        s, ls = fit(spec.get("price", ""), CW - pw - 24, 1, [x * k for x in range(140, 60, -4)], track=-.045)
        if not dry: c.lines(L, y + (144 * k - s.px * 1.2) / 2, ls, s, c.t["title"], 1.2)
        return y + 170 * k + ex / 2 - y0
    _run(b, top, bottom, 3, 60)


def product(c, spec, n, ctx):
    c.grid(); head(c, "PRODUCT", f"{n:02d}"); v = spec.get("image"); land = v and is_land(v); y = 190
    if v: visual(c, v, (L + 60, 180, R - 60, 500) if land else (600, 180, R, 1140), full=bool(kind_of(v)) and not land)
    cw = CW if (land or not v) else 480
    if land: y = 530
    if spec.get("tag"): c.lines(L, y, [spec["tag"]], St(30, 700), c.t["label"]); y += 50
    st, ls = fit(spec.get("title", ""), cw, 2 if land else 4, range(76 if land else 68, 40, -2), lh=1.2); y = c.lines(L, y, ls, st, c.t["title"], 1.2) + 10
    if spec.get("subtitle"): s = St(32, 500, -.02, True); y = c.lines(L, y, wrap(spec["subtitle"], s, cw)[:2], s, c.t["sub"], 1.4)
    y += 30; pr = bool(spec.get("price")); bottom = 1140 - (150 if pr else 0); rows = spec.get("specs", [])[:4]
    def b(k, y, dry, ex):
        y0 = y
        if not dry: c.rule(y, w=3, x2=L + cw)
        for i, (a, v_) in enumerate(rows):
            wide = cw > 600; sa, sv = St(26 * k, 500), St(36 * k, 700, -.03)
            la, lv = wrap(a, sa, 230 if wide else cw), wrap(v_, sv, cw - 260 if wide else cw)
            h = (max(len(la) * sa.px, len(lv) * sv.px) if wide else len(la) * sa.px + len(lv) * sv.px) * 1.3 + 32 * k + ex
            if not dry:
                if i: c.rule(y, c.t["hair"], x2=L + cw)
                if wide: _cell(c, L, y, h, la, sa, c.t["label"]); _cell(c, L + 260, y, h, lv, sv, c.t["title"])
                else:
                    yy = c.lines(L, y + 16 * k + ex / 2, la, sa, c.t["label"]); c.lines(L, yy, lv, sv, c.t["title"])
            y += h
        return y - y0
    if rows: _run(b, y, bottom, len(rows), 40)
    if pr:
        y = 1000
        if spec.get("original"): s = St(30, 500); x = c.text(L, y + 26, spec["original"], s, c.t["note"]); c.rect(L, y + 14, x, y + 17, c.t["note"])
        st, ls = fit(spec["price"], cw, 1, range(84, 40, -2)); c.lines(L, y + 34, ls, st, c.t["title"], 1.1)
        if spec.get("price_note"): c.text(L, y + 152, spec["price_note"], St(23, 400), c.t["note"])
    foot(c, n, ctx["total"], spec.get("source") or spec.get("footnote") or (ILLUST_NOTE if c.illust else None))


def poster(c, spec, n, ctx):
    first = n == 1
    if first: cover_head(c, spec, ctx, spec.get("file_tag", "NOTICE"))
    else: head(c, "NOTICE", f"{n:02d}")
    bottom = 1172 if first else 1140
    if spec.get("mode", "headline") == "benefits":
        st, ls = fit(spec.get("title", ""), CW if not first else 740, 2, range(88, 50, -2)); y = c.lines(L, 186, ls, st, c.t["title"], 1.2)
        if spec.get("subtitle"): s = St(36, 500, -.02, True); y = c.lines(L, y + 14, wrap(spec["subtitle"], s, CW)[:2], s, c.t["sub"], 1.4)
        def val(it, y, h, k):
            if len(it) > 2 and it[2]: s, _ = fit(it[2], 230, 1, range(54, 26, -2), track=-.03); c.text(R, y + h / 2 + s.px * .36, it[2], s, c.t["title"], "r")
        _rows(c, spec["items"][:4], max(y + 40, 290 if first else 0), bottom, lambda i: i[0], sub=lambda i: i[1], right=250 if any(len(i) > 2 and i[2] for i in spec["items"]) else 0, tail=val)
    else:
        lines = spec.get("headline", "").split("\n")[:3]; mw = CW
        y = 300 if first else 196
        need = 440 if spec.get("image") else (330 if spec.get("burst_main") else 0)  # 아래쪽 그림·큰 숫자 자리
        room = bottom - need - y - (64 if spec.get("tag") else 0) - (118 if spec.get("subtitle") else 40)
        for px in range(136, 56, -2):
            st = St(px, 700, -.045)
            if max(st.w(x) for x in lines) <= mw and len(lines) * px * 1.18 <= room: break
        if spec.get("tag"): c.lines(L, y, [spec["tag"]], St(34, 700), c.t["label"]); y += 64
        hl = spec.get("highlight", 1)
        for i, ln in enumerate(lines): y = c.lines(L, y, [ln], st, c.t["pop"] if (i == hl and c.bg in ("navy", "blue", "orange")) else c.t["title"], 1.18)
        if spec.get("subtitle"): s = St(40, 500, -.02, True); y = c.lines(L, y + 22, wrap(spec["subtitle"], s, CW)[:2], s, c.t["sub"], 1.4)
        y += 40; bx, bw = L, CW
        if spec.get("image"):
            visual(c, spec["image"], (590, y, R, bottom - 14)); bw = 480
        if spec.get("burst_main"):  # 핵심 혜택 한 가지: 큰 숫자
            s, ls = fit(spec["burst_main"], bw, 1, range(150 if spec.get("image") else 170, 60, -4), track=-.045); hh = (52 if spec.get("burst_top") else 0) + s.px * 1.15 + (52 if spec.get("burst_sub") else 0)
            yy = bottom - hh - 24
            c.rule(yy - 26, w=3, x2=bx + bw)
            if spec.get("burst_top"): c.lines(bx, yy, [spec["burst_top"]], St(34, 500), c.t["label"]); yy += 52
            yy = c.lines(bx, yy, ls, s, c.t["title"], 1.15)
            if spec.get("burst_sub"): c.lines(bx, yy, [spec["burst_sub"]], St(34, 500), c.t["title"])
    if first:
        cover_foot(c, ctx)
        if spec.get("note"): c.text(L, 1310, spec["note"], St(22, 400), c.t["note"])
    else: foot(c, n, ctx["total"], spec.get("note") or (ILLUST_NOTE if c.illust else None))


def cta(c, spec, n, ctx):
    """상담 티켓: 위 네이비(저장 안내) / 절취선 / 아래 흰색(QR·DM). 오렌지는 상담 문구에만."""
    cut = 830; c.rect(0, 0, W, cut, NAVY); tn = T["navy"]
    c.text(L, 112, "CONSULT TICKET", HD, WHITE); c.text(R, 112, "하마준수", HD, WHITE, "r"); c.rule(148, tn["rule"])
    dm = [x.strip() for x in spec.get("dm", "").split("\n") if x.strip()]; share, ask = " ".join(dm[:-1]), dm[-1] if dm else ""
    ss = St(40, 500, -.02, True); sl = wrap(share, ss, CW)[:2] if share else []
    st, ls = fit(spec.get("question", ""), CW, 4, range(156, 60, -2), max_h=510 - len(sl) * 56, lh=1.16)
    c.lines(L, 200, ls, st, WHITE, 1.16); c.lines(L, 750 - len(sl) * 56, sl, ss, ICE, 1.4)
    for x in (0, W): c.circle(x, cut, 34, WHITE)
    for x in range(56, W - 60, 24): c.rect(x, cut - 14, x + 12, cut - 11, tn["note"])
    c.paste(qr_img(236), L - 14, 884); x = 348
    if ask: s, a = fit(ask, R - x, 1, range(44, 26, -2), track=-.03); c.lines(x, 888, a, s, NAVY)
    kw = str(spec.get("keyword", "")).strip().strip("'\"")[:8]
    msg = f"QR 찍고 '{kw}'라고\n보내 주세요" if kw else "QR을 찍으면 상담 채팅으로\n연결됩니다"
    c.rect(x, 966, R, 1104, ORANGE); s, m = fit(msg, R - x - 68, 2, range(38, 26, -2), track=-.03); c.lines(x + 34, 1035 - len(m) * s.px * .66, m, s, NAVY, 1.32)
    c.rule(FOOT, HAIR); fc = logo_img(108, True); c.paste(fc, L, 1194); x = L + fc.width / S + 24
    c.lines(x, 1206, ["하마준수"], St(30, 700), NAVY); c.lines(x, 1248, ["가전, 제대로 알고 사는 곳"], St(24, 400), NOTE)
    c.text(R, 1258, f"{n:02d}/{ctx['total']:02d}", PG, NAVY, "r")


BODY = {"formula": formula, "table": table, "checklist": checklist, "compare": compare, "steps": steps, "contact": contact, "review": review, "deal": deal}


def render_card(spec, n, ctx, cover_color):
    kind = spec["type"]; bg = spec.get("bg") or (cover_color if n == 1 else CONTENT_BG.get(kind, "white"))
    if kind == "cta": bg = "white"
    c = Card(bg if bg in T else "white")
    if n == 1 and kind in ("cover", "product_cover"): title_check(spec.get("title", ""), "표지"); (brand_cover if spec.get("logo") else cover)(c, spec, n, ctx)
    elif kind in ("cta", "product", "poster"): {"cta": cta, "product": product, "poster": poster}[kind](c, spec, n, ctx)
    else:
        c.grid(); head(c, LABEL.get(kind, kind.upper()), f"{n:02d}"); y = 186
        title = spec.get("title") or ("특가 정보" if kind == "deal" else "")
        if title and kind != "review":
            st, ls = fit(title, CW, 2, range(88, 52, -2)); y = c.lines(L, y, ls, st, c.t["title"], 1.2)
        if spec.get("subtitle"): s = St(36, 500, -.02, True); y = c.lines(L, y + 14, wrap(spec["subtitle"], s, CW)[:2], s, c.t["sub"], 1.4)
        if kind in BODY: BODY[kind](c, spec, y + 44, FOOT - 10)
        foot(c, n, ctx["total"], spec.get("footnote") or spec.get("note"))
    return c


def render(deck, outdir, run):
    ensure_fonts(); cards = deck["cards"]; ctx = {"run": run, "total": len(cards)}
    for i, spec in enumerate(cards, 1):
        render_card(spec, i, ctx, deck.get("cover_color", "navy")).save(os.path.join(outdir, f"card{i}"))
    print(f"V2_OK {len(cards)}장 (표지 로고 포함)")
