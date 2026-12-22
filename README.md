# Freefall 增强项目（freefall-enhance）

给开源项目 [Freefall](../freefall) 做**外挂式增强**的独立项目：不改原仓库源码，通过“预编译 payload + 补丁式安装”的方式，把增强后的主程序替换进用户已安装的官方 `Freefall.app`。当前第一个（也是唯一一个）增强是 **简体中文汉化（zh-Hans）**。

> 当前状态：**简体中文翻译已完成并通过审计；payload 已编译（`payload/0.3.0/`，约 10 MB）**。
> - 运行时引擎、锚点补丁、动态文案包装、词典分片、提取/审计/打包/安装/还原脚本均已验证；
> - `python3 scripts/audit.py --strict --anchors` 通过（781 键全部有中文、152 条动态规则、25 个锚点 + 16 个文件 132 处动态包装）；
> - 已用本地 `Freefall.app` 临时副本验证：`install.sh` 安装、重签名、`restore.sh` 还原，以及 `--render-onboarding` 中文界面渲染（`--shot settings/popover/history/onboarding/disclosure` 均正常启动退出）。

## 它是什么、怎么工作

Freefall 是 Swift 编译的原生 macOS 应用，不能像 Electron 那样直接改 `app.asar` 里的 JS。这里的做法是：

1. 把 Freefall 的 `app/` 复制到暂存区 `.staging/app/`（**原仓库只读，0 改动**）；
2. 放进运行时翻译引擎 `L10n.swift`，对少量锚点打补丁（`scripts/patches.py`），并把动态 SwiftUI 文本自动包一层 `L10n.t(...)`（`scripts/textwrap.py`）；
3. 生成 `zh-Hans.lproj/Localizable.strings`、`InfoPlist.strings` 和 `i18n/zh-Hans/*.json`；
4. 走 Freefall 自带的 `app/scripts/bundle.sh` 编译、签名，产出 **payload**：汉化版主程序 `Freefall`（约 10 MB）+ 中文资源 + entitlements + `version.json`；
5. 用户机器上运行 `./install.sh`：找到官方原版 `Freefall.app` → 备份为 `Freefall.app.orig` → 只替换 `Contents/MacOS/Freefall` 为 payload 主程序、注入中文资源、给 Info.plist 标记 `zh-Hans`、重签名 → 原版 app 直接变中文；`./restore.sh` 一键还原。原版内置的 Python 大脑（`Contents/Resources/brain`）保留不动。

## 目录结构

```text
freefall-enhance/
├── README.md                       # 本文件
├── install.sh                      # 用户入口：把 payload 装进已安装的原版 Freefall.app
├── restore.sh                      # 用户入口：从 Freefall.app.orig 还原官方版
├── engine/
│   └── L10n.swift                  # 运行时翻译引擎（JSON 词典 + 动态规则 + 缺词日志）
├── scripts/
│   ├── common.py                   # 路径、分片表、过滤规则
│   ├── swift_text.py               # Swift 字符串/调用扫描工具
│   ├── extract_strings.py          # 扫描 Freefall 源码 → 英文文案清单 + 词典骨架
│   ├── textwrap.py                 # 把动态 SwiftUI 文本包成 L10n.t(...)
│   ├── patches.py                  # 手工锚点补丁（AppKit 菜单/弹窗、Core 提示、辅助函数等）
│   ├── build_strings.py            # 词典 → Localizable.strings / InfoPlist.strings / 运行时 JSON
│   ├── inject.py                   # 暂存 + 注入 + 资源生成（--dry-run 只校验锚点）
│   ├── audit.py                    # 静态审计（词典/占位符/术语/覆盖率/锚点干跑）
│   ├── build_payload.sh            # 注入 + 编译 + 打包 payload/<version>/
│   └── seed_keys.json              # 补丁引入的额外键
├── payload/                        # 预编译 payload 输出目录（当前只有 README）
├── zh-cn/                          # ★ 汉化目录：翻译 AI 只在这里工作
│   ├── HANDOFF.md                  # 给翻译 AI 的交接文档（先读这个）
│   ├── README.md
│   ├── glossary.md                 # 术语表
│   ├── style-guide.md              # 文案规范（占位符/标点/长度/禁区）
│   ├── dicts/zh-Hans/              # 21 个文案分片 + info-plist.json + dynamic-rules.json
│   └── inventory/                  # 自动生成：inventory.json/.md、templates.json/.md、audit-report.json
├── .github/workflows/              # 可选：上游更新后自动构建 payload 的 CI 骨架
└── Makefile                        # 常用命令快捷方式
```

## 常用命令

```sh
# 1) 重新扫描 Freefall 源码（新增文案时；不会覆盖已有译文）
python3 scripts/extract_strings.py --init-dicts

# 2) 静态审计（翻译阶段反复运行；--todo 列出未翻译；--strict 要求全部完成）
python3 scripts/audit.py --todo
python3 scripts/audit.py --anchors

# 3) 生成 payload（需要 macOS 14+、Swift 6、Python 3.11+；会调用 Freefall 的 bundle.sh）
./scripts/build_payload.sh

# 4) 安装到已安装的官方 Freefall.app（用户侧，无需编译）
./install.sh --app /Applications/Freefall.app

# 5) 还原官方版
./restore.sh --app /Applications/Freefall.app
```

默认假设 Freefall 源码在 `../freefall`（即 `/Users/cb/Desktop/test2/freefall`），可用 `FREEFALL_REPO=/path/to/freefall` 或 `--repo` 覆盖。

## 当前进度

- 提取清单：**781 个唯一键**（literal 195 / dynamic 581 / plist 5）+ **167 条动态模板**；
- 翻译：781 键全部完成，`dynamic-rules.json` **152 条规则**；`audit.py --strict --anchors` 通过；
- 锚点：25 个手工锚点 + 16 个文件里的 132 处动态文本自动包装；
- 构建：`payload/0.3.0/` 已生成（`Freefall` 主程序 10 MB + `zh-Hans.lproj` + `i18n/zh-Hans` + entitlements + `version.json`）；
- 验证：本地副本安装/还原/重签名通过；引导页全部页面 `--render-onboarding` 中文渲染已核对；`--shot` 各窗口正常启动。

翻译规范与交接说明仍保留在 [`zh-cn/HANDOFF.md`](zh-cn/HANDOFF.md)。

## 上游更新时

1. 更新 Freefall 源码（原仓库 `git pull` 到新版本）；
2. `python3 scripts/extract_strings.py --init-dicts` 看新增/变更文案；
3. `python3 scripts/audit.py --anchors` 看锚点是否仍命中（失效时按报错更新 `scripts/patches.py`）；
4. 补译新增文案；运行 `./scripts/build_payload.sh` 生成对应新版本的 `payload/<version>/`；
5. 发布新汉化包；用户更新官方 app 后重跑 `./install.sh`。

## 注意事项

- **不要提交 `.staging/` 与 `build/`**（已在 `.gitignore`）。
- 替换主程序并重签名后，macOS 首次启动会重新询问屏幕录制/辅助功能/麦克风权限（签名变了，和参考项目一致）。
- payload 必须与官方 app 版本匹配；`install.sh` 会校验版本并在不匹配时明确报错。
- 原版 app 里的 `Contents/Resources/brain`（内置 Python 大脑）保持不变；只替换主程序二进制与中文资源。
- 参考项目：`/Users/cb/Desktop/test/antigravity-desktop-cn`（Electron 版注入思路来源）。
