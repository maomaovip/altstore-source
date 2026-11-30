# 小果影视 · 自动更新源（AltSource）

一个自托管的 AltStore / SideStore / LiveContainer 源。GitHub Action 定时轮询上游
[Xanerix/guoapp](https://github.com/Xanerix/guoapp) 最新 Release，自动把未签名 iOS IPA
的版本号、Build、下载直链、文件大小和更新说明写进 `source.json`，手机端刷新源即可看到更新。

## 目录结构

```
altstore-source/
├── .github/workflows/update-source.yml   # 定时同步工作流
├── scripts/update_source.py              # 读取上游 Release 并生成 source.json
├── source.json                           # 源文件（脚本自动生成/更新）
└── README.md
```

## 部署步骤

1. 在你的 GitHub 账号下**新建一个公开仓库**（例如 `my-altstore-source`）。
2. 把本目录里的全部文件提交到仓库 `main` 分支根目录，保持上面的目录结构不变。
3. 仓库 `Settings → Actions → General → Workflow permissions`，选择 **Read and write**（允许工作流提交）。
4. 打开仓库 `Actions` 页，手动运行一次 `Update AltStore Source`，确认 `source.json` 被生成、无报错。
5. 在 LiveContainer（或内置 SideStore）的「源 / Sources」里添加下面任一地址：

   - raw：`https://raw.githubusercontent.com/<你的用户名>/<仓库名>/main/source.json`
   - jsDelivr（国内通常更稳）：`https://cdn.jsdelivr.net/gh/<你的用户名>/<仓库名>@main/source.json`

## 工作机制

- 工作流每 **6 小时**跑一次，也可在 Actions 页面手动触发。
- 脚本自动识别文件名形如 `guoapp-<版本>+<Build>-ios-unsigned.ipa` 的资产。
- 新版本自动插到版本列表最前，默认只保留最近 **5** 个历史版本（脚本内 `MAX_KEEP` 可调）。
- 上游没有新版本时，不产生提交。

## 注意事项

- 源只负责「发现新版 + 下载未签名 IPA」，**安装时仍需 SideStore / LiveContainer 签名**；
  免费账号的 7 天续签、3 个 App 签名槽限制不变。
- 走 jsDelivr 时有 CDN 缓存，更新后若手机端暂时还显示旧版，稍后再刷新；raw 地址更及时但国内访问可能不稳。
- 若上游改了 IPA 命名规则，需要同步调整 `scripts/update_source.py` 里的文件名正则。
- 目标仓库如需更换，可在工作流或脚本环境变量 `TARGET_REPO` 中修改。
