# uu_history

记录 **uu 远程** 各历史版本，版本变化时自动生成 Release。

## 覆盖平台

| 平台 | 安装包 |
|---|---|
| Windows | `.exe` |
| Android | `.apk` |
| macOS | `.pkg` |

iOS 走 App Store 分发，没有独立安装包，不在本仓库记录。

## 工作机制

`.github/workflows/uu-tracker.yml` 每 6 小时跑一轮，三个平台各自独立 job（互不阻塞）：

1. 请求官方分发接口 `dl-infos?channel=gwqd`，读取该平台最新 `version_name`
2. 用 tag `{platform}-v{version}` 检查 Release 是否已存在
3. 不存在则跟随 302 从官方 CDN 下载安装包，创建 Release 并把安装包挂为资产
4. 已存在的版本直接跳过

重复运行不会产生重复 Release，任一平台失败不影响另外两个。

## 触发

- **自动**：每 6 小时（UTC 00/06/12/18 点）
- **手动**：仓库 Actions 页 → 「uu 远程版本跟踪」→ Run workflow

命令行手动触发：

```bash
gh workflow run uu-tracker.yml
```

## 产物示例

```
tag     windows-v4.50.0
title   uu 远程 windows v4.50.0
asset   uu-remote-4.50.0-windows.exe
```

安装包来自官方 CDN 直链，未做任何改动，另附原始包名与体积信息。

## 说明

- Release 是本仓库的唯一版本历史，不额外维护版本清单文件。
- 安装包体积较大（数十至上百 MB），通过 Release 存储，不进 Git 历史。