import csv
import json
import plistlib
import re
import sys
from pathlib import Path

BAK_DIR = Path.home() / "Desktop/island_backup/en.lproj"
APP_EN_DIR = Path.home() / "Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/IslandExotic2.app/en.lproj"
WORK_DIR = Path.home() / "Desktop/island_work"
MAP_PATH = WORK_DIR / "id_map.json"
OVERRIDE_PATH = WORK_DIR / "key_overrides.csv"
WARN_PATH = WORK_DIR / "apply_warnings.json"

PH_RE = re.compile(r'%(?:\d+\$)?[+-]?\d*(?:\.\d+)?(?:ll?|h)?[@diuoxXfFeEgGcCsSp%]')
STYLE_RE = re.compile(r'</?style\b[^>]*>')
ESC_MAP = {"\\\\": "\\", "\\n": "\n", "\\r": "\r", "\\t": "\t"}
UNESC_RE = re.compile(r"\\\\|\\n|\\r|\\t")


def unesc(s: str) -> str:
    return UNESC_RE.sub(lambda m: ESC_MAP[m.group(0)], s)


def resolve_csv(args: list[str]) -> Path:
    for a in args:
        if not a.startswith("--"):
            return Path(a).expanduser()
    return WORK_DIR / "to_translate_zh.csv"


def main():
    force = "--force" in sys.argv
    csv_path = resolve_csv(sys.argv[1:])
    if not csv_path.exists():
        sys.exit(f"找不到 CSV 文件: {csv_path}")

    id_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))

    orig_plists = {}
    for fname in ("InfoPlist.strings", "Localizable.strings"):
        fpath = BAK_DIR / fname
        if fpath.exists():
            orig_plists[fname] = plistlib.loads(fpath.read_bytes())
    plists = {fname: dict(data) for fname, data in orig_plists.items()}

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except UnicodeDecodeError as e:
        sys.exit(f"CSV 编码不是 UTF-8（请另存为 UTF-8 CSV 后重试）: {e}")

    if not fieldnames or "id" not in fieldnames or "zh" not in fieldnames:
        sys.exit(f"CSV 缺少 id 或 zh 列，当前表头为: {fieldnames}")

    seen_ids = set()
    translated_ids = 0
    untranslated_ids = 0
    same_as_en = 0
    skipped_ph = 0
    skipped_style = 0
    replaced_keys = {fname: 0 for fname in plists}
    warnings = []
    samples = []

    for row in rows:
        tid = (row.get("id") or "").strip()
        zh_raw = row.get("zh") or ""
        if not tid:
            continue
        if tid not in id_map:
            warnings.append({"id": tid, "type": "unknown_id"})
            continue
        if tid in seen_ids:
            warnings.append({"id": tid, "type": "duplicate_id"})
        seen_ids.add(tid)

        if zh_raw.strip() == "":
            untranslated_ids += 1
            continue

        info = id_map[tid]
        fname = info["file"]
        en = info["en"]
        zh = unesc(zh_raw)

        if zh == en:
            same_as_en += 1

        p_old = sorted(PH_RE.findall(en))
        p_new = sorted(PH_RE.findall(zh))
        if p_old != p_new:
            warnings.append({
                "id": tid, "file": fname, "type": "placeholder_mismatch",
                "en": en, "zh": zh, "expected": p_old, "got": p_new,
            })
            if not force:
                skipped_ph += 1
                continue

        s_old = sorted(STYLE_RE.findall(en))
        s_new = sorted(STYLE_RE.findall(zh))
        if s_old != s_new:
            warnings.append({
                "id": tid, "file": fname, "type": "style_tag_mismatch",
                "en": en, "zh": zh, "expected": s_old, "got": s_new,
            })
            if not force:
                skipped_style += 1
                continue

        if en.count("\n") != zh.count("\n"):
            warnings.append({
                "id": tid, "file": fname, "type": "newline_diff",
                "en": en, "zh": zh,
            })

        target = plists.get(fname)
        if target is None:
            continue
        for k in info["keys"]:
            if k in target:
                target[k] = zh
                replaced_keys[fname] += 1
        translated_ids += 1
        if len(samples) < 8:
            samples.append((tid, en[:30], zh[:30]))

    missing_ids = len(set(id_map.keys()) - seen_ids)
    if missing_ids:
        warnings.append({"type": "missing_ids_count", "count": missing_ids})

    override_applied = 0
    if OVERRIDE_PATH.exists():
        with OVERRIDE_PATH.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                fname = (row.get("file") or "Localizable.strings").strip()
                k = (row.get("key") or "").strip()
                zh_raw = row.get("zh") or ""
                if not k or zh_raw.strip() == "":
                    continue
                target = plists.get(fname)
                if target is None or k not in target:
                    warnings.append({"file": fname, "key": k, "type": "unknown_override_key"})
                    continue
                en = orig_plists[fname][k]
                zh = unesc(zh_raw)
                p_old = sorted(PH_RE.findall(en)) if isinstance(en, str) else []
                p_new = sorted(PH_RE.findall(zh))
                s_old = sorted(STYLE_RE.findall(en)) if isinstance(en, str) else []
                s_new = sorted(STYLE_RE.findall(zh))
                if p_old != p_new and not force:
                    warnings.append({
                        "file": fname, "key": k, "type": "override_placeholder_mismatch",
                        "en": en, "zh": zh, "expected": p_old, "got": p_new,
                    })
                    skipped_ph += 1
                    continue
                if s_old != s_new and not force:
                    warnings.append({
                        "file": fname, "key": k, "type": "override_style_tag_mismatch",
                        "en": en, "zh": zh, "expected": s_old, "got": s_new,
                    })
                    skipped_style += 1
                    continue
                target[k] = zh
                override_applied += 1

    for fname, data in plists.items():
        out_path = APP_EN_DIR / fname
        out_path.write_bytes(plistlib.dumps(data, fmt=plistlib.FMT_BINARY))

    WARN_PATH.write_text(json.dumps(warnings, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"读取文件: {csv_path}")
    print(
        f"已译条目: {translated_ids} (其中与原文相同 {same_as_en}) | "
        f"留空未译: {untranslated_ids} | 表中缺失ID: {missing_ids} | 单键覆盖: {override_applied}"
    )
    for fname, cnt in replaced_keys.items():
        print(f"写回 {fname}: 替换 {cnt} 个 Key -> {APP_EN_DIR / fname}")
    print("抽样预览:")
    for tid, en, zh in samples:
        print(f"  {tid}: {en!r} -> {zh!r}")
    if skipped_ph or skipped_style:
        print(f"注意: 已跳过占位符异常 {skipped_ph} 条、style 标签异常 {skipped_style} 条（保留英文），详情见 {WARN_PATH}")
    elif warnings:
        print(f"提示: 有 {len(warnings)} 条提醒（换行差异/重复或缺失ID等），详情见 {WARN_PATH}")
    else:
        print("校验全部通过，无异常")


if __name__ == "__main__":
    main()
