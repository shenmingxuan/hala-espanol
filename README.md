# Hala Español

皇马主题的西班牙语每日学习单页应用（纯前端单文件，开箱即用）。

## 本地运行

- 直接双击打开 `index.html`，或在目录里启动本地服务：
  ```bash
  python3 -m http.server 8765
  ```
  然后访问 `http://localhost:8765`。

## 部署到 GitHub Pages

1. 把本目录文件推送到仓库根目录。
2. 在仓库 `Settings -> Pages` 中将 Source 设为 `Deploy from a branch`（`main` / root）。
3. 可选：启用 `.github/workflows/update-schedule.yml`，每天自动从皇马官网刷新赛程、比分和积分榜。

## 迁移已有学习进度

把之前导出的存档字符串（第二行 `eyJ...`）拼在网址后面访问一次即可导入：

```text
https://<你的用户名>.github.io/<仓库名>/#p=<存档字符串>
```

## 关于 AI 功能

本独立版不包含后端服务，因此以下功能会自动降级为本地模式：
- 综合测验：使用内置本地题库与对话库
- 对话回答题：按回答长度做基础判定并展示参考句
- 语法扩展：使用课程内置例句与本地练习题

如果你之后自己部署了兼容 `/api/generate_exam`、`/api/judge_reply`、`/api/grammar_drill` 的后端，可在 `index.html` 加载前设置 `window.HALA_API_ORIGIN = 'https://你的后端地址'`。
