#!/usr/bin/env python3
"""为全部语料建倒排索引，按词条首字符分片，供纯静态站前端检索。

语料两批：
  letters/  1977—2024 致股东信（48 封）
  partner/  1957—1970 合伙事业信件（23 封）

posting 格式 "C:num"，C 是 doc 在 meta.docs 里的单字符编码（chr(33+i)），num 是段号。
"""
import os, re, json, glob

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
SITE = os.path.join(ROOT, "site")
OUT = os.path.join(SITE, "corpus", "index")
os.makedirs(OUT, exist_ok=True)

STOP = set("""a an the and or but if then than that this these those of to in on at by for with from
as is are was were be been being it its it's we our us you your they their them he she his her him
i me my not no nor so such do does did done have has had having will would can could should may might
must shall about into over under between during before after above below up down out off again further
once here there when where why how all any both each few more most other some only own same very too
also just now new one two three per cent year years million billion""".split())

WORD = re.compile(r"[a-z][a-z'\-]{1,}")


def collect_docs():
    docs = []
    for f in sorted(glob.glob(os.path.join(BASE, "letters", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        docs.append({"kind": "letter", "key": str(d["year"]),
                     "label": f"{d['year']} 年信",
                     "path": f"letters/{d['year']}.json",
                     "paragraphs": d["paragraphs"]})
    for f in sorted(glob.glob(os.path.join(BASE, "partner", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        docs.append({"kind": "partner", "key": d["id"],
                     "label": d.get("label") or d["id"],
                     "path": f"partner/{d['id']}.json",
                     "paragraphs": d["paragraphs"]})
    return docs


def shard_of(term):
    c = term[0]
    return c if c.isalpha() else "_"


def main():
    docs = collect_docs()
    codes = {i: chr(33 + i) for i in range(len(docs))}
    meta_docs = {codes[i]: {"kind": d["kind"], "key": d["key"],
                            "label": d["label"], "path": d["path"]}
                 for i, d in enumerate(docs)}

    postings, df = {}, {}
    for i, d in enumerate(docs):
        c = codes[i]
        for p in d["paragraphs"]:
            seen = set()
            for w in WORD.findall(p["text"].lower()):
                w = w.strip("'-")
                if len(w) < 2 or w in STOP:
                    continue
                postings.setdefault(w, []).append(f"{c}:{p['id'][1:]}")
                seen.add(w)
            for w in seen:
                df[w] = df.get(w, 0) + 1

    shards = {}
    for term, plist in postings.items():
        shards.setdefault(shard_of(term), {})[term] = plist

    total = 0
    for name, obj in shards.items():
        with open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        total += os.path.getsize(os.path.join(OUT, f"{name}.json"))

    meta = {"docs": meta_docs,
            "doc_count": len(docs),
            "letter_count": sum(1 for d in docs if d["kind"] == "letter"),
            "partner_count": sum(1 for d in docs if d["kind"] == "partner"),
            "paragraphs": sum(len(d["paragraphs"]) for d in docs),
            "words": sum(sum(len(p["text"].split()) for p in d["paragraphs"]) for d in docs),
            "terms": len(postings), "postings": sum(len(v) for v in postings.values()),
            "shards": sorted(shards.keys()), "bytes": total,
            "stopwords": sorted(STOP),
            "note": "posting = <docCode>:<paragraphNumber>; docCode 查 meta.docs"}
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"文档 {len(docs)}（信 {meta['letter_count']} / 合伙 {meta['partner_count']}）"
          f" / {meta['paragraphs']} 段 / {meta['words']} 词")
    print(f"词条 {len(postings)} / posting {meta['postings']} / 分片 {len(shards)} / "
          f"合计 {total/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
