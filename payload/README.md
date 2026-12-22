# payload

这里由 `scripts/build_payload.sh` 生成按上游版本划分的汉化 payload：

```text
payload/
└── <upstream-version>/          # 例如 0.3.0
    ├── Freefall                 # 注入并编译好的主程序二进制（替换官方 app 的 Contents/MacOS/Freefall）
    ├── zh-Hans.lproj/           # Localizable.strings + InfoPlist.strings
    ├── i18n/zh-Hans/            # 运行时 JSON 词典 + dynamic-rules.json
    ├── Freefall.entitlements    # 重签名时使用的权限声明
    └── version.json             # 上游版本 / commit / 架构 / 构建时间
```

当前尚未编译，所以这里还没有二进制。翻译完成后运行：

```sh
./scripts/build_payload.sh
```

然后把 `payload/<version>/` 随汉化包一起发布（或放进 GitHub Release），用户运行 `./install.sh` 即可。

> 不要把 `.staging/` 或 `build/` 提交进仓库；`payload/` 是否提交二进制由发布策略决定（也可以只放 Release 资产）。
