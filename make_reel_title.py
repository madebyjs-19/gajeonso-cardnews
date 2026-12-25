# 사용: python3.13 make_reel_title.py cards/RUN        → cards/RUN/reel_title.jpg (1080x1920)
# 릴스 맨 앞 1.5초에 붙는 '요약 타이틀 이미지'이자 릴스 썸네일(커버)이다.
# 입력: cards/RUN/reel_title.txt
#   1줄: 태그(짧은 주제 분류, 예: 겨울 빨래 · 전기요금)
#   2줄~: 제목 2~3줄(이어 읽으면 자연스러운 한 문장, 예: 건조기와 제습기, / 전기요금은 어떤 게 / 더 적게 들까?)
#   그다음: "- " 로 시작하는 요약 2~3줄(카드뉴스 핵심 수치·결론, 줄마다 22자 이내)
# 디자인: 카드뉴스 V2 Navy Blueprint 와 같은 톤(옅은 모눈·큰 제목·얇은 구분선·하마준수 로고, v2_cards.py 의 그리기 도구 사용).
# 인스타 프로필 격자는 릴스 썸네일을 가운데 3:4(위아래 240px 잘림)로 보여 주므로, 글자는 모두 y 260~1660 안에 둔다.
import os
import re
import sys

import v2_cards as v2
from v2_cards import L, R, CW, St

W, H = 1080, 1920


def parse(path):
    lines = [x.rstrip() for x in open(path, encoding="utf-8").read().splitlines() if x.strip()]
    if len(lines) < 4:
        raise ValueError("reel_title.txt 는 태그·제목 2줄·요약 2~3줄이 필요합니다")
    tag = lines[0].strip()
    k = next((i for i, x in enumerate(lines) if i and x.strip().startswith("-")), len(lines))
    title = [x.strip() for x in lines[1:k]]
    if not 1 <= len(title) <= 3:
        raise ValueError("제목은 2~3줄로 씁니다")
    pts = [x.strip()[1:].strip() for x in lines[k:] if x.strip().startswith("-")][:3]
    if len(pts) < 2:
        raise ValueError("요약은 '- ' 로 시작하는 줄 2~3개가 필요합니다")
    return tag, title, pts


def make(folder):
    v2.ensure_fonts()
    tag, title, pts = parse(os.path.join(folder, "reel_title.txt"))
    v2.title_check(" ".join(title), "릴스 타이틀")
    run = os.path.basename(os.path.normpath(folder))
    c = v2.Card("ice", W, H)
    c.grid()
    x = c.text(L, 356, "하마준수 LAB", v2.HD, c.t["title"])
    c.text(x + 14, 356, f"·  REEL {run[4:8] if len(run) >= 8 else run}", v2.HDL, c.t["label"])
    lg = v2.logo_img(220)
    c.paste(lg, R - lg.width / v2.S, 280)
    # 태그(글자만) + 제목 2줄("vs" 만 주황)
    y = 560
    ts, tl = v2.fit(tag, CW, 1, range(40, 26, -2), track=-.02)
    y = c.lines(L, y, tl, ts, c.t["label"]) + 16
    title = [re.sub(r"(^|\s)(?:vs\.?|VS\.?)(?=\s|$)", r"\1vs", t) for t in title]
    px = 132
    while px > 60 and max(St(px, 700, -.045).w(t) for t in title) > CW:
        px -= 2
    y = c.lines(L, y, title, St(px, 700, -.045), c.t["title"], 1.2, vs=c.t["pop"])
    # 요약: 번호 + 한 줄, 얇은 구분선
    top = max(y + 60, 1010)
    row = min(150, (1520 - top) / len(pts))
    c.rule(top, w=3)
    size = 48
    while size > 34 and max(St(size, 700, -.035).w(p) for p in pts) > CW - 116:
        size -= 2
    for i, p in enumerate(pts):
        yy = top + i * row
        if i:
            c.rule(yy, c.t["hair"])
        c.text(L, yy + row / 2 + 19, f"{i + 1:02d}", St(52, 700, -.03), c.t["label"])
        st = St(size, 700, -.035)
        ls = v2.wrap(p, st, CW - 116)
        c.lines(L + 116, yy + (row - len(ls) * size * 1.25) / 2, ls, st, c.t["title"], 1.25)
    c.rule(top + row * len(pts), w=3)
    c.lines(L, top + row * len(pts) + 28, ["가전, 제대로 알고 사는 곳"], St(36, 500, -.02, True), c.t["sub"], 1.4)
    out = os.path.join(folder, "reel_title.jpg")
    c.out().save(out, quality=95, subsampling=0)
    print("REEL_TITLE_OK", out)
    return out


if __name__ == "__main__":
    sys.exit(0 if make(sys.argv[1]) else 1)
