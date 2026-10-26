# Yesterbook / 昨日书 · 隐私政策网站

iOS App「昨日书」（Yesterbook）的隐私政策网页，纯静态、零外联（不引用任何外部字体、脚本或统计），七种语言：

| 语言 | 路径 |
| :--- | :--- |
| 简体中文（权威原文） | `privacy/` |
| 繁體中文 | `privacy/zh-Hant/` |
| English | `privacy/en/` |
| 日本語 | `privacy/ja/` |
| 한국어 | `privacy/ko/` |
| Deutsch | `privacy/de/` |
| Français | `privacy/fr/` |

根目录 `index.html` 按浏览器语言跳到对应页面。

## 两处部署

同一份文件部署到两个地方：

| 去处 | 地址 | 用途 |
| :--- | :--- | :--- |
| 宝塔 Linux（腾讯云，已备案域名） | `https://<备案域名>/privacy/` | 中国区：ICP 备案 / 公安联网备案、App 备案材料、App Store 简体中文页 |
| GitHub Pages | `https://hiddenhorse1990.github.io/yesterbook/privacy/` | App Store 审核与海外各语言商店页 |

### GitHub Pages

一次性设置：GitHub 仓库 › Settings › Pages › Build and deployment › Source 选 **Deploy from a branch**，Branch 选 `main`、目录 `/ (root)`，保存。之后每次 `git push` 到 `main` 自动发布（约 1 分钟）。`.nojekyll` 让 Pages 原样发布、不走 Jekyll。

### 宝塔 Linux

一次性设置：

1. 宝塔 › 网站 › 添加站点（填备案域名，PHP 选「纯静态」），申请 SSL（Let's Encrypt）并开启强制 HTTPS；腾讯云安全组放行 80 / 443。
2. 本机能用 SSH 密钥登录服务器（`ssh root@<服务器IP>` 不用输密码）。
3. `cp .deploy.env.example .deploy.env`，填服务器 IP、SSH 用户 / 端口和站点根目录。`.deploy.env` 不入库。

每次更新：

```bash
./deploy-bt.sh --dry-run   # 先看会改哪些文件
./deploy-bt.sh             # 同步到服务器
```

脚本用 rsync 只传 `index.html` 与 `privacy/`，不删服务器上的其它文件（宝塔的 `.user.ini`、SSL 验证目录等），传完把属主改为 `www`。

### 更新流程

改简体中文原文 → 同步改其余六种语言 → 改页首「最近更新」日期 → `git push`（GitHub Pages）+ `./deploy-bt.sh`（宝塔）→ 两处各打开一次确认。
