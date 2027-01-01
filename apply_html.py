import csv
import json
import re
import sys
from pathlib import Path

APP_EN_DIR = Path.home() / "Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/IslandExotic2.app/en.lproj"
WORK_DIR = Path.home() / "Desktop/island_work"
MAP_PATH = WORK_DIR / "html_map.json"
WARN_PATH = WORK_DIR / "html_warnings.json"

TAG_RE = re.compile(r"<[^>]+>")
ESC_MAP = {"\\\\": "\\", "\\n": "\n", "\\r": "\r", "\\t": "\t"}
UNESC_RE = re.compile(r"\\\\|\\n|\\r|\\t")


def unesc(s: str) -> str:
    return UNESC_RE.sub(lambda m: ESC_MAP[m.group(0)], s)


def resolve_csv(args: list[str]) -> Path:
    for a in args:
        if not a.startswith("--"):
            return Path(a).expanduser()
    zh = WORK_DIR / "to_translate_html_zh.csv"
    if zh.exists():
        return zh
    return WORK_DIR / "to_translate_html.csv"


def main():
    force = "--force" in sys.argv
    csv_path = resolve_csv(sys.argv[1:])
    if not csv_path.exists():
        sys.exit(f"找不到 CSV 文件: {csv_path}")

    files_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))

    id_to_en = {}
    for fname, info in files_map.items():
        for part in info["parts"]:
            if part["type"] == "slot":
                id_to_en[part["id"]] = part["en"]

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except UnicodeDecodeError as e:
        sys.exit(f"CSV 编码不是 UTF-8（请另存为 UTF-8 CSV 后重试）: {e}")

    if not fieldnames or "id" not in fieldnames or "zh" not in fieldnames:
        sys.exit(f"CSV 缺少 id 或 zh 列，当前表头为: {fieldnames}")

    trans = {}
    warnings = []
    skipped_tags = 0
    untranslated = 0
    seen_ids = set()

    for row in rows:
        tid = (row.get("id") or "").strip()
        zh_raw = row.get("zh") or ""
        if not tid:
            continue
        if tid not in id_to_en:
            warnings.append({"id": tid, "type": "unknown_id"})
            continue
        if tid in seen_ids:
            warnings.append({"id": tid, "type": "duplicate_id"})
        seen_ids.add(tid)

        if zh_raw.strip() == "":
            untranslated += 1
            continue

        en = id_to_en[tid]
        zh = unesc(zh_raw)
        t_old = sorted(TAG_RE.findall(en))
        t_new = sorted(TAG_RE.findall(zh))
        if t_old != t_new:
            warnings.append({
                "id": tid,
                "type": "html_tag_mismatch",
                "en": en,
                "zh": zh,
                "expected": t_old,
                "got": t_new,
            })
            if not force:
                skipped_tags += 1
                continue
        trans[tid] = zh

    missing_ids = len(set(id_to_en.keys()) - seen_ids)
    if missing_ids:
        warnings.append({"type": "missing_ids_count", "count": missing_ids})

    replaced_slots = 0
    for fname, info in files_map.items():
        chunks = []
        for part in info["parts"]:
            if part["type"] == "raw":
                chunks.append(part["val"])
            else:
                tid = part["id"]
                if tid in trans:
                    chunks.append(trans[tid])
                    replaced_slots += 1
                else:
                    chunks.append(part["en"])
        content = "".join(chunks)
        enc = "utf-8-sig" if info.get("bom") else "utf-8"
        (APP_EN_DIR / fname).write_bytes(content.encode(enc))

    WARN_PATH.write_text(json.dumps(warnings, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"读取文件: {csv_path}")
    print(
        f"已译条目: {len(trans)} | 留空未译: {untranslated} | "
        f"表中缺失ID: {missing_ids} | 写回 {len(files_map)} 个 HTML（替换 {replaced_slots} 处）"
    )
    if warnings:
        print(f"注意: 跳过标签异常 {skipped_tags} 条，共 {len(warnings)} 条提醒（详见 {WARN_PATH}）：")
        for w in warnings[:20]:
            if w["type"] == "html_tag_mismatch":
                print(f"  [{w['id']}] expected={w['expected']} got={w['got']}\n    zh={w['zh']!r}")
            else:
                print(f"  {w}")
    else:
        print("校验全部通过，无异常")


if __name__ == "__main__":
    main()
