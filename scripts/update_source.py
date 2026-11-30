#!/usr/bin/env python3
"""
定时轮询上游 guoapp 最新 Release，自动生成 / 更新 AltStore 源 source.json。

环境变量（可选）：
  TARGET_REPO  上游仓库，默认 Xanerix/guoapp
  OUTPUT       输出 JSON 路径，默认 source.json
"""
import json
import os
import re
import sys
import urllib.request

TARGET_REPO = os.environ.get("TARGET_REPO", "Xanerix/guoapp")
OUTPUT = os.environ.get("OUTPUT", "source.json")

BUNDLE_ID = "com.yingshib.xg"
APP_NAME = "小果影视"
DEVELOPER = "Xanerix"
MIN_OS = "15.1"
MAX_KEEP = 5  # 源里保留最近多少个历史版本


def fetch_latest_release():
    url = f"https://api.github.com/repos/{TARGET_REPO}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "altstore-source-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def parse_ipa_name(name):
    """从文件名解析版本号与 build，例如 guoapp-2.0.4+116-ios-unsigned.ipa。"""
    m = re.search(r"guoapp-([0-9.]+)\+([0-9]+)-ios-unsigned\.ipa$", name)
    if not m:
        return None
    return m.group(1), m.group(2)


def clean_notes(body):
    if not body:
        return ""
    text = re.sub(r"```[\s\S]*?```", "", body)      # 去掉代码块
    text = re.sub(r"^\s*[-*]\s*", "", text, flags=re.M)  # 去掉行首列表符号
    text = re.sub(r"[#*|>`]", "", text)            # 去掉常见 markdown 符号
    text = re.sub(r"\n{2,}", "\n", text).strip()
    return text[:400] + ("…" if len(text) > 400 else "")


def main():
    release = fetch_latest_release()

    ipa = next(
        (a for a in release.get("assets", []) if a["name"].endswith("-ios-unsigned.ipa")),
        None,
    )
    if not ipa:
        print("未在最新 Release 中找到 iOS IPA 资产", file=sys.stderr)
        sys.exit(1)

    parsed = parse_ipa_name(ipa["name"])
    if not parsed:
        print(f"无法从文件名解析版本: {ipa['name']}", file=sys.stderr)
        sys.exit(1)
    version, build = parsed

    date = (release.get("published_at") or "")[:10]
    notes = clean_notes(release.get("body", ""))

    new_version = {
        "version": version,
        "buildVersion": build,
        "date": date,
        "downloadURL": ipa["browser_download_url"],
        "size": ipa["size"],
        "minOSVersion": MIN_OS,
        "localizedDescription": notes or f"{APP_NAME} {version}（Build {build}）",
    }

    # 读取现有源，保留历史版本（去重）
    existing = []
    if os.path.exists(OUTPUT):
        try:
            old = json.load(open(OUTPUT, encoding="utf-8"))
            existing = old["apps"][0].get("versions", [])
        except Exception:
            existing = []

    versions = [new_version]
    for v in existing:
        if v.get("version") == version and v.get("buildVersion") == build:
            continue
        versions.append(v)

    source = {
        "name": APP_NAME,
        "subtitle": "Flutter 多端影视应用 · 自动更新源",
        "description": "由 GitHub Action 自动同步上游最新 Release 的未签名 IPA。源仅做版本发现与下载，安装时仍需自行签名。",
        "identifier": "source.com.yingshib.xg",
        "website": f"https://github.com/{TARGET_REPO}",
        "apps": [
            {
                "name": APP_NAME,
                "bundleIdentifier": BUNDLE_ID,
                "developerName": DEVELOPER,
                "subtitle": "手机 / 平板 / 电脑 / 电视多端影视应用",
                "localizedDescription": "Flutter 多端独立影视应用。IPA 为未签名包，需通过 SideStore / LiveContainer 签名后安装。",
                "category": "entertainment",
                "versions": versions[:MAX_KEEP],
            }
        ],
        "news": [],
    }

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(source, f, ensure_ascii=False, indent=2)

    print(f"source.json 已更新 -> {version}+{build}，IPA {ipa['size']} 字节")


if __name__ == "__main__":
    main()
