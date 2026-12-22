# 사용:
#   python3.13 reel_overlay.py --check out_or_cards/RUN/reel_captions.txt        자막 파일 검사(글자 지원·길이·시간)
#   python3.13 reel_overlay.py 원본.mp4 결과.mp4 [reel_captions.txt] [card1.jpg] [bgm.mp3]
#       영상 정리(1080x1920) + 맨 앞 1.5초 요약 타이틀 이미지(reel_title.jpg, 0.5초 전환) + 한글 팝업 자막 + 마지막 2.5초 상담 QR 패널 + (있으면) BGM.
#       최종 15초 = 타이틀 1.5초 + Flow 14초 - 전환 0.5초.
#   python3.13 reel_overlay.py --end-card 결과.png       마지막 2.5초에 얹는 상담 QR 패널만 그려 본다(확인용)
# 한글 깨짐 방지: AI 영상 안에는 글자를 넣지 않고, 자막은 여기서 카드뉴스 V2 와 같은 글꼴(Noto Sans KR·Manrope, v2_cards.py)로 직접 그려 얹는다.
# reel_captions.txt 형식: 한 줄에 하나, "시작초-끝초|자막문구"  예) 2.5-4.5|계산식/포기 수×2L÷0.8  (시간은 최종 영상 기준, 앞 1.5초는 타이틀 이미지)
# 마지막 2.5초(최종 12.5~15초)는 진행자가 화면 오른쪽 위를 가리키는 고정 엔딩이고, 그 자리에 상담 QR 패널을 얹는다.
import os, sys, re, subprocess
from PIL import Image
import v2_cards as v2
from v2_cards import St

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_SEC = 15.5       # 최종 영상 길이 상한
TITLE_SEC = 1.5      # 맨 앞 요약 타이틀 이미지(reel_title.jpg, 썸네일과 같은 그림) 노출 시간(전환 포함). 0 이면 붙이지 않음
CLIP_SEC = 14.0      # 본 영상(Flow Omni Flash 1.2, 한 번에 14초) 길이. 이 길이를 넘는 영상만 줄인다(앞부분을 자르지 않고 약간 빠르게) → 최종 15초
CLIP_TOL = 1.2       # 본 영상이 14초를 이만큼까지(15.2초까지, Flow 를 15초로 만들어도 됨) 넘으면 잘라내지 않고 속도를 맞춘다
FADE_SEC = 0.5       # 타이틀 카드 → 본 영상 전환(크로스페이드) 길이
NARRATION_DB = -45.0 # 본 영상 평균 음량이 이보다 크면 내레이션이 있는 것으로 본다
END_SEC = 2.5        # 본 영상 마지막 이만큼은 고정 엔딩(진행자가 QR 을 가리킴). 팝업 자막은 이 구간 전에 끝나야 한다
END_BOX = (560, 540)  # 상담 QR 패널 왼쪽 위 위치(진행자가 가리키는 화면 오른쪽 위)
QR_IMG = os.path.join(HERE, "assets", "reel", "kakao_qr.png")  # 카카오톡 채널 상담 QR(카드 5장의 QR 과 같은 주소)
MAX_CAPS = 6
MAX_LINE = 12        # 자막 한 줄 최대 글자 수(공백 제외하지 않음)
MAX_LINES = 2
W, H = 1080, 1920
CAP_BOX = (80, 920)  # 팝업 자막 상자: 왼쪽 위치, 폭(모든 팝업이 같은 자리·같은 폭)
ALLOWED = re.compile(r"^[0-9A-Za-z가-힣 .,%!?~:·()\-+/↓↑→×÷=≈]+$")


def ensure_fonts():
    v2.ensure_fonts()


def has_glyph(font, ch):
    """폰트에 글자가 실제로 있는지 확인(없는 글자는 빈 칸·네모로 나온다)."""
    if ch.isspace():
        return True
    missing = font.getmask("\U0010FFFF")
    m = font.getmask(ch)
    return bool(m.getbbox()) and bytes(m) != bytes(missing)


def parse(path):
    caps = []
    for n, raw in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        m = re.fullmatch(r"([0-9.]+)\s*-\s*([0-9.]+)\s*\|\s*(.+)", raw)
        if not m:
            raise ValueError(f"{n}번째 줄 형식 오류(시작초-끝초|문구): {raw}")
        caps.append((float(m.group(1)), float(m.group(2)), m.group(3).strip(), n))
    return caps


def check(path, title=True):
    """문제 목록을 돌려준다(빈 목록이면 통과). title=True 면 앞 TITLE_SEC 초는 타이틀 카드 구간이라 자막을 둘 수 없다."""
    ensure_fonts()
    st = St(60, 700)
    errs = []
    try:
        caps = parse(path)
    except ValueError as e:
        return [str(e)]
    if not caps:
        errs.append("자막이 한 줄도 없습니다")
    if len(caps) > MAX_CAPS:
        errs.append(f"자막은 최대 {MAX_CAPS}개입니다(현재 {len(caps)}개)")
    title = title and TITLE_SEC > 0
    lo = TITLE_SEC if title else 0
    hi = (TITLE_SEC - FADE_SEC if title else 0) + CLIP_SEC - END_SEC
    for s, e, text, n in caps:
        if not (lo <= s < e <= hi):
            errs.append(f"{n}번째 줄 시간 오류: {s}-{e}초({lo:g}~{hi:g}초 안이어야 함. "
                        f"앞 {TITLE_SEC:g}초는 타이틀 카드, 마지막 {END_SEC:g}초는 상담 QR 엔딩)")
        lines = text.split("/")
        if len(lines) > MAX_LINES:
            errs.append(f"{n}번째 줄 자막은 최대 {MAX_LINES}줄('/' 로 줄바꿈): {text}")
        for ln in lines:
            ln = ln.strip()
            if len(ln) > MAX_LINE:
                errs.append(f"{n}번째 줄 한 줄이 {MAX_LINE}자를 넘음({len(ln)}자): {ln}")
            if not ALLOWED.match(ln):
                bad = "".join(sorted({c for c in ln if not ALLOWED.match(c)}))
                errs.append(f"{n}번째 줄 허용되지 않는 문자 '{bad}': {ln}")
            bad_glyph = "".join(sorted({c for c in ln if not has_glyph(st.f(c), c)}))
            if bad_glyph:
                errs.append(f"{n}번째 줄 폰트에 없는 글자 '{bad_glyph}': {ln}")
    return errs


def caption_png(text, path, idx=0, total=1):
    """V2 팝업 자막: 네이비 상자 + 작은 라벨(첫 팝업 'Q.' 훅, 이후 'POINT 01'…) + 얇은 선 + 큰 글씨.
    두 줄이면 첫 줄은 대상·조건(작게), 둘째 줄은 핵심(크게). 포인트의 핵심 줄만 주황. 기울임·그림자·밑줄은 쓰지 않는다."""
    lines = [x.strip() for x in text.split("/") if x.strip()]
    hook, bw, pad = idx == 0, CAP_BOX[1], 48
    sizes = [96] if len(lines) == 1 else [58, 96]
    sts = []
    for ln, px in zip(lines, sizes):
        while px > 36 and St(px, 700, -.045).w(ln) > bw - pad * 2:
            px -= 2
        sts.append(St(px, 700, -.045))
    bh = round(100 + sum(st.px * 1.25 for st in sts) + 40)
    c = v2.Card("navy", bw, bh, clear=True)
    c.rect(0, 0, bw, bh, v2.NAVY)
    c.text(pad, 58, "Q." if hook else f"POINT {idx:02d}", St(28, 700, 0), v2.ICE)
    c.rule(80, c.t["rule"], 2, pad, bw - pad)
    y = 100
    for i, (ln, st) in enumerate(zip(lines, sts)):
        key = i == len(lines) - 1 and not hook
        y = c.lines(pad, y, [ln], st, v2.ORANGE if key else v2.WHITE, 1.25)
    im = c.out()
    im.save(path)
    return im.size


def end_card_png(path):
    """마지막 2.5초에 얹는 상담 QR 패널. 카드뉴스 마지막 장과 같은 티켓(네이비 머리 + 절취선 + 흰 바탕 QR + 주황 상담 문구)."""
    bw, bh, cut, qs = 460, 640, 150, 330
    c = v2.Card("white", bw, bh, clear=True)
    c.rect(0, 0, bw, cut, v2.NAVY)
    c.rect(0, cut, bw, bh, v2.WHITE)
    c.text(32, 54, "CONSULT TICKET", St(21, 700, 0), v2.ICE)
    c.text(32, 108, "추가 정보·상담 문의", St(38, 700, -.04), v2.WHITE)
    for x in range(26, bw - 30, 20):
        c.rect(x, cut - 10, x + 10, cut - 7, v2.T["navy"]["note"])
    for x in (0, bw):  # 양옆 반원 홈(투명)
        c.circle(x, cut, 18, (0, 0, 0, 0))
    q = Image.open(QR_IMG).convert("RGB").resize((qs * v2.S, qs * v2.S), Image.NEAREST)
    c.paste(q, (bw - qs) / 2, cut + 16)
    c.text(bw / 2, 540, "하마준수", St(42, 700, -.045), v2.NAVY, "c")
    c.rect(0, 564, bw, bh, v2.ORANGE)
    c.text(bw / 2, 613, "카카오톡 채널로 바로 상담", St(29, 700, -.04), v2.NAVY, "c")
    c.out().save(path)
    return bw, bh


def probe(path, entries, *extra):
    out = subprocess.run(["ffprobe", "-v", "error", *extra, "-show_entries", entries, "-of", "csv=p=0", path],
                         capture_output=True, text=True)
    return out.stdout.strip()


def mean_volume(src):
    """영상 오디오의 평균 음량(dB). 오디오가 없거나 측정 실패면 None."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[0-9.]+|-inf) dB", r.stderr)
    if not m or m.group(1) == "-inf":
        return None
    return float(m.group(1))


def build(src, dst, captions_path=None, title_card=None, bgm=None):
    """영상을 1080x1920·30fps로 정리하고, 맨 앞에 요약 타이틀 이미지(reel_title.jpg, 없으면 card1)를 TITLE_SEC 초 붙여(크로스페이드 전환)
    팝업 자막을 얹고, 본 영상 마지막 END_SEC 초(진행자가 화면 오른쪽 위를 가리키는 엔딩)에 상담 QR 패널을 얹는다.
    본 영상은 CLIP_SEC(14초) 기준으로 앞부분을 자르지 않는다.
    오디오: 본 영상에 내레이션이 있으면 항상 들리게 유지하고, bgm 이 있으면 그 아래에 깐다. 결과 설명 문자열을 돌려준다."""
    ensure_fonts()
    use_title = TITLE_SEC > 0 and bool(title_card and os.path.exists(title_card))
    caps = []
    if captions_path and os.path.exists(captions_path):
        errs = check(captions_path, title=use_title)
        if errs:
            raise ValueError("자막 검사 실패:\n- " + "\n- ".join(errs))
        caps = parse(captions_path)
    dur = float(probe(src, "format=duration") or 0) or CLIP_SEC
    has_audio = bool(probe(src, "stream=codec_type", "-select_streams", "a"))
    mv = mean_volume(src) if has_audio else None
    narration = mv is not None and mv > NARRATION_DB
    # 본 영상 길이: 14초 이하는 그대로, 15.2초까지는 잘라내지 않고 속도만 맞추고, 그보다 길면 14초까지만 사용
    cut = dur > CLIP_SEC + CLIP_TOL
    speed = dur / CLIP_SEC if (CLIP_SEC < dur <= CLIP_SEC + CLIP_TOL) else 1.0
    clip_len = CLIP_SEC if (cut or speed != 1.0) else dur
    head = TITLE_SEC if use_title else 0.0
    total = clip_len + (head - FADE_SEC if use_title else 0.0)
    clip_start = head - FADE_SEC if use_title else 0.0     # 최종 영상에서 본 영상이 시작되는 시각
    tmp = os.path.dirname(os.path.abspath(dst))
    pngs = []
    norm = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x1A294B,setsar=1,fps=30,format=yuv420p")
    vfit = f"trim=duration={clip_len * speed:.3f},setpts=(PTS-STARTPTS)/{speed:.5f},"
    inputs = ["-i", src]
    filt = [f"[0:v]{vfit}{norm}[vc]"]
    idx = 1
    if use_title:
        inputs += ["-loop", "1", "-t", f"{head:.3f}", "-i", title_card]
        filt.append(f"[{idx}:v]{norm}[vt]")
        idx += 1
        filt.append(f"[vt][vc]xfade=transition=fade:duration={FADE_SEC}:offset={head - FADE_SEC:.3f},format=yuv420p[b0]")
    else:
        filt.append("[vc]null[b0]")
    # --- 오디오 ---
    fmt = "aformat=sample_fmts=fltp:channel_layouts=stereo"
    parts = []
    if narration:
        atempo = f",atempo={speed:.5f}" if speed != 1.0 else ""
        delay = int(round(clip_start * 1000))
        filt.append(f"[0:a]atrim=duration={clip_len * speed:.3f},asetpts=PTS-STARTPTS,aresample=44100,{fmt}{atempo},"
                    f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,{fmt},adelay={delay}|{delay}[an]")
        parts.append("[an]")
    if bgm:
        inputs += ["-stream_loop", "-1", "-i", bgm]
        vol = 0.18 if narration else 0.7          # 내레이션이 있으면 BGM 은 작게 깔고, 없으면 크게
        filt.append(f"[{idx}:a]aresample=44100,{fmt},atrim=duration={total:.3f},asetpts=PTS-STARTPTS,volume={vol},"
                    f"afade=t=in:d=0.4,afade=t=out:st={max(total - 0.8, 0):.3f}:d=0.8[ab]")
        idx += 1
        parts.append("[ab]")
    if len(parts) == 2:
        filt.append(f"{parts[0]}{parts[1]}amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95,apad[aout]")
    elif len(parts) == 1:
        filt.append(f"{parts[0]}apad[aout]")
    else:
        inputs += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
        filt.append(f"[{idx}:a]{fmt}[aout]")
        idx += 1
    prev = "b0"
    for i, (s, e, text, _) in enumerate(caps):
        p = os.path.join(tmp, f"_cap{i}.png")
        caption_png(text, p, i, len(caps))
        pngs.append(p)
        inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", p]
        # 팝 효과: 0.25초 동안 아래에서 살짝 올라오며 나타나고, 끝나기 0.2초 전부터 사라진다
        fo = max(e - 0.2, s + 0.25)
        filt.append(f"[{idx}:v]format=rgba,fade=t=in:st={s}:d=0.2:alpha=1,fade=t=out:st={fo:.3f}:d=0.2:alpha=1[c{i}]")
        filt.append(f"[{prev}][c{i}]overlay=x={CAP_BOX[0]}:y='1300+max(0,{s}+0.25-t)*240':eval=frame:format=auto:"
                    f"enable='between(t,{s},{e})'[b{i + 1}]")
        idx += 1
        prev = f"b{i + 1}"
    # 고정 엔딩: 본 영상 마지막 END_SEC 초에 상담 QR 패널을 0.3초 동안 서서히 띄워 끝까지 둔다
    end_at = clip_start + max(clip_len - END_SEC, 0.0) + 0.1
    qr_on = os.path.exists(QR_IMG)
    if qr_on:
        p = os.path.join(tmp, "_end.png")
        end_card_png(p)
        pngs.append(p)
        inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", p]
        filt.append(f"[{idx}:v]format=rgba,fade=t=in:st={end_at:.3f}:d=0.3:alpha=1[qe]")
        filt.append(f"[{prev}][qe]overlay={END_BOX[0]}:{END_BOX[1]}:format=auto:enable='gte(t,{end_at:.3f})'[bq]")
        idx += 1
        prev = "bq"
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{prev}]", "-map", "[aout]",
           "-t", f"{total:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    for p in pngs:
        os.remove(p)
    if r.returncode:
        raise RuntimeError("ffmpeg 실패: " + r.stderr[-600:])
    note = f"{total:.1f}초"
    if use_title:
        note += f"(타이틀 카드 {head:g}초 + 본 영상 {clip_len:.1f}초, 전환 {FADE_SEC:g}초)"
    if speed != 1.0:
        note += f", 원본 {dur:.1f}초를 {CLIP_SEC:g}초로 맞춤(잘라내지 않음)"
    if cut:
        note += f", ⚠ 원본 {dur:.1f}초 중 뒷부분 {dur - CLIP_SEC:.1f}초가 잘렸습니다(14초 영상으로 다시 만들어 주세요)"
    note += ", 내레이션 유지" if narration else (", 본 영상 소리 없음" if not has_audio or mv is None else ", 본 영상 소리 매우 작음")
    if bgm:
        note += ", BGM 삽입"
    if qr_on:
        note += f", 마지막 {END_SEC:g}초 상담 QR"
    return note + (f", 팝업 자막 {len(caps)}개" if caps else ", 자막 없음")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--check":
        errs = check(sys.argv[2], title="--no-title" not in sys.argv)
        print("\n".join(errs) if errs else "CAPTIONS_OK")
        sys.exit(1 if errs else 0)
    if len(sys.argv) == 3 and sys.argv[1] == "--end-card":
        ensure_fonts()
        print(end_card_png(sys.argv[2]))
        sys.exit(0)
    if len(sys.argv) >= 3:
        a = sys.argv
        print(build(a[1], a[2], a[3] if len(a) > 3 else None, a[4] if len(a) > 4 else None, a[5] if len(a) > 5 else None))
        sys.exit(0)
    sys.exit(__doc__)
