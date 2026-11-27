#!/usr/bin/env python3
"""把使用条款 Markdown 原文生成为静态网页（无第三方依赖、零外联）。

用法：
    python3 tools/build_terms.py <条款原文目录>
    例：python3 tools/build_terms.py ../PersonalAssistant/doc/功能/使用条款/条款原文

输入：<条款原文目录>/<REGION>.<lang>.md，例如 CN.zh-Hans.md、CA.fr.md、INTL.en.md。
输出（覆盖写入，可重复运行）：
    terms/index.html                      地区选择页
    terms/<region小写>/<lang>/index.html  每份条款一页

条款原文的唯一事实源在主仓库 doc/功能/使用条款/（版本矩阵见该目录 index.md §二）。
改条款先改那里，再重新运行本脚本；不要直接改 terms/ 下的 HTML。

Markdown 只支持条款用到的子集：# / ## / ### 标题、段落、**粗体**、*斜体*、
「- 」无序列表、「1. 」有序列表，网址与邮箱纯文本自动转链接。遇到不认识的行首标记会报错，
不会静默丢内容。
"""
import html
import pathlib
import re
import sys

SITE = pathlib.Path(__file__).resolve().parent.parent
TERMS = SITE / "terms"

VERSION = "1.0"
EFFECTIVE = (2026, 12, 15)

# 地区 -> 该地区的页面语言（按展示顺序：有约束力的在前，加拿大法语在前）。
REGIONS = [
    ("CN", ["zh-Hans", "en"]),
    ("HK", ["en", "zh-Hant"]),
    ("MO", ["zh-Hant", "en"]),
    ("TW", ["zh-Hant", "en"]),
    ("JP", ["ja", "en"]),
    ("KR", ["ko", "en"]),
    ("US", ["en"]),
    ("GB", ["en"]),
    ("CA", ["fr", "en"]),
    ("AU", ["en"]),
    ("SG", ["en"]),
    ("INTL", ["en"]),
]

# 每个 (地区, 语言) 页面的性质：binding 有约束力 / equal 与另一语言同等有约束力 / ref 参考译文
# 依据 doc/功能/使用条款/index.md §二 版本矩阵。ref 的值 = 以哪个语言版本为准。
BINDING = {
    "CN": {"zh-Hans": "binding", "en": ("ref", "zh-Hans")},
    "HK": {"en": "binding", "zh-Hant": ("ref", "en")},
    "MO": {"zh-Hant": "binding", "en": ("ref", "zh-Hant")},
    "TW": {"zh-Hant": "binding", "en": ("ref", "zh-Hant")},
    "JP": {"ja": "binding", "en": ("ref", "ja")},
    "KR": {"ko": "binding", "en": ("ref", "ko")},
    "US": {"en": "binding"},
    "GB": {"en": "binding"},
    "CA": {"fr": ("equal", "en"), "en": ("equal", "fr")},
    "AU": {"en": "binding"},
    "SG": {"en": "binding"},
    "INTL": {"en": "binding"},
}

LANG_NAMES = {
    "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "en": "English",
    "ja": "日本語", "ko": "한국어", "fr": "Français",
}

REGION_NAMES = {
    "zh-Hans": ["中国大陆", "香港", "澳门", "台湾", "日本", "韩国", "美国", "英国", "加拿大", "澳大利亚", "新加坡", "国际通用"],
    "zh-Hant": ["中國大陸", "香港", "澳門", "台灣", "日本", "韓國", "美國", "英國", "加拿大", "澳洲", "新加坡", "國際通用"],
    "en": ["Mainland China", "Hong Kong", "Macao", "Taiwan", "Japan", "South Korea", "United States", "United Kingdom", "Canada", "Australia", "Singapore", "International"],
    "ja": ["中国本土", "香港", "マカオ", "台湾", "日本", "韓国", "米国", "英国", "カナダ", "オーストラリア", "シンガポール", "国際共通"],
    "ko": ["중국 본토", "홍콩", "마카오", "대만", "일본", "한국", "미국", "영국", "캐나다", "호주", "싱가포르", "국제 공통"],
    "fr": ["Chine continentale", "Hong Kong", "Macao", "Taïwan", "Japon", "Corée du Sud", "États-Unis", "Royaume-Uni", "Canada", "Australie", "Singapour", "International"],
}

# 页面语言 -> 品牌名、字体、界面文字
UI = {
    "zh-Hans": dict(
        brand="昨日书", fonts='"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC"',
        region="适用地区", version="版本", effective="生效日期", status="本页性质",
        date="2026 年 12 月 15 日", toc="目录", langnav="语言 / Language", allregions="全部地区版本",
        binding="本页是适用于{region}的<strong>有约束力版本</strong>。",
        equal="本页与{link}<strong>同等有约束力</strong>。",
        ref="本页是<strong>参考译文</strong>，仅为阅读方便；如有不一致，以{link}为准。",
        privacy="隐私政策", terms_all="使用条款（全部地区）", privacy_path="privacy/",
        desc="昨日书使用条款与免责声明（{region}）", title_suffix="使用条款"),
    "zh-Hant": dict(
        brand="昨日書", fonts='"PingFang TC", "PingFang SC", "Hiragino Sans GB", "Microsoft JhengHei", "Microsoft YaHei", "Noto Sans CJK SC"',
        region="適用地區", version="版本", effective="生效日期", status="本頁性質",
        date="2026 年 12 月 15 日", toc="目錄", langnav="語言 / Language", allregions="全部地區版本",
        binding="本頁是適用於{region}的<strong>有約束力版本</strong>。",
        equal="本頁與{link}<strong>同等有約束力</strong>。",
        ref="本頁是<strong>參考譯文</strong>，僅為閱讀方便；如有不一致，以{link}為準。",
        privacy="隱私政策", terms_all="使用條款（全部地區）", privacy_path="privacy/zh-Hant/",
        desc="昨日書使用條款與免責聲明（{region}）", title_suffix="使用條款"),
    "en": dict(
        brand="Yesterbook", fonts="",
        region="Region", version="Version", effective="Effective date", status="Status of this page",
        date="December 15, 2026", toc="Contents", langnav="Language", allregions="All regional versions",
        binding="This page is the <strong>binding version</strong> for {region}.",
        equal="This version and the {link} version are <strong>equally binding</strong>.",
        ref="This page is a <strong>reference translation</strong> provided for convenience only. If there is any inconsistency, the {link} version prevails.",
        privacy="Privacy Policy", terms_all="Terms of Use (all regions)", privacy_path="privacy/en/",
        desc="Yesterbook Terms of Use and Disclaimer ({region})", title_suffix="Terms of Use"),
    "ja": dict(
        brand="昨日の書", fonts='"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC"',
        region="適用地域", version="バージョン", effective="施行日", status="このページの位置づけ",
        date="2026年12月15日", toc="目次", langnav="言語 / Language", allregions="すべての地域版",
        binding="このページは{region}向けの<strong>正本</strong>です。",
        equal="このページと{link}版は<strong>同等の効力</strong>を有します。",
        ref="このページは便宜のための<strong>参考訳</strong>です。内容に相違がある場合は{link}版が優先します。",
        privacy="プライバシーポリシー", terms_all="利用規約（すべての地域）", privacy_path="privacy/ja/",
        desc="昨日の書 利用規約・免責事項（{region}）", title_suffix="利用規約"),
    "ko": dict(
        brand="어제의 책", fonts='"Apple SD Gothic Neo", "Malgun Gothic", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC"',
        region="적용 지역", version="버전", effective="시행일", status="이 페이지의 성격",
        date="2026년 12월 15일", toc="목차", langnav="언어 / Language", allregions="모든 지역 버전",
        binding="이 페이지는 {region}에 적용되는 <strong>구속력 있는 버전</strong>입니다.",
        equal="이 페이지와 {link} 버전은 <strong>동등한 효력</strong>을 가집니다.",
        ref="이 페이지는 편의를 위한 <strong>참고용 번역</strong>입니다. 내용이 서로 다를 경우 {link} 버전이 우선합니다.",
        privacy="개인정보 처리방침", terms_all="이용약관(모든 지역)", privacy_path="privacy/ko/",
        desc="어제의 책 이용약관 및 면책 고지({region})", title_suffix="이용약관"),
    "fr": dict(
        brand="Yesterbook", fonts="",
        region="Région", version="Version", effective="Date d’entrée en vigueur", status="Portée de cette page",
        date="15 décembre 2026", toc="Sommaire", langnav="Langue / Language", allregions="Toutes les versions régionales",
        binding="Cette page est la <strong>version qui fait foi</strong> pour {region}.",
        equal="La présente version et la version {link} <strong>font également foi</strong>.",
        ref="Cette page est une <strong>traduction de référence</strong>, fournie à titre de commodité. En cas de divergence, la version {link} prévaut.",
        privacy="Politique de confidentialité", terms_all="Conditions d’utilisation (toutes les régions)", privacy_path="privacy/fr/",
        desc="Conditions d’utilisation et avis de non-responsabilité de Yesterbook ({region})", title_suffix="Conditions d’utilisation"),
}

# 与隐私政策页同一套令牌与排版
CSS = """
  :root {
    --accent: #3D52C4; --on-accent: #FFFFFF; --brand-soft: #E9ECFB; --canvas: #F2F3F7;
    --surface: #FFFFFF; --sunken: #E9EBF1; --text: #15171F; --text-2: #555A6B; --line: #DCDFE8;
  }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --accent: #9AA6FF; --on-accent: #0E1233; --brand-soft: #1E2340; --canvas: #0C0D11;
      --surface: #16181E; --sunken: #20232B; --text: #ECEDF2; --text-2: #A3A7B5; --line: #2A2D36;
    }
  }
  :root[data-theme="dark"] {
    --accent: #9AA6FF; --on-accent: #0E1233; --brand-soft: #1E2340; --canvas: #0C0D11;
    --surface: #16181E; --sunken: #20232B; --text: #ECEDF2; --text-2: #A3A7B5; --line: #2A2D36;
  }
  * { box-sizing: border-box; }
  html { -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }
  body { margin: 0; background: var(--canvas); color: var(--text); font: 16px/1.75 -apple-system, BlinkMacSystemFont, FONTS sans-serif; overflow-wrap: anywhere; }
  a { color: var(--accent); text-underline-offset: 3px; }
  .wrap { max-width: 760px; margin: 0 auto; padding: 40px 16px 64px; }
  header.top { margin-bottom: 20px; }
  nav.lang { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 20px; font-size: 14px; }
  nav.lang a { display: inline-block; padding: 6px 12px; border-radius: 999px; background: var(--surface); border: 1px solid var(--line); color: var(--text); text-decoration: none; min-height: 32px; }
  nav.lang a[aria-current="page"] { background: var(--accent); border-color: var(--accent); color: var(--on-accent); font-weight: 600; }
  .eyebrow { color: var(--accent); font-weight: 600; font-size: 14px; letter-spacing: .08em; margin: 0 0 6px; }
  h1 { font-size: 30px; line-height: 1.3; margin: 0 0 10px; letter-spacing: -.01em; }
  dl.facts { background: var(--brand-soft); border-radius: 16px; padding: 16px 22px; margin: 0 0 24px; display: grid; grid-template-columns: max-content 1fr; gap: 4px 16px; font-size: 15px; }
  dl.facts dt { color: var(--text-2); }
  dl.facts dd { margin: 0; }
  .lead { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 18px 22px; margin: 0 0 24px; }
  .lead p:last-child { margin-bottom: 0; }
  nav.toc { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 16px 22px; margin-bottom: 24px; }
  nav.toc h2 { font-size: 15px; margin: 0 0 6px; color: var(--text-2); font-weight: 600; }
  nav.toc ol { margin: 0; padding: 0; list-style: none; columns: 2; column-gap: 28px; }
  nav.toc li { break-inside: avoid; font-size: 15px; margin: 0; }
  section { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 22px 22px 12px; margin-bottom: 16px; scroll-margin-top: 16px; }
  h2 { font-size: 21px; line-height: 1.4; margin: 0 0 12px; }
  h3 { font-size: 17px; margin: 18px 0 6px; }
  p, ul, ol { margin: 0 0 12px; }
  ul, ol { padding-left: 1.3em; }
  li + li { margin-top: 4px; }
  footer { color: var(--text-2); font-size: 14px; text-align: center; margin-top: 32px; }
  footer p { margin: 4px 0; }
  footer a { color: var(--text-2); }
  @media (max-width: 560px) {
    .wrap { padding-top: 28px; }
    h1 { font-size: 26px; }
    nav.toc ol { columns: 1; }
    section, .lead, nav.toc, dl.facts { padding-left: 16px; padding-right: 16px; }
    dl.facts { grid-template-columns: 1fr; gap: 0; }
    dl.facts dd { margin-bottom: 8px; }
  }
  @media print { body { background: #fff; color: #000; } section, nav.toc, .lead, dl.facts { border: none; background: none; } }
"""

URL_RE = re.compile(r"https?://[^\s<>\"'*，。；、）)（(]+")
MAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def inline(text):
    """行内：转义 → 网址 / 邮箱转链接 → **粗体** → *斜体*。"""
    s = html.escape(text, quote=False)

    def url_sub(m):
        u = m.group(0)
        tail = ""
        while u and u[-1] in ".,;:!?":
            tail = u[-1] + tail
            u = u[:-1]
        return f'<a href="{u}" rel="noopener">{u}</a>{tail}'

    s = URL_RE.sub(url_sub, s)
    # 邮箱：跳过已经落在 <a ...>…</a> 里的（网址里不会有 @，保险起见按片段处理）
    parts = re.split(r"(<a [^>]*>.*?</a>)", s)
    parts = [p if p.startswith("<a ") else MAIL_RE.sub(lambda m: f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>', p) for p in parts]
    s = "".join(parts)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", s)
    if "*" in s:
        raise ValueError(f"行内还有没处理的 * 标记：{text[:80]}")
    return s


def parse(md_text, name):
    """返回 (h1, intro_blocks, sections)；sections = [(h2文字, [块…])]。块 = (kind, payload)。"""
    lines = md_text.split("\n")
    h1 = None
    intro, sections = [], []
    cur = intro
    i = 0
    n = len(lines)
    para = []

    def flush_para():
        nonlocal para
        if para:
            cur.append(("p", " ".join(para)))
            para = []

    while i < n:
        line = lines[i].rstrip()
        i += 1
        if not line.strip():
            flush_para()
            continue
        if line.startswith("# "):
            flush_para()
            if h1 is not None:
                raise ValueError(f"{name}: 出现第二个一级标题")
            h1 = line[2:].strip()
        elif line.startswith("## "):
            flush_para()
            cur = []
            sections.append((line[3:].strip(), cur))
        elif line.startswith("### "):
            flush_para()
            cur.append(("h3", line[4:].strip()))
        elif line.startswith("- "):
            flush_para()
            items = [line[2:].strip()]
            while i < n and lines[i].startswith("- "):
                items.append(lines[i][2:].strip())
                i += 1
            cur.append(("ul", items))
        elif re.match(r"^\d+\. ", line):
            flush_para()
            start = int(re.match(r"^(\d+)\. ", line).group(1))
            items = [re.sub(r"^\d+\. ", "", line).strip()]
            while i < n and re.match(r"^\d+\. ", lines[i]):
                items.append(re.sub(r"^\d+\. ", "", lines[i]).strip())
                i += 1
            cur.append(("ol", (start, items)))
        elif line[0] in "#>|`" or line.startswith(("  ", "\t", "---", "* ", "+ ")):
            raise ValueError(f"{name}: 第 {i} 行用了不支持的 Markdown 写法：{line[:60]}")
        else:
            para.append(line.strip())
    flush_para()
    if h1 is None:
        raise ValueError(f"{name}: 没有一级标题")
    return h1, intro, sections


def render_blocks(blocks, indent="  "):
    out = []
    for kind, payload in blocks:
        if kind == "p":
            out.append(f"{indent}<p>{inline(payload)}</p>")
        elif kind == "h3":
            out.append(f"{indent}<h3>{inline(payload)}</h3>")
        elif kind == "ul":
            out.append(f"{indent}<ul>")
            out += [f"{indent}  <li>{inline(t)}</li>" for t in payload]
            out.append(f"{indent}</ul>")
        elif kind == "ol":
            start, items = payload
            attr = f' start="{start}"' if start != 1 else ""
            out.append(f"{indent}<ol{attr}>")
            out += [f"{indent}  <li>{inline(t)}</li>" for t in items]
            out.append(f"{indent}</ol>")
    return "\n".join(out)


VERSION_LINE = re.compile(r"^(版本|バージョン|버전|Version)\s*1\.0\b")


def page_url(region, lang):
    return f"{region.lower()}/{lang}/"


def build_page(region, lang, md_path):
    ui = UI[lang]
    h1, intro, sections = parse(md_path.read_text(encoding="utf-8"), md_path.name)
    # 页首「版本 1.0 · 适用地区 · 生效日期」那一行由顶部信息框代替，避免重复
    if intro and intro[0][0] == "p" and VERSION_LINE.match(intro[0][1]):
        intro = intro[1:]
    ridx = [r for r, _ in REGIONS].index(region)
    rname = REGION_NAMES[lang][ridx]
    langs = dict(REGIONS)[region]

    kind = BINDING[region][lang]
    if kind == "binding":
        status = ui["binding"].format(region=rname)
    else:
        k, other = kind
        link = f'<a href="../{other}/" lang="{other}" hreflang="{other}">{LANG_NAMES[other]}</a>'
        status = ui[k].format(link=link)

    nav = "\n".join(
        f'  <a href="../{l}/" lang="{l}" hreflang="{l}"' + (' aria-current="page"' if l == lang else "") + f">{LANG_NAMES[l]}</a>"
        if l != lang else
        f'  <a href="./" lang="{l}" hreflang="{l}" aria-current="page">{LANG_NAMES[l]}</a>'
        for l in langs
    )
    nav += f'\n  <a href="../../" lang="{lang}">{html.escape(ui["allregions"])}</a>'

    toc = "\n".join(f'    <li><a href="#s{n}">{inline(t)}</a></li>' for n, (t, _) in enumerate(sections, 1))
    secs = []
    for n, (t, blocks) in enumerate(sections, 1):
        secs.append(f'<section id="s{n}">\n  <h2>{inline(t)}</h2>\n{render_blocks(blocks)}\n</section>')
    lead = ""
    if intro:
        lead = f'<div class="lead">\n{render_blocks(intro)}\n</div>\n\n'

    title = f'{ui["brand"]} · {ui["title_suffix"]} · {rname}'
    fonts = ui["fonts"] + ", " if ui["fonts"] else ""
    css = CSS.replace("FONTS ", fonts)
    privacy_href = "../../../" + ui["privacy_path"]
    return f"""<!doctype html>
<!--
  {ui['brand']} · {ui['title_suffix']}（{REGION_NAMES['zh-Hans'][ridx]} / {lang}）
  本页由 tools/build_terms.py 从条款 Markdown 原文生成，请勿手改。
  条款原文的唯一事实源在主仓库 doc/功能/使用条款/条款原文/{region}.{lang}.md；改条款先改那里，再重新生成。
  零外联：不引用任何外部字体 / 脚本 / 统计，整页单文件。
-->
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="index, follow">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(ui['desc'].format(region=rname))}">
<style>{css}</style>
</head>
<body>
<div class="wrap">

<nav class="lang" aria-label="{ui['langnav']}">
{nav}
</nav>

<header class="top">
  <p class="eyebrow">{ui['brand']}</p>
  <h1>{inline(h1)}</h1>
</header>

<dl class="facts">
  <dt>{ui['region']}</dt><dd>{rname}</dd>
  <dt>{ui['version']}</dt><dd>{VERSION}</dd>
  <dt>{ui['effective']}</dt><dd>{ui['date']}</dd>
  <dt>{ui['status']}</dt><dd>{status}</dd>
</dl>

{lead}<nav class="toc" aria-label="{ui['toc']}">
  <h2>{ui['toc']}</h2>
  <ol>
{toc}
  </ol>
</nav>

{chr(10).join(secs)}

<footer>
  <p><a href="../../">{html.escape(ui['terms_all'])}</a> · <a href="{privacy_href}">{html.escape(ui['privacy'])}</a></p>
  <p>© 2026 {ui['brand']}</p>
</footer>

</div>
</body>
</html>
"""


INDEX_JS = """
  // 只按浏览器语言给每个地区里「最合适的语言」加高亮；不跳转、不猜地区（地区无法从浏览器可靠得知）。
  (function () {
    var langs = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || "en"];
    function norm(l) {
      l = String(l).toLowerCase();
      if (/^zh-(hant|tw|hk|mo)/.test(l)) return "zh-Hant";
      if (l.indexOf("zh") === 0) return "zh-Hans";
      return l.split("-")[0];
    }
    var wanted = [];
    for (var i = 0; i < langs.length; i++) wanted.push(norm(langs[i]));
    var rows = document.querySelectorAll("[data-region]");
    for (var r = 0; r < rows.length; r++) {
      var links = rows[r].querySelectorAll("a[data-lang]");
      var pick = null;
      for (var w = 0; w < wanted.length && !pick; w++) {
        for (var k = 0; k < links.length; k++) if (links[k].getAttribute("data-lang") === wanted[w]) { pick = links[k]; break; }
      }
      if (pick) pick.classList.add("pref");
    }
  })();
"""

INDEX_CSS_EXTRA = """
  h1 { font-size: 28px; }
  .titles { margin: 0 0 10px; padding: 0; list-style: none; color: var(--text-2); font-size: 15px; display: flex; flex-wrap: wrap; gap: 2px 14px; }
  .intro { margin: 0 0 20px; }
  .intro p { margin: 0 0 8px; }
  ul.regions { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
  ul.regions > li { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 14px 18px; margin: 0; }
  .rname { font-weight: 600; margin: 0 0 8px; }
  .rname small { color: var(--text-2); font-weight: 400; margin-left: 8px; font-size: 14px; }
  .langs { display: flex; flex-wrap: wrap; gap: 8px; }
  .langs a { display: inline-flex; flex-direction: column; padding: 8px 14px; border-radius: 12px; background: var(--sunken); border: 1px solid var(--line); color: var(--text); text-decoration: none; min-height: 44px; justify-content: center; }
  .langs a .tag { font-size: 12px; color: var(--text-2); }
  .langs a.pref { background: var(--brand-soft); border-color: var(--accent); }
  .langs a.pref .tag { color: var(--accent); }
"""

TAGS = {
    "binding": "有约束力 · Binding",
    "equal": "同等有约束力 · Equally binding",
    "ref": "参考译文 · Reference",
}


def build_index():
    items = []
    for idx, (region, langs) in enumerate(REGIONS):
        zh, en = REGION_NAMES["zh-Hans"][idx], REGION_NAMES["en"][idx]
        links = []
        for l in langs:
            kind = BINDING[region][l]
            k = kind if isinstance(kind, str) else kind[0]
            links.append(
                f'<a href="{page_url(region, l)}" lang="{l}" hreflang="{l}" data-lang="{l}">'
                f'<span>{LANG_NAMES[l]}</span><span class="tag">{TAGS[k]}</span></a>'
            )
        items.append(
            f'  <li data-region="{region}">\n'
            f'    <p class="rname">{zh}<small lang="en">{en}</small></p>\n'
            f'    <div class="langs">{"".join(links)}</div>\n'
            f'  </li>'
        )
    css = CSS.replace("FONTS ", '"PingFang SC", "PingFang TC", "Hiragino Sans", "Apple SD Gothic Neo", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", ') + INDEX_CSS_EXTRA
    return f"""<!doctype html>
<!--
  昨日书 · 使用条款（地区选择页）
  本页由 tools/build_terms.py 生成，请勿手改；版本矩阵见主仓库 doc/功能/使用条款/index.md §二。
  零外联：不引用任何外部字体 / 脚本 / 统计。
-->
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="index, follow">
<title>昨日书 · Yesterbook · 使用条款 / Terms of Use</title>
<meta name="description" content="昨日书使用条款与免责声明：请选择你的 App Store 地区。Yesterbook Terms of Use: choose your App Store region.">
<style>{css}</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <p class="eyebrow">昨日书 · Yesterbook</p>
  <h1>使用条款</h1>
  <ul class="titles">
    <li lang="en">Terms of Use</li>
    <li lang="zh-Hant">使用條款</li>
    <li lang="ja">利用規約</li>
    <li lang="ko">이용약관</li>
    <li lang="fr">Conditions d’utilisation</li>
  </ul>
  <p class="meta" style="color:var(--text-2);font-size:14px;margin:0">版本 / Version {VERSION} · 生效日期 / Effective 2026-12-15</p>
</header>

<div class="intro">
  <p lang="zh-Hans">请选择你的 App Store 所在国家或地区对应的版本。每个地区的版本不同；标明「有约束力」的是适用于该地区的正式文本，「参考译文」仅为阅读方便，内容不一致时以有约束力的版本为准。</p>
  <p lang="en">Please choose the version for your App Store country or region. The versions differ by region. A version marked “Binding” is the authoritative text for that region; a “Reference” translation is provided for convenience only, and if there is any inconsistency the binding version prevails.</p>
</div>

<ul class="regions">
{chr(10).join(items)}
</ul>

<footer>
  <p><a href="../privacy/">隐私政策 / Privacy Policy</a></p>
  <p>© 2026 昨日书 Yesterbook</p>
</footer>

</div>
<script>{INDEX_JS}</script>
</body>
</html>
"""


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = pathlib.Path(sys.argv[1]).expanduser()
    if not src.is_dir():
        sys.exit(f"找不到条款原文目录：{src}")
    expected = {f"{r}.{l}.md" for r, ls in REGIONS for l in ls}
    found = {p.name for p in src.glob("*.md")}
    if expected - found:
        sys.exit(f"缺少条款原文：{sorted(expected - found)}")
    if found - expected:
        sys.exit(f"目录里有脚本不认识的条款文件（先更新脚本里的 REGIONS / BINDING）：{sorted(found - expected)}")
    count = 0
    for region, langs in REGIONS:
        for lang in langs:
            out = TERMS / region.lower() / lang / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(build_page(region, lang, src / f"{region}.{lang}.md"), encoding="utf-8")
            count += 1
    (TERMS / "index.html").write_text(build_index(), encoding="utf-8")
    print(f"已生成 {count} 个条款页 + terms/index.html")


if __name__ == "__main__":
    main()
