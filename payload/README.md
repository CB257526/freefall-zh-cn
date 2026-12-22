# payload

`scripts/build_payload.sh` 生成的汉化 payload，按上游版本分目录存放：

```text
payload/
└── <upstream-version>/          # 例如 0.3.0
    ├── Freefall                 # 汉化版主程序（替换官方 app 的 Contents/MacOS/Freefall）
    ├── zh-Hans.lproj/           # Localizable.strings + InfoPlist.strings
    ├── i18n/zh-Hans/            # 运行时 JSON 词典 + dynamic-rules.json
    ├── Freefall.entitlements    # 重签名时使用的权限声明
    └── version.json             # 上游版本 / commit / tag / 架构 / 构建时间
```

当前已包含 `0.3.0/`（对应官方 Freefall 0.3.0，arm64）。用户运行仓库根目录的 `./install.sh` 时，脚本会根据已安装 Freefall 的版本自动选用对应目录。

重新生成（需要 macOS 14+、Swift 6、Python 3.11+，以及上游源码）：

```sh
FREEFALL_REPO=../freefall ./scripts/build_payload.sh
```

> `.staging/` 与 `build/` 是临时目录，不要提交；`payload/` 是否提交二进制由发布策略决定。
