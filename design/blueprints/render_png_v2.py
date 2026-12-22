"""도면 SVG → assets/blueprints_v2/<종류>_<light|dark|orange>.png (V2 색상·Manrope 라벨, 2배 해상도, 투명 배경).
사용(저장소 최상위): python3 design/blueprints/render_png_v2.py   — playwright 와 Chrome(환경변수 CHROME) 필요. 도면을 고쳤을 때만 실행한다."""
import base64, os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / "design/blueprints/svg", ROOT / "assets/blueprints_v2"
OUT.mkdir(exist_ok=True)
THEMES = {"light": ("#1A294B", "#264A79", "#FF8A3D"), "dark": ("#DDE8F7", "#9DB2D0", "#FF8A3D"), "orange": ("#1A294B", "#1A294B", "#FDFFFF")}
face = "".join(f"@font-face{{font-family:{n};font-weight:100 900;src:url(data:font/ttf;base64,{base64.b64encode((ROOT / 'fonts' / f).read_bytes()).decode()})}}"
               for n, f in (("Manrope", "Manrope.ttf"), ("NotoKR", "NotoSansKR.ttf")))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page(device_scale_factor=2)
    for f in sorted(SRC.glob("*.svg")):
        s = f.read_text().replace('"IBM Plex Mono","Pretendard Variable",monospace', "Manrope,NotoKR").replace("font-weight:600", "font-weight:700")
        w, h = (900, 360) if 'viewBox="0 0 900 360"' in s else (440, 960)
        pg.set_viewport_size({"width": w, "height": h})
        for t, (ln, dm, ac) in THEMES.items():
            q = s.replace("--line:#DCE8F5;--dimc:#8FA5C7;--acc:#FF8A3D", f"--line:{ln};--dimc:{dm};--acc:{ac}")
            assert q != s or t == "x"
            pg.set_content(f"<style>{face}html,body{{margin:0;background:transparent}}svg{{display:block}}</style>{q}")
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(OUT / f"{f.stem}_{t}.png"), omit_background=True)
    b.close()
print("BLUEPRINT_V2_OK", len(list(OUT.glob("*.png"))))
