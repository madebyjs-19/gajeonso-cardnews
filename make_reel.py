# 사용: python3.13 make_reel.py out/YYYYMMDD [1,2,3,마지막장] [결과.mp4]   (기본: 1,2,3 과 마지막 장)
# 카드 JPG 로 1080x1920 릴스(mp4, 15초)를 만든다. 결과: <dir>/reel.mp4 (세 번째 인자로 바꿀 수 있음)
# Actions 는 Flow 영상이 없는 날 이것으로 카드 슬라이드 릴스를 만들어 대신 발행한다(approval_publish.py).
# V2 Navy Blueprint 틀: 네이비 바탕·옅은 모눈·큰 훅 제목·얇은 구분선(카드 design "v2" 와 같은 색·글꼴, v2_cards.py 사용).
# - 상단에 "하마준수 LAB · REEL" 라벨과 훅 자막(deck.json 의 reel_hook, 없으면 1장 제목, deck.json 이 없으면 <dir>/ig.txt 첫 줄)
# - 가운데 카드(느린 줌인, 장 사이 전환), 마지막에 1장으로 되돌아가 반복 재생을 유도
# - 하단에 마지막 장부터 주황 상자의 저장 유도 자막(deck.json 의 reel_cta 로 변경 가능)
# - 합성 BGM(저작권 없음, 저음량)
import sys, subprocess, os, json, tempfile
import v2_cards as v2
from v2_cards import St

d = sys.argv[1]
last = 1
while os.path.exists(os.path.join(d, f"card{last + 1}.jpg")):
    last += 1
pick = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else f"1,2,3,{last}").split(",")]
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(d, "reel.mp4")
v2.ensure_fonts()  # fonts/ 는 커밋하지 않으므로 없으면 내려받는다
HOLD, FADE, LOOP_HOLD = 3.0, 0.5, 2.5   # 4장×3초 + 되돌아가기 2.5초 + 전환 0.5초 = 15초
FPS = 30
W, H = 1080, 1920
CARD_X, CARD_Y, CARD_W, CARD_H = 60, 400, 960, 1200   # 카드 자리(원본 1080x1350 을 같은 비율로 축소)
HERE = os.path.dirname(os.path.abspath(__file__))

hook, cta = "", "저장해두고 필요할 때 꺼내보세요"
for p in (os.path.join(HERE, "deck.json"), "deck.json"):
    if os.path.exists(p):
        deck = json.load(open(p, encoding="utf-8"))
        hook = deck.get("reel_hook") or " ".join(str(deck["cards"][0].get("title", "")).split("\n"))
        cta = deck.get("reel_cta", cta)
        break
else:
    ig = os.path.join(d, "ig.txt")
    if os.path.exists(ig):
        hook = next((ln.strip() for ln in open(ig, encoding="utf-8") if ln.strip()), "")


def frame_png(path):
    """배경 틀: 네이비 모눈 + 상단 라벨·구분선·훅 제목."""
    c = v2.Card("navy", W, H)
    c.grid()
    x0, x1 = CARD_X, CARD_X + CARD_W
    x = c.text(x0, 122, "하마준수 LAB", v2.HD, c.t["title"])
    c.text(x + 14, 122, "·  REEL", v2.HDL, c.t["label"])
    c.rule(150, c.t["rule"], 2, x0, x1)
    if hook:
        st, ls = v2.fit(hook, CARD_W, 2, range(80, 42, -2), max_h=210, lh=1.25)
        for px in range(st.px, 49, -2):  # 낱말 중간("세척·/건조")에서 끊기면 조금 줄여 띄어쓰기에서 끊는다
            t = St(px, 700, -.045); w = v2.wrap(hook, t, CARD_W)
            if len(w) <= 2 and " ".join(w) == " ".join(hook.split()):
                st, ls = t, w
                break
        ls = ls[:2]
        c.lines(x0, 166 + (218 - len(ls) * st.px * 1.25) / 2, ls, st, c.t["title"], 1.25, vs=c.t["pop"])
    c.out().save(path)


def cta_png(path):
    c = v2.Card("orange", W, 120, clear=True)
    c.rect(CARD_X, 0, CARD_X + CARD_W, 108, v2.ORANGE)
    st, ls = v2.fit(cta, CARD_W - 80, 1, range(44, 28, -2), track=-.035)
    c.text(CARD_X + 40, 54 + st.px * .36, ls[0], st, v2.NAVY)
    c.out().save(path)


tmp = tempfile.mkdtemp()
bg_png, bot_png = os.path.join(tmp, "frame.png"), os.path.join(tmp, "cta.png")
frame_png(bg_png)
cta_png(bot_png)

seq = pick + [pick[0]]                      # 마지막에 1장으로 복귀(반복 재생 유도)
holds = [HOLD] * len(pick) + [LOOP_HOLD]
total = sum(holds) + FADE
inputs, filt = ["-loop", "1", "-t", f"{total:.2f}", "-i", bg_png], []
for n, (i, hold) in enumerate(zip(seq, holds), 1):
    frames = int((hold + FADE) * FPS)
    inputs += ["-loop", "1", "-t", str(hold + FADE), "-i", os.path.join(d, f"card{i}.jpg")]
    filt.append(f"[{n}:v]scale={CARD_W}:{CARD_H},zoompan=z='min(1+0.0009*on,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s={CARD_W}x{CARD_H}:fps={FPS},setsar=1,format=yuv420p[v{n}]")
prev, off = "v1", 0.0
for n in range(2, len(seq) + 1):
    off += holds[n - 2]
    filt.append(f"[{prev}][v{n}]xfade=transition=fade:duration={FADE}:offset={off}[x{n}]")
    prev = f"x{n}"
cta_start = HOLD * (len(pick) - 1)          # 마지막 내용 장(CTA)부터 하단 자막
b_i, a_i = len(seq) + 1, len(seq) + 2
inputs += ["-loop", "1", "-i", bot_png]
filt.append(f"[0:v]fps={FPS},format=yuv420p[bg]")
filt.append(f"[bg][{prev}]overlay={CARD_X}:{CARD_Y}:format=auto[o1]")
filt.append(f"[o1][{b_i}:v]overlay=0:{CARD_Y + CARD_H + 40}:format=auto:enable='gte(t,{cta_start})',format=yuv420p[ov]")
inputs += ["-f", "lavfi", "-t", str(total),
           "-i", "aevalsrc=0.5*(sin(2*PI*220*t)+0.8*sin(2*PI*277.18*t)+0.7*sin(2*PI*329.63*t))*(0.6+0.4*sin(2*PI*0.25*t)):s=44100:c=stereo"]
filt.append(f"[{a_i}:a]volume=0.12,afade=t=in:d=0.8,afade=t=out:st={total-1.2:.2f}:d=1.2[a]")
cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[ov]", "-map", "[a]",
       "-t", str(total), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-shortest",
       "-movflags", "+faststart", out]
r = subprocess.run(cmd, capture_output=True, text=True)
for p in (bg_png, bot_png):
    os.remove(p)
os.rmdir(tmp)
if r.returncode:
    sys.exit(r.stderr[-1500:])
print(out, f"{total:.1f}s")
