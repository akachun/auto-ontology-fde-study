"""docs/study-guide.md -> docs/study-guide.html (GitHub Pages용 단일 HTML).
실행: uv run --no-project --with markdown python tools/build_guide_html.py [--svg-dir <slides dir>]
--svg-dir 를 주면 erd/ontomap 슬라이드의 SVG를 실습 섹션에 넣는다 (없으면 docs/assets/*.svg 사용)."""
import re, sys, html as H, pathlib, markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPO = "https://github.com/akachun/auto-ontology-fde-study"
md = (DOCS / "study-guide.md").read_text().replace("\\~", "~")

# 1) 그림 SVG 확보 (슬라이드 원본에서 추출해 docs/assets 에 저장)
assets = DOCS / "assets"; assets.mkdir(exist_ok=True)
if "--svg-dir" in sys.argv:
    src = pathlib.Path(sys.argv[sys.argv.index("--svg-dir") + 1])
    for name in ("erd", "ontomap"):
        s = (src / f"{name}.html").read_text()
        svg = re.search(r"<svg width=\"1612\".*?</svg>", s, re.S).group(0)
        svg = re.sub(r' style="animation:[^"]*"', "", svg)
        svg = svg.replace('<svg width="1612" height="620"', '<svg width="100%"', 1)
        leg = re.search(r"</svg>\s*(<div class=\"row\".*?</div>)\s*<aside", s, re.S).group(1)
        (assets / f"{name}.svg.html").write_text(svg + "\n" + leg)
erd = (assets / "erd.svg.html").read_text()
onto = (assets / "ontomap.svg.html").read_text()

PIPE = """<div class="pipe">
<div class="st"><span>1 · 자동</span><b>카탈로그 수집</b><i>스키마, 컬럼, 샘플 값</i></div><em>→</em>
<div class="st"><span>2 · 자동</span><b>테이블별 패스</b><i>설명, Term 이름, FK 후보</i></div><em>→</em>
<div class="st"><span>3 · 자동</span><b>테이블 간 패스</b><i>FK를 값 포함률과 조인으로 검증</i></div><em>→</em>
<div class="st human"><span>4 · 사람</span><b>큐레이션</b><i>업무 정의, 코드값 의미, 인증</i></div><em>→</em>
<div class="st"><span>5 · 런타임</span><b>에이전트 답변</b><i>retrieve → run_sql → submit, 못 하면 거절</i></div>
</div>"""

# 2) 마크다운 치환
md = md.replace("> 다이어그램: 생성 파이프라인과 답변 루프 (원본: NVIDIA/auto-ontology `docs/architecture.md`)", "@@PIPE@@")
md = md.replace("> 테이블 관계(ERD)와 생성된 온톨로지 지도는 [ontology-diagrams.md](ontology-diagrams.md)에서 그림으로 볼 수 있습니다.", "@@FIGS@@")
md = md.replace("](ontology-diagrams.md)", f"]({REPO}/blob/main/docs/ontology-diagrams.md)")
md = re.sub(r"\]\((?!https?://|#)([^)]+)\)", lambda m: f"]({REPO}/blob/main/docs/{m.group(1)})", md)

body = markdown.markdown(md, extensions=["tables", "toc", "sane_lists", "fenced_code"],
                         extension_configs={"toc": {"slugify": lambda v, sep: re.sub(r"[^\w가-힣]+", "-", v).strip("-").lower()}})
FIGS = f"""<figure><figcaption>그림 1 · 원천 DB 테이블 관계: DB에 선언된 FK는 18개 중 5개뿐</figcaption>{erd}</figure>
<figure><figcaption>그림 2 · Auto Ontology 초안 + 큐레이션 후의 온톨로지 (상자 위치는 그림 1과 동일)</figcaption>{onto}</figure>
<p class="more">컬럼까지 포함한 전체 ERD와 용어 카드는 <a href="{REPO}/blob/main/docs/ontology-diagrams.md">ontology-diagrams.md</a>에 있습니다.</p>"""
body = re.sub(r"<p>@@PIPE@@</p>", PIPE, body)
body = re.sub(r"<p>@@FIGS@@</p>", FIGS, body)
body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)

# 3) 목차 (h2 + h3)
heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body)
toc = "".join(f'<a class="l{lv}" href="#{i}">{re.sub("<[^>]+>", "", t)}</a>' for lv, i, t in heads)
title = re.search(r"<h1[^>]*>(.*?)</h1>", body).group(1)

page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{H.unescape(title)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>
:root{{--ink:#14213D;--paper:#F6F5F0;--paper2:#E9E7DF;--soft:#4A5568;--accent:#1F7A55;--warn:#B4541A;--line:#CFCBBF}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth;scroll-padding-top:24px}}
body{{margin:0;background:var(--paper);color:var(--ink);font:16.5px/1.8 'Noto Sans KR',Arial,sans-serif;word-break:keep-all}}
.wrap{{display:grid;grid-template-columns:260px minmax(0,1fr);gap:56px;max-width:1240px;margin:0 auto;padding:48px 28px 96px}}
nav{{position:sticky;top:24px;align-self:start;max-height:calc(100vh - 48px);overflow:auto;font-size:13.5px;line-height:1.5;padding-right:8px}}
nav .home{{display:block;color:var(--accent);font-weight:700;text-decoration:none;margin-bottom:14px;font-size:13px}}
nav a{{display:block;color:var(--soft);text-decoration:none;padding:4px 10px;border-left:2px solid transparent}}
nav a.l2{{color:var(--ink);font-weight:700;margin-top:10px}}
nav a.l3{{padding-left:20px}}
nav a:hover,nav a.on{{color:var(--accent);border-left-color:var(--accent)}}
main{{min-width:0;max-width:860px}}
h1{{font-size:38px;line-height:1.3;margin:0 0 6px}}
h1+p{{color:var(--soft);margin-top:0}}
h2{{font-size:27px;line-height:1.35;margin:64px 0 14px;padding-top:20px;border-top:2px solid var(--ink)}}
h3{{font-size:19.5px;margin:36px 0 8px}}
a{{color:var(--accent)}}
strong{{color:var(--ink)}}
code{{font:0.88em 'JetBrains Mono',monospace;background:var(--paper2);padding:1px 5px;border-radius:4px}}
pre{{background:#0F1A30;color:#E9E7DF;padding:16px 18px;border-radius:10px;overflow:auto}} pre code{{background:none;color:inherit;padding:0}}
blockquote{{margin:18px 0;padding:10px 18px;border-left:4px solid var(--accent);background:#fff;border-radius:0 8px 8px 0;color:var(--soft)}}
.tw{{overflow-x:auto;margin:16px 0}}
table{{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.6;background:#fff}}
th{{text-align:left;background:var(--ink);color:var(--paper);font-weight:500;padding:9px 12px;white-space:nowrap}}
td{{padding:9px 12px;border-bottom:1px solid #E3E0D6;vertical-align:top}}
tr:nth-child(even) td{{background:#FBFAF6}}
.pipe{{display:flex;align-items:stretch;gap:8px;margin:22px 0;flex-wrap:wrap}}
.pipe .st{{flex:1 1 130px;background:#fff;border:1.5px solid var(--line);border-radius:10px;padding:12px 14px;display:flex;flex-direction:column;gap:2px}}
.pipe .st span{{font-size:12px;font-weight:700;color:var(--accent)}} .pipe .st b{{font-size:15.5px}} .pipe .st i{{font-style:normal;font-size:13px;color:var(--soft);line-height:1.5}}
.pipe .st.human{{border-color:var(--warn)}} .pipe .st.human span{{color:var(--warn)}}
.pipe em{{align-self:center;font-style:normal;color:#9A968A;font-size:20px}}
figure{{margin:26px 0;background:var(--paper2);border-radius:12px;padding:18px 20px 14px}}
figcaption{{font-weight:700;font-size:15px;margin-bottom:8px}}
figure svg{{display:block;height:auto}}
figure .row{{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:13.5px;color:var(--soft);margin-top:6px}}
figure .row p{{margin:0;gap:8px!important}} figure .row svg{{width:40px;height:12px}}
.more{{font-size:14.5px;color:var(--soft)}}
.top{{position:fixed;right:20px;bottom:20px;background:var(--ink);color:var(--paper);text-decoration:none;border-radius:20px;padding:6px 14px;font-size:13px;opacity:.85}}
@media (max-width:900px){{.wrap{{grid-template-columns:1fr;gap:0}} nav{{position:static;max-height:none;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:8px}} nav a.l3{{display:none}} nav a.l2{{margin-top:2px}} h1{{font-size:30px}}}}
@media print{{nav,.top{{display:none}} .wrap{{display:block;padding:0}} h2{{break-before:page}} figure,table,.pipe{{break-inside:avoid}}}}
</style></head><body>
<div class="wrap">
<nav aria-label="목차"><a class="home" href="./">← 스터디 홈</a>{toc}</nav>
<main>{body}</main>
</div>
<a class="top" href="#">맨 위로</a>
<script>
const L=[...document.querySelectorAll('nav a[href^="#"]')],M=new Map(L.map(a=>[a.getAttribute('href').slice(1),a]));
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting){{L.forEach(a=>a.classList.remove('on'));const a=M.get(e.target.id);if(a){{a.classList.add('on');a.scrollIntoView({{block:'nearest'}})}}}}}}),{{rootMargin:'0px 0px -75% 0px'}});
document.querySelectorAll('main h2[id],main h3[id]').forEach(h=>io.observe(h));
</script>
</body></html>"""
(DOCS / "study-guide.html").write_text(page)
print("wrote", len(page), "bytes;", len(heads), "headings")
