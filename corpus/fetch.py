#!/usr/bin/env python3
"""抓取伯克希尔官网 1977-2024 致股东信全文，清洗、分段、编号，产出 corpus + manifest。

用法：python3 corpus/fetch.py [--force]
只依赖标准库 + 系统 pdftotext（poppler）。

已知的官网结构坑（2026-12 实测）：
- 1977-1997 正文在 <PRE> 里，但 1990 用 <P>，1997 把正文拆成 11 个 <PRE> 块
- 1998-2003 的 {y}.html 只是「格式说明页」，真实内容在 {y}pdf.pdf 或 {y}htm.html
- 2004 起统一为 {y}ltr.pdf
"""
import os, re, json, html, subprocess, sys, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw")
OUT = os.path.join(BASE, "letters")
MANIFEST = os.path.join(os.path.dirname(BASE), "corpus_manifest.json")
SRC = "https://www.berkshirehathaway.com/letters"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

os.makedirs(RAW, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

YEARS = list(range(1977, 2025))


def fetch_bytes(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def candidates(y):
    """按可能性排列的候选地址。"""
    if y <= 2003:
        return [f"{SRC}/{y}.html", f"{SRC}/{y}ltr.pdf", f"{SRC}/{y}htm.html", f"{SRC}/{y}pdf.pdf"]
    return [f"{SRC}/{y}ltr.pdf", f"{SRC}/{y}.html"]


POINTER = re.compile(r"IMPORTANT NOTE|is being presented in both HTML and PDF", re.I)


def resolve(y):
    """返回 (bytes, 实际url, 扩展名)。自动穿过 1998-2003 的说明页。"""
    seen = set()
    queue = candidates(y)
    while queue:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            data = fetch_bytes(url)
        except Exception:
            continue
        if len(data) < 1200:
            continue
        head = data[:4000].decode("utf-8", "ignore")
        if url.endswith(".html") and POINTER.search(head):
            links = re.findall(r'HREF="([^"]+)"', head, re.I)
            for l in links:
                if re.search(r"\.(pdf|html?)$", l, re.I) and not l.startswith("http"):
                    queue.insert(0, f"{SRC}/{l.lstrip('./')}")
            continue
        ext = "pdf" if url.lower().endswith(".pdf") or data[:4] == b"%PDF" else "html"
        return data, url, ext
    return None, None, None


def decode_html(data):
    m = re.search(rb'charset=["\']?([\w-]+)', data[:2000], re.I)
    encs = []
    if m:
        encs.append(m.group(1).decode("ascii", "ignore"))
    encs += ["utf-8", "cp1252", "latin-1"]
    for e in encs:
        try:
            s = data.decode(e)
            if "\ufffd" not in s[:6000]:
                return s
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("latin-1", "ignore")


def _strip_tags(fragment):
    """块级标签替换为换行，行内标签去除。"""
    t = re.sub(r"</?(P|BR|DIV|TR|TABLE|CENTER|H[1-6]|LI|PRE)\b[^>]*>", "\n", fragment, flags=re.I)
    t = re.sub(r"</?(TD|TH)\b[^>]*>", " ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    return t.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")


def html_to_text(data):
    s = decode_html(data).replace("\ufffd", "'")
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.S)

    full = _strip_tags(s)
    pres = re.findall(r"<PRE[^>]*>(.*?)</PRE>", s, re.S | re.I)
    pre_text = _strip_tags("\n".join(pres)) if pres else ""
    # 只有当 PRE 占据了整页文本的主体时才用它——1990/1997 的 PRE 只是财务表格，
    # 正文在 <P> 里，按绝对长度判断会把正文整段丢掉（2026-12 踩过的坑）。
    if pre_text and len(pre_text) >= 0.55 * max(len(full), 1):
        return pre_text
    return full


def pdf_to_text(path):
    try:
        out = subprocess.run(["pdftotext", "-layout", path, "-"],
                             capture_output=True, timeout=120)
        return out.stdout.decode("utf-8", "ignore")
    except Exception:
        return ""


DOT_LEADER = re.compile(r"[.\u2026]{6,}")
PAGE_NO = re.compile(r"^\s*\d{1,3}\s*$")


def looks_like_table_row(line):
    if DOT_LEADER.search(line) and len(line) > 40:
        return True
    t = line.strip()
    if len(t) < 25:
        return False
    digits = sum(c.isdigit() or c in "().,%$" for c in t)
    return digits / len(t) > 0.45


def clean_lines(text):
    lines = []
    for ln in text.split("\n"):
        ln = ln.rstrip()
        if PAGE_NO.match(ln):
            continue
        if looks_like_table_row(ln):
            continue
        if DOT_LEADER.search(ln):
            ln = DOT_LEADER.sub(" ", ln)
        lines.append(ln)
    return lines


END_PUNCT = tuple(".!?:\"')]")


def paragraphize(lines):
    paras, buf = [], []
    for ln in lines:
        if not ln.strip():
            if buf:
                paras.append(" ".join(buf))
                buf = []
            continue
        s = ln.strip()
        if buf and buf[-1].endswith(END_PUNCT):
            paras.append(" ".join(buf))
            buf = [s]
        else:
            buf.append(s)
    if buf:
        paras.append(" ".join(buf))
    out = []
    for p in paras:
        p = re.sub(r"\s{2,}", " ", p).strip()
        p = re.sub(r"(\w)-\s+(\w)", r"\1\2", p)
        if len(p) >= 30 and not re.match(r"^[-=_*]{3,}", p):
            out.append(p)
    return out


def build_year(y, force=False):
    rec = {"year": y, "source_type": "letter", "lang": "en",
           "anchor_scheme": "year+para", "url": candidates(y)[0]}
    rpath = os.path.join(RAW, f"{y}.txt")
    meta = os.path.join(RAW, f"{y}.meta.json")
    if os.path.exists(rpath) and os.path.exists(meta) and not force:
        text = open(rpath, encoding="utf-8").read()
        rec.update(json.load(open(meta, encoding="utf-8")))
        rec["fetch_status"] = "cached"
    else:
        data, url, ext = resolve(y)
        if data is None:
            rec["fetch_status"] = "FAIL 无可用地址"
            return rec
        rec["url"] = url
        rec["format"] = ext
        if ext == "pdf":
            p = os.path.join(RAW, f"{y}.pdf")
            with open(p, "wb") as f:
                f.write(data)
            text = pdf_to_text(p)
        else:
            text = html_to_text(data)
        open(rpath, "w", encoding="utf-8").write(text)
        rec["fetch_status"] = f"ok {len(data)}B"
        json.dump({k: rec[k] for k in ("url", "format")}, open(meta, "w", encoding="utf-8"))
        time.sleep(0.4)

    paras = paragraphize(clean_lines(text))
    rec["paragraphs"] = len(paras)
    rec["word_count"] = sum(len(p.split()) for p in paras)
    rec["char_count"] = sum(len(p) for p in paras)
    data = {"year": y, "url": rec["url"], "format": rec.get("format"),
            "paragraphs": [{"id": f"p{i+1:03d}", "text": p} for i, p in enumerate(paras)]}
    json.dump(data, open(os.path.join(OUT, f"{y}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return rec


def main():
    force = "--force" in sys.argv
    manifest, total_p, total_w, bad = [], 0, 0, []
    for y in YEARS:
        rec = build_year(y, force)
        manifest.append(rec)
        total_p += rec.get("paragraphs", 0)
        total_w += rec.get("word_count", 0)
        n = rec.get("paragraphs", 0)
        flag = "OK " if n > 50 else "!! "
        print(f"{flag}{y} {str(rec.get('fetch_status'))[:22]:24s} "
              f"{str(rec.get('format')):5s} paras={n:4d} words={rec.get('word_count',0):6d}")
        if n <= 50:
            bad.append(y)
    summary = {"source": "Berkshire Hathaway official shareholder letters",
               "range": "1977-2024", "letters": len(manifest),
               "paragraphs": total_p, "words": total_w,
               "anchor_scheme": "?y=YYYY#pNNN",
               "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "items": manifest}
    json.dump(summary, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n合计 {len(manifest)} 封 / {total_p} 段 / {total_w} 词")
    if bad:
        print(f"需人工检查：{bad}")


if __name__ == "__main__":
    main()
