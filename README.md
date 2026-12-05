# uu_history

记录 **uu 远程** 各历史版本的仓库。

## 用途

- 归档 uu 远程各版本的包体 / 关键文件，便于版本对照、回归验证、差异追踪。
- 每个版本一个独立目录或 tag，目录名建议用版本号或日期：`v1.2.3/` 或 `2026-12-05/`。

## 约定

- 大文件走 Git LFS（见 `.gitattributes`），避免仓库膨胀。
- 每个版本保留一份 `manifest.json`（版本号、sha256、抓取时间、来源），便于校验。

## 远端

单 `origin` 承载全部，**拉取走 Gitee，推送双发**：

| 方向 | 地址 |
|---|---|
| fetch（拉取，主） | git@gitee.com:sjmy1/uu_history.git |
| push（推送） | git@github.com:403bug/uu_history.git |
| push（推送） | git@gitee.com:sjmy1/uu_history.git |

```bash
git pull    # 从 Gitee 拉
git push    # GitHub + Gitee 同时推
```

只推 GitHub：`git push git@github.com:403bug/uu_history.git main`
