# Paradise Island: Exotic (iOS 2.9.16) 简体中文汉化

本仓库提供 iOS 初代《天堂岛》（*Paradise Island: Exotic*，`com.gameinsight.islandexotic`，版本 `2.9.16`）的**简体中文汉化脚本与译文表格**。

> 本仓库**不包含**原版 `.ipa` 或游戏资源文件，请自备已砸壳/未加密的原版 `.ipa` 后按下方步骤自行打补丁打包。

---

## 汉化范围与未覆盖内容

- **已汉化**
  - `en.lproj/InfoPlist.strings`：桌面应用名称（1 条，`I0001`）
  - `en.lproj/Localizable.strings`：界面、按钮、建筑、道具、任务、成就等全部文本（共 7,055 个 Key，去重后 5,751 条，`L0001`–`L5751`）
  - `en.lproj/*.html` / `*.htm`：14 个玩法与帮助 FAQ 页面（去重后 337 条，`H0001`–`H0337`，对应 500 处文本槽位）
- **未汉化（不影响核心游玩）**
  - 3 个法务网页：`index_legal.html`、`privacy_policy.html`、`terms_of_service.html`
  - 9 张带英文文字的贴图（`en.lproj/*.png`）：`arrow_progress.png`、`bonusPackTitle.png`、`expand_ground.png`、`expand_water.png`、`halloweenReward.png`、`pink_ribbon_rare.png`、`traderInactiveText.png`、`treasure_map_completed.png`、`yourReputationText.png`

---

## 环境要求

- **Python 3**（仅依赖标准库，无需安装第三方包）
- **`unzip` / `zip`** 命令行工具（推荐 Linux / macOS，Windows 可使用 WSL）
- **目标版本与设备**：*Paradise Island: Exotic* `2.9.16`（32 位应用，仅支持 **iOS 7.0 – 10.3.3**）

---

## 快速使用（从原版 IPA 生成汉化版）

> 脚本默认使用 `~/Desktop/` 下的固定路径；如果想放到其他目录，请先修改 `apply_table.py`、`apply_html.py` 顶部的 `BAK_DIR`、`APP_EN_DIR`、`WORK_DIR` 变量。

### 1. 下载本仓库到工作目录

```bash
git clone [https://github.com/ballparkme/paradise_island_exotic_zh-cn.git](https://github.com/ballparkme/paradise_island_exotic_zh-cn.git) ~/Desktop/island_work
```

（若直接下载 GitHub ZIP，请解压并将文件夹重命名为 `island_work` 放在 `~/Desktop/` 下。）

### 2. 解压自己的原版 `.ipa` 并备份英文语言包

把下面命令里的 `/path/to/你的原版.ipa` 替换成实际路径：

```bash
mkdir -p ~/Desktop/Island_Exotic_2.9.16_ios_7.0 ~/Desktop/island_backup
unzip -q /path/to/你的原版.ipa -d ~/Desktop/Island_Exotic_2.9.16_ios_7.0

# 确认目录下能看到 Payload/IslandExotic2.app
ls ~/Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/

# 备份原版 en.lproj 和 Info.plist（apply_table.py 会读取这里的原版 .strings）
cp -a ~/Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/IslandExotic2.app/en.lproj \
      ~/Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/IslandExotic2.app/Info.plist \
      ~/Desktop/island_backup/
```

### 3. 批量应用汉化

```bash
cd ~/Desktop/island_work

# 写入 InfoPlist.strings 和 Localizable.strings（输出为 Apple binary plist）
python3 apply_table.py

# 写入 14 个 HTML/HTM 帮助与小游戏说明页（保留原文件 UTF-8 / BOM）
python3 apply_html.py

# 检查写回后的 .strings 文件格式
file ~/Desktop/Island_Exotic_2.9.16_ios_7.0/Payload/IslandExotic2.app/en.lproj/*.strings
```

运行后若提示跳过条目，可查看 `~/Desktop/island_work/apply_warnings.json` 或 `html_warnings.json`（脚本默认跳过占位符或标签异常的行并保留英文，以防闪退）。

### 4. 重新打包为 `.ipa`

```bash
cd ~/Desktop/Island_Exotic_2.9.16_ios_7.0
rm -f ../IslandExotic2_zh.ipa

if [ -e iTunesArtwork ]; then
  zip -r -y -q ../IslandExotic2_zh.ipa Payload iTunesArtwork
else
  zip -r -y -q ../IslandExotic2_zh.ipa Payload
fi

# 校验压缩包完整性（末尾应显示 No errors detected）
unzip -t ../IslandExotic2_zh.ipa | tail -n 5
```

产物位于 `~/Desktop/IslandExotic2_zh.ipa`。

### 5. 安装说明

- 游戏直接调用 `Arial` 等系统字体，iOS 会自动回退渲染中文，无需额外安装字体。
- 修改包内资源会导致原 `_CodeSignature` 校验失效：在装有 AppSync Unified 的越狱设备上通常可直接安装运行；其他环境需自行重签后安装。
- 游戏会读取 `en.lproj`；只要设备系统语言不是俄语或葡萄牙语，通常会自动回退显示本汉化（俄语/葡语系统用户可自行测试或将译文另置）。
- **调试小技巧**：后续微调译文时不必每次重打整个 `.ipa`，直接把新生成的 `en.lproj/` 里的 `.strings` / `.html` 覆盖进设备已安装的 `IslandExotic2.app/en.lproj/`（记得留备份）并重启游戏即可。

---

## 仓库文件说明

| 文件 | 用途 |
| :--- | :--- |
| `to_translate_zh.csv` | **已完成的 `.strings` 汉化表**（5,752 行，`apply_table.py` 默认读取） |
| `to_translate_html_zh.csv` | **已完成的 HTML 汉化表**（337 行，`apply_html.py` 默认读取） |
| `key_overrides.csv` | 单键覆盖表，用于处理同词异译（格式：`file,key,en,zh`） |
| `apply_table.py` | 将 `to_translate_zh.csv`（及 `key_overrides.csv`）校验并写回 `.strings` |
| `apply_html.py` | 将 `to_translate_html_zh.csv` 校验并写回 14 个 `.html`/`.htm` |
| `id_map.json` / `html_map.json` | 导出时生成的回填索引文件，**请勿手动修改** |
| `apply_warnings.json` / `html_warnings.json` | 最近一次运行 `apply_*.py` 的校验日志 |
| `export_table.py` / `export_html.py` | 从原版 `en.lproj` 重新提取空白待译表与映射的脚本（普通使用无需运行） |
| `to_translate.csv` / `to_translate_html.csv` | 导出时的空白英文原表模板 |
| `en_strings.json` / `zh_strings.json` | 早期导出的中间文件（`apply_*.py` 不依赖这两个文件） |

---

## 修改或润色译文时的注意事项

- 只编辑 `zh` 列，不要改动 `id` 列，也不要修改 `id_map.json` / `html_map.json`。
- 用表格软件保存时请保持 **UTF-8 CSV** 编码（建议将 `zh` 列格式设为文本，防止 `+`/`-` 开头的内容被识别成公式）。
- **`.strings` 表（`to_translate_zh.csv`）**：
  - 原样保留 printf 占位符（`%d`、`%@`、`%lld`、`%.1f`、`%i`、`%1$@`、`\%2$d` 等）和双百分号 **`%%`**（不要改成单个 `%`）。
  - 原样保留成对的 `<style ...>...</style>` 标签及属性引号，只翻译标签之间的英文。
  - 换行使用转义形式 `\n`（写回时会自动还原为真换行）。
- **HTML 表（`to_translate_html_zh.csv`）**：
  - 原样保留标签内容与闭合状态（尤其是原版遗留的未闭合 `<a name="top">` 不要补 `</a>`，以及 `help.html` 中的 `<span id="support_id_container"></span>` 和 `<a href="#copy_support_id_to_buffer">`，否则会被 `apply_html.py` 判为标签不一致并跳过）。
- **同词异译**：若发现同一个英文词在不同界面需要不同中文（例如 `Store` 在商店标题指「商店」，在别处可能指「仓库」），在 `key_overrides.csv` 里新增一行 `Localizable.strings,具体key名,原英文,专用中文` 即可。
- 改完后重新执行第 3、4 步即可生效；也可通过 `python3 apply_table.py 其它表.csv` 指定自定义 CSV。

---

## 参考链接

- [Legacy Store — Paradise Island: Exotic (App ID: 396958695)](https://legacystore.app/app/396958695)：收录了该应用的元数据及历史版本记录（本汉化仅适用于其中的 **`2.9.16 (28)`** / `iOS 7.0+`，约 63.6 MB，注意勿与 `1.1.1` 混淆；第三方归档站，内容有效性请自行甄别）

---

## 许可与致谢

- 仅供怀旧与学习交流使用，游戏版权归原开发商 Game Insight 所有。

