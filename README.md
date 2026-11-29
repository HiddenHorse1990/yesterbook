# Yesterbook / 昨日书 · 隐私政策与使用条款网站

iOS App「昨日书」（Yesterbook）的隐私政策与使用条款网页，纯静态、零外联（不引用任何外部字体、脚本或统计），七种语言：

| 语言 | 路径 |
| :--- | :--- |
| 简体中文（权威原文） | `privacy/` |
| 繁體中文 | `privacy/zh-Hant/` |
| English | `privacy/en/` |
| 日本語 | `privacy/ja/` |
| 한국어 | `privacy/ko/` |
| Deutsch | `privacy/de/` |
| Français | `privacy/fr/` |

根目录 `index.html` 按浏览器语言跳到对应的隐私政策页面。

## 使用条款（terms/）

使用条款与免责声明按 App Store 地区分版本，共 12 个地区、19 份文本（版本 1.0，生效日期 2026-12-15）。**条款原文的唯一事实源在主仓库 `doc/功能/使用条款/`**（`条款原文/<REGION>.<lang>.md`；版本矩阵与哪份有约束力见该目录 `index.md` §二）。**改条款先改那里，再重新生成；不要直接改 `terms/` 下的 HTML。**

| 路径 | 内容 |
| :--- | :--- |
| `terms/` | 地区选择页（多语言标题；按浏览器语言给每个地区里最合适的语言加高亮，不自动跳转） |
| `terms/<region小写>/<lang>/` | 单份条款，如 `terms/cn/zh-Hans/`、`terms/ca/fr/`、`terms/intl/en/`；页顶写明地区、版本、生效日期，以及本页是有约束力版本还是参考译文（并链到以哪份为准） |

地区：cn、hk、mo、tw、jp、kr、us、gb、ca、au、sg、intl；语言：zh-Hans、zh-Hant、en、ja、ko、fr（每个地区只有矩阵里列出的语言）。

重新生成（无第三方依赖，只需 Python 3；脚本不认识的 Markdown 写法或多出 / 缺少文件会直接报错）：

```bash
python3 tools/build_terms.py ../PersonalAssistant/doc/功能/使用条款/条款原文
```

版本号 / 生效日期写在 `tools/build_terms.py` 顶部的 `VERSION`、`EFFECTIVE` 与 `UI` 里各语言的 `date`；新增地区或语言时同步改 `REGIONS`、`BINDING`、`REGION_NAMES`。生成的 HTML 与隐私政策页一样单文件、零外联；隐私政策七页页脚有「使用条款」链接指向 `terms/`。

## 技术支持（support/）

App Store Connect 要求的 Support URL。七种语言，路径与隐私政策对应：`support/`（简体中文）、`support/zh-Hant/`、`support/en/`、`support/ja/`、`support/ko/`、`support/de/`、`support/fr/`。内容：联系方式（邮箱与隐私政策页一致、与 App「反馈问题」按界面语言取的收件地址一致：简体 / 繁体 → `yesterbook@163.com`，其余 → `yesterbook.2000@gmail.com`；来源主仓库 `FeedbackMail.swift`）、常见问题、隐私政策与使用条款链接。FAQ 口径来自主仓库 `doc/隐私与合规.md` 与 `doc/功能/会员与收费/index.md`；改联系邮箱时隐私政策 §12、App 与本页同改。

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

脚本用 rsync 只传 `index.html`、`privacy/`、`terms/` 与 `support/`，不删服务器上的其它文件（宝塔的 `.user.ini`、SSL 验证目录等），传完把属主改为 `www`。

### 更新流程

改简体中文原文 → 同步改其余六种语言 → 改页首「最近更新」日期（条款则先改主仓库原文再 `tools/build_terms.py` 重新生成）→ `git push`（GitHub Pages）+ `./deploy-bt.sh`（宝塔）→ 两处各打开一次确认。
