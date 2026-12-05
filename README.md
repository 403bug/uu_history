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

`.github/workflows/uu-tracker.yml` 每 2 小时跑一轮，三个平台各自独立 job（互不阻塞）：

1. 请求下载入口 `dl/{id}?channel=gwqd`，**跟随 302 到官方 CDN**，从实际包名解析版本号
2. 用 tag `uuyc_{version}` 检查 Release 是否已存在，再比对同名资产的字节数
3. 有变化则下载、校验魔数、上传到该版本的 Release
4. 所有 job 结束后由 `finalize` 串行重写各版本说明

版本号**只认 302 之后的包名**。官方 `dl-infos` 接口返回的 `version_name` 与真实包可能不一致（实测出现过接口报 4.50.1、实际包仍是 4.50.0），因此不作为依据。

已存在的版本直接跳过，重复运行不会产生重复 Release，任一平台失败不影响另外两个。

## 触发

- **自动**：每 2 小时（UTC 偶数点）
- **手动**：仓库 Actions 页 → 「uu 远程版本跟踪」→ Run workflow

命令行手动触发：

```bash
gh workflow run uu-tracker.yml
```

## 产物示例

```
tag     uuyc_4.50.0
title   uuyc_4.50.0
assets  uuyc_4.50.0_windows.exe    94.90 MB
        uuyc_4.50.0_android.apk    27.36 MB
        uuyc_4.50.0_mac.pkg        88.24 MB
```

安装包来自官方 CDN 直链，未做任何改动。

## 发布不同步

三个平台版本号经常不同时推进。一个版本一个 Release，先到的先收录，后到的自动补入同一个 Release，说明里显式标注：

```
| 平台 | 状态 | 文件 | 大小 | 收录时间 |
| --- | --- | --- | --- | --- |
| windows | ✅ | uuyc_4.51.0_windows.exe | 94.90 MB | 2026-12-05 10:24 UTC |
| android | ⏳ 待发布 | — | — | — |
| mac | ⏳ 待发布 | — | — | — |
```

某一端长期不发时，Release 保持该状态，不阻塞其它版本归档。

## 说明

- Release 是本仓库的唯一版本历史，不额外维护版本清单文件。
- 安装包体积较大（数十至上百 MB），通过 Release 存储，不进 Git 历史。