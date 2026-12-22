# Freefall 中文汉化与增强包（仅 macOS）

**Freefall 汉化包**：把官方原版 **Freefall** 变成简体中文版，并附带面向高延迟模型/中转站渠道的实用增强。

不用重新下载整个软件，也不用自己编译：装好官方原版之后，运行一个脚本，Freefall 的界面、菜单、弹窗和提示就会变成中文，并在设置中增加「画面过期阈值」调节选项；想换回英文原版，再运行另一个脚本就行。

> **平台支持：当前仅支持 macOS。** 本汉化包只适配官方 Freefall 的 **macOS 客户端**（Apple 芯片，macOS 14 Sonoma 及以上）；Freefall 的 Windows / Linux 客户端（预览版）暂未支持，Intel 芯片的 Mac 也不支持。

> 这是第三方非官方项目，不是 Freefall 官方发布。Freefall 本身是 [walidboulanouar/freefall](https://github.com/walidboulanouar/freefall) 的开源项目。

## 安装后包含哪些内容

### 1. 简体中文界面
- 设置界面：通用、语音、模型、安全、快捷键、隐私、关于
- 首次打开的新手引导：智能体、分享与权限、语音、练习
- 主面板、历史记录、屏幕上的悬浮提示和气泡
- 菜单栏菜单、窗口标题、弹窗和错误提示
- 系统权限弹窗里的说明文字

品牌名（Freefall、OpenAI、Claude、Whisper 等）、模型名、快捷键名称（如 `⌃Space`、`Esc`）和命令保持原样，这是有意保留的。

### 2. 画面过期阈值（点击防误触超时）可调
原版 Freefall 客户端将帧过期保护写死为 `1.5 秒`，在使用官方大杯模型、OpenRouter 或第三方中转站（响应通常 2～5 秒）时，只要期间屏幕上音乐进度条、光标等有微小变动，点击就会被误拦并失效。

安装本增强包后，可在 **设置 → 安全**（或 **通用** 中的安全分区）里按渠道自由切换，**修改后立即生效**（无需重启）：

| 档位 | 阈值 | 适用渠道 |
|---|---|---|
| **默认档** | 1.5 秒 | 原版默认，适合本机 Ollama、直连极速轻量模型（单次响应 < 1.5 秒） |
| **官方订阅档** | 4.0 秒 | 适合 OpenAI / Anthropic / Gemini 官方 API、OpenRouter、ChatGPT 订阅（Codex）（约 1.5～4 秒） |
| **中转站档** | 8.0 秒 | 适合第三方中转站 / 聚合网关、跨境代理或较慢的视觉模型（约 3～8 秒） |
| **自定义** | 0.5～60.0 秒 | 支持输入秒数或按 0.5 秒步进调节，可参考「历史」窗口中每步的发送耗时设置 |

## 使用前请确认

| 项目 | 要求 |
|---|---|
| 平台 | **仅 macOS**（Windows / Linux 客户端暂不支持） |
| 电脑 | Apple 芯片的 Mac（M1 / M2 / M3 / M4 等） |
| 系统 | macOS 14 Sonoma 或更新版本 |
| Freefall | 官方原版 **0.3.0**（当前汉化包对应这个版本） |

> 仅支持 macOS 上的 Apple 芯片 Mac；Intel 芯片的 Mac、Windows 和 Linux 客户端暂不支持。Freefall 发布新版本后，需要等汉化包适配对应版本。

## 怎么用

### 第 1 步：安装官方原版 Freefall

从 [Freefall 官方发布页](https://github.com/walidboulanouar/freefall/releases) 下载 `Freefall-macOS.dmg`（认准 **0.3.0** 版本），打开后把 Freefall 拖进「应用程序」文件夹。

先正常打开一次，确认原版可以运行，然后退出 Freefall。

### 第 2 步：获取本汉化包

```sh
git clone https://github.com/CB257526/freefall-zh-cn.git
cd freefall-zh-cn
```

不方便用 git 的话，也可以在 [仓库页面](https://github.com/CB257526/freefall-zh-cn) 点「Code → Download ZIP」，解压后进入解压出来的文件夹。

### 第 3 步：运行安装脚本

打开「终端」，进入汉化包文件夹，运行：

```sh
./install.sh
```

看到下面这行，就说明汉化装好了：

```text
==> Done. Freefall 0.3.0 at /Applications/Freefall.app is now in Simplified Chinese.
```

几点说明：

- 如果 Freefall 不在「应用程序」文件夹，可以指定路径：`./install.sh --app /你的路径/Freefall.app`
- 脚本只用 macOS 自带的工具，不需要安装 Xcode，也不需要编译，通常几秒钟完成。
- 第一次安装时，脚本会把原版完整备份为 `Freefall.app.orig`，之后随时可以还原。

### 第 4 步：打开 Freefall

打开 Freefall，界面就是中文了。

**首次启动会重新请求权限**（屏幕录制、辅助功能、麦克风等）：因为主程序被替换并重新签名，macOS 会把它当成一个新的版本，需要在「系统设置 → 隐私与安全性」里重新允许一次。这是正常现象，不是安装失败。

## 想换回英文原版

```sh
./restore.sh
```

脚本会用备份的 `Freefall.app.orig` 把官方原版恢复回去。如果 Freefall 不在默认位置，同样加 `--app /你的路径/Freefall.app`。

## 常见问题

**Q：提示 `no payload for Freefall x.y.z` 或版本不匹配？**

当前汉化包只适配 Freefall **0.3.0**。如果你的原版是其他版本，请改装 0.3.0，或者等本仓库更新对应版本。脚本不会在版本不匹配时强行安装，避免把应用弄坏。

**Q：提示没有写入权限？**

可以给脚本加 `sudo` 再运行：`sudo ./install.sh`；或者把 Freefall 复制一份到你有权限的目录，再用 `--app` 指定路径。

**Q：安装后 Freefall 自己更新了，中文不见了？**

Freefall 自带的「检查更新」会下载官方新版并整包替换应用，汉化会随之失效。更新后重新运行 `./install.sh` 即可（前提是汉化包已经适配这个新版本）。

**Q：会影响我的数据、模型设置或内置的「大脑」吗？**

不会。脚本只替换主程序文件，并加入中文语言资源；原版自带的 Python 大脑、图标、模型配置等都会原样保留。

**Q：安全吗？**

安装脚本和汉化相关代码都放在这个仓库里，可以逐行查看。脚本只做这几件事：备份原版、替换主程序 `Contents/MacOS/Freefall`、复制中文资源、改一下 Info.plist 里的语言标记、用本机临时签名（ad-hoc）重新签名。全程不联网，也不会收集任何数据。

**Q：为什么设置里没有「切换语言」？**

这个项目的目标就是「原版直接变中文」，所以保持简单：安装后就是中文；英文就是还原回官方原版。

**Q：汉化是谁做的？质量怎么样？**

界面上的 780 多条文案都做了翻译和统一术语，动态拼接的提示（比如「数据发送至 xxx」「正在下载 42%」）也有对应的翻译规则；安装前可以运行 `./install.sh --help` 查看脚本说明。

## 仓库里有什么

| 路径 | 作用 |
|---|---|
| `install.sh` / `restore.sh` | 安装汉化 / 还原官方原版 |
| `payload/0.3.0/` | 预编译好的增强版主程序与中文资源（对应 Freefall 0.3.0） |
| `zh-cn/dicts/zh-Hans/` | 中文词典（英文原文 → 中文译文）和动态文案规则 |
| `engine/`、`scripts/` | 运行时翻译引擎、客户端增强模块与构建/审计脚本（普通用户用不到） |

## 给想自己构建的人

需要 macOS 14+、Swift 6（Xcode 命令行工具）和 Python 3.11+，以及一份 Freefall 源码（默认放在本仓库旁边的 `../freefall`）：

```sh
./scripts/build_payload.sh
```

脚本会在 `.staging/` 里复制一份源码、注入翻译并编译，产物放到 `payload/<版本>/`，**不会改动 Freefall 源码仓库**。

## 声明

- Freefall 是 [walidboulanouar/freefall](https://github.com/walidboulanouar/freefall) 的开源项目，采用 MIT 许可证，版权归 Freefall contributors 所有。
- 本仓库是第三方非官方汉化/增强项目，与 Freefall 官方无关；汉化版主程序作为 Freefall 的修改版，同样按 MIT 许可证提供，详见 [LICENSE](LICENSE)。
- 本仓库不提供 Freefall 安装包，请从官方渠道下载原版。
