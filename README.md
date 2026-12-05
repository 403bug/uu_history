# uu_history

记录 **uu 远程** 各历史版本的仓库。

## 统计范围

只记录三端：

| 平台 | 形式 |
|---|---|
| Android | `.apk` |
| iOS | App Store（无独立包） |
| macOS | `.pkg` |

Windows、Android TV 等其他端不在本仓库统计内。

## 数据

- `data/versions.json` —— 版本记录，按平台分组，每端保留完整历史（版本号、发布时间、包名、体积）。
- `scripts/collect.py` —— 采集脚本，只拉取上述三端，自动去重追加。

```bash
python3 scripts/collect.py            # 采集并合并
python3 scripts/collect.py --dry-run  # 预览不落盘
```

版本号倒序排列，同一版本重复采集不会产生重复记录。

## 约定

- 大文件走 Git LFS（见 `.gitattributes`），避免仓库膨胀。
- 每个版本目录内保留 `manifest.json`（版本号、sha256、抓取时间），便于校验。