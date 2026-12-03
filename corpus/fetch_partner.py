#!/usr/bin/env python3
"""解析 1957—1970 巴菲特合伙事业信件（Buffett Partnership Letters）。

来源：Internet Archive 藏书 buffett-partnership-letters.pdf（Whitney Tilson 整理本，140 页）。
官网无此批信件——伯克希尔官网索引从 1977 年开始。

切分依据：1957/1958/1959 三封用「19XX Letter」标题；1960 起每封用右对齐日期行
（"BUFFETT PARTNERSHIP, LTD." 抬头下）。产出 corpus/partner/{id}.json。
"""
import os, re, sys, json, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
sys.path.insert(0, BASE)
from fetch import clean_lines, paragraphize  # 复用清洗与分段规则

RAW = os.path.join(BASE, "raw_partner", "buffett-partnership-letters.pdf")
OUT = os.path.join(BASE, "partner")
MANIFEST = os.path.join(ROOT, "partner_manifest.json")
os.makedirs(OUT, exist_ok=True)

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}

DATE_LINE = re.compile(
    r"^\s*(%s)\s+(\d{1,2}),\s*(19\d\d)\s*$" % "|".join(MONTHS))
MONTH_YEAR_LINE = re.compile(r"^\s*(%s),\s*(19\d\d)\s*$" % "|".join(MONTHS))
YEAR_TITLE = re.compile(r"^\s+(19[5-7]\d)\s+Letter\s*$")


def extract():
    r = subprocess.run(["pdftotext", "-layout", RAW, "-"], capture_output=True, timeout=180)
    return r.stdout.decode("utf-8", "ignore")


def dates_in(chunk):
    """整行只有日期才算（正文里提到的日期、表格里的日期都不算）。"""
    out = []
    for ln in chunk:
        m = DATE_LINE.match(ln)
        if m:
            out.append((int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))))
            continue
        m = MONTH_YEAR_LINE.match(ln)
        if m:
            out.append((int(m.group(2)), MONTHS[m.group(1)], 0))
    return out


def split_letters(text):
    lines = text.split("\n")
    marks = []
    for i, ln in enumerate(lines):
        m = DATE_LINE.match(ln) or MONTH_YEAR_LINE.match(ln)
        if m and (i == 0 or not lines[i - 1].strip().startswith(("The", "In", "Our"))):
            marks.append((i, None))
            continue
        if YEAR_TITLE.match(ln):
            marks.append((i, None))
    # 合并距离过近的标记（同一封信的标题 + 抬头日期）
    merged = []
    for idx, _ in marks:
        if merged and idx - merged[-1] < 12:
            continue
        merged.append(idx)
    blocks = []
    for j, idx in enumerate(merged):
        end = merged[j + 1] if j + 1 < len(merged) else len(lines)
        chunk = lines[idx:end]
        ds = dates_in(chunk)
        title = ""
        for ln in chunk[:8]:
            t = YEAR_TITLE.match(ln)
            if t:
                title = f"{t.group(1)} 年度信"
                break
        if ds:
            # 落款在末尾，取最后一个日期
            y, mo, d = ds[-1]
            key = f"{y}{mo:02d}{d:02d}" if d else f"{y}{mo:02d}00"
            # 「1961 Letter」这类标题放在次年 1—2 月写的年报上，属正常；
            # 若日期在年中而标题年份与之不符，说明原书标题错标，改用日期。
            if title and str(y) == title[:4]:
                label = title
            elif title and mo <= 2 and str(y - 1) == title[:4]:
                label = title
            elif d:
                label = f"{y}-{mo:02d}-{d:02d}"
            else:
                label = f"{y} 年中报（{mo} 月）" if 5 <= mo <= 8 else f"{y} 年 {mo} 月"
        else:
            if not title:
                continue
            key = title[:4] + "Y"
            label = title
        blocks.append((key, label, chunk))
    return blocks


def main():
    text = extract()
    blocks = split_letters(text)
    print(f"切出 {len(blocks)} 块")
    items, total_p, total_w = [], 0, 0
    seen = {}
    for key, label, chunk in blocks:
        paras = paragraphize(clean_lines("\n".join(chunk)))
        # 去掉只含抬头/地址的短段
        paras = [p for p in paras if len(p) >= 40]
        if len(paras) < 3:
            print(f"  !! {key} 仅 {len(paras)} 段，跳过")
            continue
        n = seen[key] = seen.get(key, 0) + 1
        uid = key if n == 1 else f"{key}-{n}"
        data = {"id": uid, "label": label, "source_type": "partner_letter",
                "paragraphs": [{"id": f"p{i+1:03d}", "text": p} for i, p in enumerate(paras)]}
        json.dump(data, open(os.path.join(OUT, f"{uid}.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        w = sum(len(p.split()) for p in paras)
        items.append({"id": uid, "label": label, "paragraphs": len(paras), "words": w})
        total_p += len(paras)
        total_w += w
        print(f"  {uid:12s} {label:14s} paras={len(paras):3d} words={w:5d}")

    manifest = {"source": "Buffett Partnership Letters 1957-1970",
                "provenance": "Internet Archive: buffett-partnership-letters.pdf（Whitney Tilson 整理本，140 页）",
                "anchor_scheme": "?p=YYYYMMDD#pNNN",
                "letters": len(items), "paragraphs": total_p, "words": total_w,
                "items": items}
    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n合计 {len(items)} 封 / {total_p} 段 / {total_w} 词")
    print(f"manifest -> {MANIFEST}")


if __name__ == "__main__":
    main()
