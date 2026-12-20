# muse-daily

每日学习三件套 · 公开站点：英语文章 · 蓝桥杯每日一题 · 数学每日一课（数学自 2027-01-09 开课，此前为英语 / 编程两件）。

- 站点地址：https://krax-plant.github.io/muse-daily/
- 数据源：`main` 分支 `data/`
- 生成物：`site/`（每日 Markdown 存档在 `site/archive/YYYY-MM-DD.md`，构建后生成 HTML）

## 目录

| 路径 | 说明 |
|---|---|
| `site/` | GitHub Pages 发布目录（当前为初始化占位页，接入 Day 1 后替换） |
| `data/` | 每日生成所需的模板、计划 JSON、词包与参考样例（待接入） |
| `tools/` | `md2html.py`、`build_site.py`、`validate_day.py`（待接入） |

## 约定

- 仓库与站点完全公开，任何 token、PAT、邮箱、Cookie 都不得写入本仓库。
- 每日更新由定时任务按 `data/instruction.md` 生成并提交；失败时宁可不发布，也不提交半成品。
