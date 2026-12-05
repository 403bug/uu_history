#!/usr/bin/env python3
"""uu 远程版本采集器 —— 只统计 Android / iOS / macOS 三端。

数据源: https://api.nrd.nie.163.com/api/v1/release/dl-infos?channel=gwqd
接口按 id 返回各平台最新版本，通过 /dl/{id} 可拿到实际包名与体积。

id 映射（实测确认）:
    1 -> Windows      (排除)
    2 -> Android      (采集)
    3 -> iOS          (采集，302 到 App Store)
    4 -> macOS        (采集，.pkg)
    5 -> Android TV   (排除)
    9 -> 其他内部包   (排除，需 token)

用法:
    python3 scripts/collect.py            # 采集并合并进 data/versions.json
    python3 scripts/collect.py --dry-run  # 只打印，不落盘
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs

API = "https://api.nrd.nie.163.com/api/v1/release/dl-infos?channel=gwqd"
DL = "https://api.nrd.nie.163.com/api/v1/release/dl/{id}?channel=gwqd"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

# 只保留这三端，其余 id 一律忽略
PLATFORMS = {2: "android", 3: "ios", 4: "mac"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "versions.json")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """阻止自动跟随，保留 302 的 Location 供解析。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(url, method="GET", headers=None):
    """返回 (status, headers_dict, body_bytes)。"""
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h, method=method)
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=20) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read() if e.fp else b""


def resolve_download(dl_id):
    """解析某平台的真实包信息。iOS 返回商店链接，其余返回 CDN 文件名与体积。"""
    status, headers, _ = request(DL.format(id=dl_id))
    info = {"http_status": status}

    loc = headers.get("Location") or headers.get("location") or ""
    if not loc:
        info["note"] = "no redirect"
        return info

    if loc.startswith("itms-apps://") or "itunes.apple.com" in loc:
        info["kind"] = "app_store"
        info["url"] = loc
        # id1642306791 -> 1642306791
        digits = "".join(ch for ch in loc.split("/")[-1] if ch.isdigit())
        if digits:
            info["store_id"] = digits
        return info

    info["kind"] = "binary"
    parsed = urlparse(loc)
    qs = parse_qs(parsed.query)
    filename = (qs.get("n", [""])[0] or os.path.basename(parsed.path)).strip()
    info["filename"] = filename
    info["ext"] = os.path.splitext(filename)[1].lstrip(".")

    # 第二次请求拿体积
    st2, h2, _ = request(loc, method="HEAD")
    if st2 >= 400:
        st2, h2, _ = request(loc, headers={"Range": "bytes=0-0"})
    raw_len = h2.get("Content-Length") or h2.get("content-length")
    if raw_len and str(raw_len).isdigit():
        info["size_bytes"] = int(raw_len)
        info["size_mb"] = round(int(raw_len) / 1024 / 1024, 2)
    return info


def iso(ts):
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).astimezone().isoformat(timespec="seconds")
    except Exception:
        return None


def load():
    if os.path.exists(OUT):
        with open(OUT, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"channel": "gwqd", "source": API, "platforms": {}}


def main():
    dry = "--dry-run" in sys.argv

    status, _, body = request(API)
    if status != 200:
        print(f"[!] 接口返回 {status}", file=sys.stderr)
        return 1

    payload = json.loads(body.decode("utf-8"))
    if payload.get("code") != 0:
        print(f"[!] 接口错误: {payload}", file=sys.stderr)
        return 1

    release_map = payload["data"]["release_download_info_map"]

    db = load()
    db["channel"] = "gwqd"
    db["source"] = API
    db["platforms"] = db.get("platforms", {})
    added = []

    for pid, platform in PLATFORMS.items():
        node = release_map.get(str(pid))
        if not node:
            print(f"[-] id={pid} ({platform}) 接口无数据，跳过")
            continue

        version = node["version_name"]
        released_at = int(node["released_at"])
        print(f"[+] {platform:<8} id={pid}  version={version}  released={iso(released_at)}")

        entries = db["platforms"].setdefault(platform, [])
        if any(e.get("version") == version for e in entries):
            print(f"    = 已存在，跳过写入")
            continue

        record = {
            "version": version,
            "released_at": released_at,
            "released_at_iso": iso(released_at),
            "collected_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "release_id": pid,
        }
        record.update(resolve_download(pid))
        entries.append(record)
        added.append(f"{platform} {version}")

    # 版本号倒序（纯数字分段比较，够用）
    for platform, entries in db["platforms"].items():
        def key(e):
            parts = []
            for p in str(e.get("version", "0")).replace("-", ".").split("."):
                parts.append(int(p) if p.isdigit() else 0)
            return parts
        entries.sort(key=key, reverse=True)

    # 无新增就不动盘，避免每次运行都产生无意义的 diff
    if not added:
        if dry:
            print("\n[dry-run] 无新增版本，当前库内容如下：")
            print(json.dumps(db, ensure_ascii=False, indent=2))
        else:
            print("\n[=] 无新增版本，文件未改动")
        return 0

    db["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")

    if dry:
        print("\n[dry-run] 将写入内容：")
        print(json.dumps(db, ensure_ascii=False, indent=2))
        return 0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"\n[✓] 新增 {len(added)} 条: {', '.join(added) if added else '无'}")
    print(f"[✓] 已写入 {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())