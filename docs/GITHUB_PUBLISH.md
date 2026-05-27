# GitHub 发布说明

本文档说明如何把 MerchantMind Agent 推送到 GitHub。

## 1. 推送前检查

确认不要提交这些内容：

- Olist 原始 CSV
- 本地 API Key
- `.env`
- `backend/config/llm_settings.json`
- `node_modules`
- `.next`
- Python 虚拟环境

项目 `.gitignore` 已包含：

```text
node_modules/
.next/
.env
.env.local
backend/config/llm_settings.json
backend/data/olist/*.csv
!backend/data/olist/.gitkeep
```

## 2. 查看当前文件状态

在项目根目录执行：

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent
git status
```

如果提示：

```text
fatal: not a git repository
```

说明还没初始化 Git，执行下一步。

## 3. 初始化 Git 仓库

```powershell
cd D:\learn\develop\Agent\MerchantMind\merchantmind-agent
git init
git branch -M main
```

## 4. 添加文件并提交

```powershell
git add .
git status
git commit -m "Initial commit: MerchantMind Agent"
```

如果你想先确认不会提交 Olist CSV：

```powershell
git status --ignored
```

应当看到 `backend/data/olist/*.csv` 属于 ignored。

## 5. 在 GitHub 创建远程仓库

在 GitHub 页面操作：

1. 打开 [https://github.com/new](https://github.com/new)
2. Repository name 填：

```text
merchantmind-agent
```

3. 选择 Public 或 Private。
4. 不要勾选自动生成 README、.gitignore、license，因为本地已经有文件。
5. 点击 Create repository。

创建后 GitHub 会给你一个仓库地址，例如：

```text
https://github.com/你的用户名/merchantmind-agent.git
```

## 6. 绑定远程仓库

把下面命令中的地址换成你的 GitHub 仓库地址：

```powershell
git remote add origin https://github.com/你的用户名/merchantmind-agent.git
git remote -v
```

如果已经添加过 origin，但地址错了：

```powershell
git remote set-url origin https://github.com/你的用户名/merchantmind-agent.git
```

## 7. 推送到 GitHub

```powershell
git push -u origin main
```

如果 GitHub 要求登录：

- 推荐使用 GitHub Desktop 或浏览器授权。
- 也可以使用 GitHub Personal Access Token。
- GitHub 已不支持直接用账号密码推送 HTTPS。

## 8. 后续更新代码

每次修改后：

```powershell
git status
git add .
git commit -m "Update documentation and voice agent"
git push
```

## 9. 推荐仓库描述

GitHub Description 可以写：

```text
Multi-agent ecommerce operations assistant with FastAPI, pandas, LangGraph, Next.js, Olist dataset, image insights, voice agent, and action center.
```

Topics 可以加：

```text
agent
langgraph
fastapi
nextjs
ecommerce
dashboard
pandas
olist
computer-vision
voice-agent
```

## 10. 发布前建议截图

建议在 `docs/screenshots/` 放几张图：

- Dashboard
- Business Search
- Voice Agent
- Product Diagnosis
- Review Center
- Action Center
- Report
- Settings

README 中已经预留了截图目录说明。
