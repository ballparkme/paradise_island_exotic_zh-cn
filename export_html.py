import csv
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

BAK_DIR = Path.home() / "Desktop/island_backup/en.lproj"
WORK_DIR = Path.home() / "Desktop/island_work"
CSV_PATH = WORK_DIR / "to_translate_html.csv"
MAP_PATH = WORK_DIR / "html_map.json"

SKIP_FILES = {"index_legal.html", "privacy_policy.html", "terms_of_service.html"}

TOKEN_RE = re.compile(
    r"(<!--.*?-->"
    r"|<style\b[^>]*>.*?</style\s*>"
    r"|<script\b[^>]*>.*?</script\s*>"
    r"|<!DOCTYPE[^>]*>"
    r"|<\?.*?\?>"
    r"|<[^>]+>)",
    re.I | re.S,
)

INLINE_TAGS = {
    "b", "strong", "i", "em", "u", "s", "strike", "del", "ins",
    "span", "font", "a", "sub", "sup", "small", "big", "code", "mark", "abbr",
}
OPEN_TAG_RE = re.compile(r"^<([a-zA-Z0-9]+)(?:\s[^>]*)?>$", re.S)
CLOSE_TAG_RE = re.compile(r"^</([a-zA-Z0-9]+)\s*>$", re.S)
SELF_CLOSE_RE = re.compile(r"^<([a-zA-Z0-9]+)(?:\s[^>]*)?/>$", re.S)
ENTITY_RE = re.compile(r"&(?:[a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);")
EN_RE = re.compile(r"[A-Za-z]")


def esc(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


def tag_info(tok: str):
    if not tok.startswith("<") or tok.startswith(("<!--", "<!", "<?")):
        return ("opaque", "")
    low = tok.lower()
    if low.startswith(("<style", "<script")):
        return ("opaque", "")
    m = SELF_CLOSE_RE.match(tok)
    if m:
        return ("self", m.group(1).lower())
    m = CLOSE_TAG_RE.match(tok)
    if m:
        return ("close", m.group(1).lower())
    m = OPEN_TAG_RE.match(tok)
    if m:
        return ("open", m.group(1).lower())
    return ("opaque", "")


def is_inline_tok(tok: str) -> bool:
    kind, name = tag_info(tok)
    return kind in ("open", "close", "self") and name in INLINE_TAGS


def has_translatable_text(chunk: str) -> bool:
    no_tags = re.sub(r"<[^>]+>", "", chunk)
    no_ent = ENTITY_RE.sub(" ", no_tags)
    return bool(EN_RE.search(no_ent))


def is_ws_or_ent(tok: str) -> bool:
    if tok.startswith("<"):
        return False
    return ENTITY_RE.sub("", tok).strip() == ""


def peel_segment(seg: str) -> tuple[str, str, str]:
    tokens = [t for t in TOKEN_RE.split(seg) if t != ""]
    prefix = []
    suffix = []

    while tokens and is_ws_or_ent(tokens[0]):
        prefix.append(tokens.pop(0))
    while tokens and is_ws_or_ent(tokens[-1]):
        suffix.insert(0, tokens.pop())

    while tokens:
        k0, n0 = tag_info(tokens[0])
        k1, n1 = tag_info(tokens[-1])
        if k0 == "open" and k1 == "close" and n0 == n1 and len(tokens) >= 2:
            depth = 0
            matched_end = False
            for idx, tk in enumerate(tokens):
                kt, nt = tag_info(tk)
                if nt == n0:
                    if kt == "open":
                        depth += 1
                    elif kt == "close":
                        depth -= 1
                        if depth == 0:
                            matched_end = (idx == len(tokens) - 1)
                            break
            if matched_end:
                prefix.append(tokens.pop(0))
                suffix.insert(0, tokens.pop())
                while tokens and is_ws_or_ent(tokens[0]):
                    prefix.append(tokens.pop(0))
                while tokens and is_ws_or_ent(tokens[-1]):
                    suffix.insert(0, tokens.pop())
                continue
        if k0 == "self":
            prefix.append(tokens.pop(0))
            while tokens and is_ws_or_ent(tokens[0]):
                prefix.append(tokens.pop(0))
            continue
        if k1 == "self":
            suffix.insert(0, tokens.pop())
            while tokens and is_ws_or_ent(tokens[-1]):
                suffix.insert(0, tokens.pop())
            continue
        break

    core = "".join(tokens)
    lm = re.match(r"^\s+", core)
    if lm:
        prefix.append(lm.group(0))
        core = core[lm.end():]
    rm = re.search(r"\s+$", core)
    if rm:
        suffix.insert(0, rm.group(0))
        core = core[:rm.start()]

    return "".join(prefix), core, "".join(suffix)


def split_html_to_parts(html_text: str):
    raw_tokens = [t for t in TOKEN_RE.split(html_text) if t != ""]
    parts = []
    buf = []

    def flush_buf():
        if not buf:
            return
        seg = "".join(buf)
        buf.clear()
        if not has_translatable_text(seg):
            parts.append({"type": "raw", "val": seg})
            return
        pre, core, suf = peel_segment(seg)
        if pre:
            parts.append({"type": "raw", "val": pre})
        if core and has_translatable_text(core):
            parts.append({"type": "text", "val": core})
        else:
            parts.append({"type": "raw", "val": core})
        if suf:
            parts.append({"type": "raw", "val": suf})

    for tok in raw_tokens:
        if tok.startswith("<"):
            if is_inline_tok(tok):
                buf.append(tok)
            else:
                flush_buf()
                parts.append({"type": "raw", "val": tok})
        else:
            buf.append(tok)
    flush_buf()
    return parts


def main():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    if CSV_PATH.exists() and "--overwrite" not in sys.argv:
        sys.exit(f"已存在 {CSV_PATH}，为防止误覆盖译文，如需重新导出请加参数 --overwrite")

    include_legal = "--include-legal" in sys.argv
    html_files = sorted(
        p for p in BAK_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in (".html", ".htm")
        and (include_legal or p.name not in SKIP_FILES)
    )
    if not html_files:
        sys.exit(f"在 {BAK_DIR} 未找到 HTML/HTM 文件")

    text_to_id = OrderedDict()
    text_files = OrderedDict()
    text_counts = OrderedDict()
    files_map = {}

    for p in html_files:
        raw = p.read_bytes()
        has_bom = raw.startswith(b"\xef\xbb\xbf")
        content = raw.decode("utf-8-sig")
        parts = split_html_to_parts(content)
        compact = []
        for item in parts:
            if item["type"] == "raw":
                if compact and compact[-1]["type"] == "raw":
                    compact[-1]["val"] += item["val"]
                else:
                    compact.append(item)
            else:
                en = item["val"]
                if en not in text_to_id:
                    tid = f"H{len(text_to_id) + 1:04d}"
                    text_to_id[en] = tid
                    text_files[en] = []
                    text_counts[en] = 0
                tid = text_to_id[en]
                if p.name not in text_files[en]:
                    text_files[en].append(p.name)
                text_counts[en] += 1
                compact.append({"type": "slot", "id": tid, "en": en})
        files_map[p.name] = {"bom": has_bom, "parts": compact}

    rows = []
    for en, tid in text_to_id.items():
        tags = " ".join(re.findall(r"<[^>]+>", en))
        rows.append([
            tid,
            ", ".join(text_files[en]),
            text_counts[en],
            tags,
            esc(en),
            "",
        ])

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "files", "count", "tags", "en", "zh"])
        w.writerows(rows)

    MAP_PATH.write_text(json.dumps(files_map, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"已扫描 {len(html_files)} 个 HTML 文件（已跳过法务页 {0 if include_legal else len(SKIP_FILES)} 个）")
    print(f"导出 {len(rows)} 条去重待译文本 -> {CSV_PATH}")
    print(f"索引文件: {MAP_PATH}（请勿手动修改）")


if __name__ == "__main__":
    main()
