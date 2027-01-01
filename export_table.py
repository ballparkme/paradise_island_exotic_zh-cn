import csv
import json
import plistlib
import re
import sys
from collections import defaultdict
from pathlib import Path

BAK_DIR = Path.home() / "Desktop/island_backup/en.lproj"
WORK_DIR = Path.home() / "Desktop/island_work"
CSV_PATH = WORK_DIR / "to_translate.csv"
MAP_PATH = WORK_DIR / "id_map.json"
OVERRIDE_PATH = WORK_DIR / "key_overrides.csv"

EN_RE = re.compile(r"[A-Za-z]")
PH_RE = re.compile(r"%(?:\d+\$)?[+-]?\d*(?:\.\d+)?(?:ll?|h)?[@diuoxXfFeEgGcCsSp%]")


def esc(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


def key_group(key: str, en: str) -> tuple[int, str]:
    k = key.lower()
    if k.startswith(("btn_", "button", "menu_", "tab_", "main_", "money", "action", "actio")) or k == "friends":
        return (1, "01_核心UI与按钮")
    if k.startswith("quest_"):
        return (4, "04_任务")
    if k.startswith("achi_"):
        return (5, "05_成就")
    if k.startswith(("resource_", "scroll", "recipe", "blueprint", "enchant", "buff", "bonus")):
        return (3, "03_资源与道具")
    if any(w in k for w in ("shop", "store", "warehouse", "trader", "region", "expand", "admin", "upgrade")):
        return (2, "02_商店与建筑")
    if k.startswith(("soc_", "clan", "friend", "gift", "invite", "leaderboard", "rating")):
        return (6, "06_社交与好友")
    if any(
        w in k
        for w in (
            "xmas", "easter", "halloween", "hw_", "tg_", "tg15", "vd_", "vd20",
            "spd", "birthday", "boss", "pvp", "cupid", "ufo", "zombie",
            "pirate", "ghost", "ice_giant", "expedition", "minigame", "phobia",
        )
    ):
        return (7, "07_活动与节日")
    if len(en) <= 25:
        return (1, "01_核心UI与按钮")
    return (8, "08_其他")


def main():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    if CSV_PATH.exists() and "--overwrite" not in sys.argv:
        sys.exit(f"已存在 {CSV_PATH}，为防止误覆盖译文，确认重新导出请加参数 --overwrite")

    rows = []
    id_map = {}

    for fname, prefix in (("InfoPlist.strings", "I"), ("Localizable.strings", "L")):
        fpath = BAK_DIR / fname
        if not fpath.exists():
            print(f"跳过不存在的文件: {fpath}")
            continue
        data = plistlib.loads(fpath.read_bytes())
        grouped = defaultdict(list)
        for k, v in data.items():
            if isinstance(v, str) and EN_RE.search(v):
                grouped[v].append(k)

        items = []
        for en, keys in grouped.items():
            keys.sort()
            if fname == "InfoPlist.strings":
                prio, gname = (0, "00_桌面应用名")
            else:
                prio, gname = min((key_group(k, en) for k in keys), key=lambda x: x[0])
            items.append((prio, gname, len(en), -len(keys), keys[0], en, keys))

        items.sort()
        for idx, (_, gname, _, _, _, en, keys) in enumerate(items, 1):
            tid = f"{prefix}{idx:04d}"
            phs = " ".join(PH_RE.findall(en))
            keys_preview = ", ".join(keys[:5])
            if len(keys) > 5:
                keys_preview += f" ... (+{len(keys) - 5})"
            rows.append([tid, fname, gname, len(keys), keys_preview, phs, esc(en), ""])
            id_map[tid] = {"file": fname, "en": en, "keys": keys}

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "file", "group", "count", "keys", "placeholders", "en", "zh"])
        w.writerows(rows)

    MAP_PATH.write_text(json.dumps(id_map, ensure_ascii=False, indent=2), encoding="utf-8")

    if not OVERRIDE_PATH.exists():
        with OVERRIDE_PATH.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "key", "en", "zh"])

    print(f"导出完成: 共 {len(rows)} 条待译文本 -> {CSV_PATH}")
    print(f"索引文件: {MAP_PATH}（请勿手动修改）")
    print(f"单键覆盖表: {OVERRIDE_PATH}（遇到同词异译时再用）")


if __name__ == "__main__":
    main()
