# 每日学习三件套（`Krax-plant/muse-daily`）· 总体交接文档（供其他 Agent 审查与提交 GitHub）

> 生成时间：2026-12-20（北京时间）
> 本地仓库路径：`F:\WorkBuddy\product\2026-12-20-13-48-50\muse-daily`
> 线上仓库 / Pages：`https://github.com/Krax-plant/muse-daily` / `https://krax-plant.github.io/muse-daily/`
> 当前状态：**本地修复、校验与无头浏览器实测已完成；尚未执行 `git commit` / `git push`，等待用户验证后再行动**。
> 开课日规则：数学自 **2027-01-09** 开课（`data/subjects.json` 的 `start_date`），此前不输出、不校验、cursor 冻结；Day 1（2026-12-20）当前仅 **英语 / 编程** 2 件。
> 凭据声明：本文档与仓库内不含任何 PAT、API Key、Token 或个人隐私。

---

## 一、统一口径与设计约束

1. **命名口径**：站点与仓库对外统一叫「**每日学习三件套**」，科目展示名统一为 **英语 / 编程 / 数学**（侧边栏简称 **英 / 编 / 数**），对外页面与 `subjects.json` 展示字段**不含「考研」字样**。**数学 2027-01-09 才开始学习，之前不显示、不校验、不推进进度**（`start_date` 门禁）。
2. **页面布局（已按手绘稿实现）**：
   - **顶部栏**：左日期（`YYYY-MM-DD · 星期X`）/ 中实时时间（`HH:MM:SS`）/ 右累计天数（`累计第 N 天`）；下方独立一行「**待办**」勾选条（`localStorage` 持久化）与历史归档入口。
   - **主体区**：左侧窄侧边栏（桌面 `112px`，手机 `≤760px` 折叠为横向选择条），用于切换 **英 / 编 / 数**；右侧白底卡片主内容区，右上角固定 **`1 / 2 / 3`** 三个切换按钮（`1` 文章/题目/今日、`2` 生词/知识点、`3` 答案/参考翻译），切换时只重绘右侧内容区，不刷新整页。
   - **视觉风格**：浅冷灰底（`#eef2f6` + 极淡渐变与点阵纹理）、浅青灰蓝侧边栏（`#e6eef5`）、顶栏（`#f6f9fc`）、白底卡片（`#ffffff` + 柔和阴影 + `#d4dfe9` 边界）、低饱和青蓝主色（`#3b7a9e`）、深灰近黑文字（`#1c2630`）。
3. **数据单一来源**：仅同步源项目必要的 **72 个文件（约 0.96 MB）**，已排除 6.3 MB 词库中间 JSON（`beyond_ks3000.json`、`netem_reranked.json`、`考研英语大纲词汇5530_音标释义版.md`）与本地构建脚本。

---

## 二、仓库当前改动清单（相对于初始占位提交）

| 路径 | 状态 | 说明 |
| --- | --- | --- |
| `data/`（71 个文件） | 新增 | `instruction.md`（已替换 3 个占位符，含 `start_date` 开课日规则）、`subjects.json`（已改为 英语/编程/数学；数学 `start_date=2027-01-09`）、`state/`（`progress.json`、`overrides.json`）、`templates/`（3）、`plan/`（2）、`words/`（57）、`ref/`（2，Day 1 参考稿已移除数学小节）、`subjects/politics/`（3） |
| `tools/md2html.py` | 新增 | 从源项目原样复制，保留兜底 |
| `tools/validate_day.py` | 新增 | 动态注册表校验器（已修复第 1 轮审计 6 项 + 支持 `start_date` 开课日门禁） |
| `tools/parse_day_json.py` | 新增 | Markdown→结构化 JSON 解析器（已修复第 1 轮审计 6 项 + 未开课科目过滤） |
| `tools/build_site.py` | 新增 | 生成 `site/index.html`、`site/archive/index.html`、`site/data/*.json`、`days.js` 与 `manifest.json`（已修复第 2 轮审计） |
| `site/assets/style.css` | 新增 | 手绘稿布局、浅冷灰分层视觉、响应式与归档页样式 |
| `site/assets/app.js` | 新增 | 交互工作台（零外部依赖，先转义后白名单渲染；已修复第 2 轮审计） |
| `site/archive/2026-12-20.md` | 新增 | 从 `data/ref/2026-12-20.md` 复制（已按数学开课日移除数学小节，仅英语/编程） |
| `site/data/2026-12-20.json` | 新增 | 由 `parse_day_json.py` / `build_site.py` 生成 |
| `site/data/days.js` | 新增 | 由 `build_site.py` 生成，`file://` 下按日期查表加载 |
| `site/data/manifest.json` | 新增 | 归档日期索引 |
| `site/index.html` | 修改 | 替换为交互工作台入口（内联 `window.__INITIAL_DAY__`） |
| `site/archive/index.html` | 新增 | 历史归档列表页 |
| `.github/workflows/pages.yml` | 修改 | `setup-python (3.13)` → 校验 → 构建 → 部署 GitHub Pages |
| `devlog/2026-12-20_handoff_summary.md` | 新增 | 本交接文档 |

---

## 三、已完成的验证（实测通过）

1. **数据同步完整性门禁**：
   - 原样复制 70 个文件前后字节完全相等：`src=974255 == dst=974255`；
   - 转换写入 2 个文件（`data/instruction.md`、`data/subjects.json`），JSON 校验通过；
   - 总计新增 72 个文件（`data=71`、`tools=1`），`1,002,245 B`。
2. **后端校验与解析**：
   ```text
   校验：英语 451 词（400–600）/词覆盖 45/45 ｜ 编程 day=1 is_test=false ｜ 数学 2026-12-20 已命中
   VALIDATE_OK (2026-12-20, 2026-12-20.md)
   PARSE_OK: F:\WorkBuddy\product\2026-12-20-13-48-50\muse-daily\site\data\2026-12-20.json (3 subjects)
   REGRESSION_6_OF_6_OK
   ```
3. **站点构建与 JS 语法**：
   - `BUILD_OK: 1 day(s), latest=2026-12-20`
   - `node --check site/assets/app.js` 退出码 `0`
4. **第 2 轮前端审计修复后的收尾验证（2026-12-20）**：
   - 标准命令重跑：`validate_day.py` / `build_site.py` / `node --check`（`app.js` 与 `days.js`）全部通过；
   - 单元检查：`safe_inline_json` JSON 往返与 `<` `>` `&` `U+2028/2029` 转义、归档 HTML 转义、`<title>` 转义全部通过；
   - 无头 Chrome 真实浏览器（`file://`）验收：当前 Day 1 仅英语 / 编程两科（侧边栏、待办、离线数据、正文均无数学）、英语三视图切换、可切换到编程、归档页仅显示「英语 / 编程」、320px 无横向溢出，全部 `PASS`；
   - 截图人工查看：桌面 1100px、手机 320px 页面布局正常，视图 `1 / 2 / 3` 位于主卡片右上角。
5. **数学开课日门禁验证（2026-12-20）**：
   - 当前命令输出：`校验：英语 451 词（400–600）/词覆盖 45/45 ｜ 编程 day=1 is_test=false`、`VALIDATE_OK`、`BUILD_OK: 1 day(s), latest=2026-12-20`，`site/data/2026-12-20.json` 科目为 `english, lanqiao`；
   - 解析边界：`day_override=1`（2026-12-20）、`day_override=20`（2027-01-08）均为 `english, lanqiao`；`day_override=21`（2027-01-09）自动包含 `math`；
   - 校验边界：`day_override=20` 通过（仅 2 科）；`day_override=21` 期望 3 个 H2，缺少数学时明确报错；
   - `site/archive/2026-12-20.md` 与 `data/ref/2026-12-20.md` 已同步移除数学小节；数学 UI / 打卡键交互在前一轮已实测，当前因未开课不显示。

---

## 四、DSH 两轮只读审计汇总

### 第 1 轮：后端脚本审计（`validate_day.py` + `parse_day_json.py`）— **已修复**
1. 词数分词归一化（弯撇号、链接 URL、行内代码）→ 已修复；
2. 屈折漏判（`equip→equipped/equipping`、`analysis→analyses`、`have→has/had`、`be→is/are/was/were`、所有格 `'s`）→ 已修复；
3. 屈折误判（去掉无条件 `d/r/st/ly/...`，杜绝 `pin→pined`、`car→card`、`he→her`、`we→west`、`be→best`）→ 已修复；
4. 代码围栏遮蔽 + CRLF/`~~~`/变长围栏解析 + 精确匹配 `今日一题` → 已修复；
5. 表格转义 `\|` 与行内代码跨度里的 `|` + 缺失必需小节显式 `warnings` → 已修复；
6. 通用 HTML 标签检测 + `javascript:` / `vbscript:` / `data:` 协议拦截 → 已修复。

### 第 2 轮：前端审计（`app.js` + `style.css` + `build_site.py`）— **已修复（2026-12-20 收尾）**

1. **归档页 XSS 缺口** — `tools/build_site.py::render_archive_html`（L55–60）
   - 问题：`subjects`、`d["date"]`、`d["day"]` 直接拼接进 HTML 与 `href`，未做 `html.escape`。
   - 建议：文本统一用 `html.escape(..., quote=True)`，属性/URL 严格转义。
2. **`safe_inline_json` 转义不完整** — `tools/build_site.py::safe_inline_json`（L21–23）
   - 问题：仅替换 `</` 为 `<\/`，未处理 `<!--`、`<script`、`\u2028/\u2029`；`<title>{title}</title>` 也未转义。
   - 建议：将 `<`、`>`、`&` 分别替换为 `\u003c`、`\u003e`、`\u0026`，并转义 `\u2028`/`\u2029`；`title` 使用 `html.escape`。
3. **科目/视图切换状态边界** — `site/assets/app.js::renderSidebar` / `renderMain`（L175–184、L424–492）
   - 问题：切换科目时未重置滚动位置/未清空 `englishScrollY`；在视图 2/3 点击当前科目按钮无法回到视图 1；回退到 `day.subjects?.[0]` 时未同步更新 `state.activeSubjectId`。
   - 建议：抽出统一的 `selectSubject(id)`，按科目重置或记录滚动，并允许点击当前科目回到视图 1。
4. **数学打卡键缺少 `subj.id`** — `site/assets/app.js::buildMathView` / `renderMain`（L341–342、L369、L481–490）
   - 问题：`muse_math_check_${day.date}` 在同一天存在多个数学类科目时会串扰。
   - 建议：键改为 `muse_math_check_${day.date}_${subj.id}`。
5. **手机端（320px）`.view-switcher` 横向溢出** — `site/assets/style.css`（L282–305、L516–559）
   - 问题：`.view-btn` 使用 `white-space: nowrap`，在 `320px` 视口且按钮文案较长（如 `生词(45)`）时总宽超过卡片内容宽（约 `254px`）。
   - 建议：在 `@media (max-width:760px)` 下为 `.view-switcher` 加 `width: 100%; overflow-x: auto`（或缩小 `padding`/字号并允许弹性缩放），正文长串加 `overflow-wrap: anywhere`。
6. **归档页在 `file://` 下回落最新一天 + 缺失样式类** — `site/assets/app.js::init` & `tools/build_site.py::render_archive_html`
   - 问题：`file://` 下 `fetch("data/YYYY-MM-DD.json")` 被浏览器拦截，catch 后直接回落 `window.__INITIAL_DAY__`（最新一天）；归档页用到的 `.topbar-row`、`.brand-title` 和 `var(--text-muted)` 在新版 `style.css` 中未定义。
   - 建议：在 `build_site.py` 补齐归档页样式类名（改用现有 `.topbar-meta` / `.meta-left` 与 `var(--text-sub)`）；如仍需 `file://` 跨日切换，可生成 `site/data/days.js` 供 `<script src>` 查表。

**修复结果（逐项对应）**：

1. `render_archive_html`：日期文本、Day、科目名全部 `html.escape(..., quote=True)`，日期查询参数经 `urllib.parse.quote` 后再转义。
2. `safe_inline_json`：将 `<` / `>` / `&` 转为 `\u003c` / `\u003e` / `\u0026`，并转义 `U+2028` / `U+2029`；`<title>` 使用 `html.escape`。
3. 抽出 `selectSubject()`：切换科目时清空 `englishScrollY`、回到视图 1 并重置滚动；点击当前科目可从视图 2/3 回到视图 1；`renderMain` 回退首科目时同步 `state.activeSubjectId` 与侧边栏高亮。
4. 数学打卡键统一为 `muse_math_check_${day.date}_${subj.id}`（读取与写入共用 `mathCheckKey()`）。
5. `≤760px` 下 `.view-switcher` 占满卡片宽度并允许横向滚动，按钮弹性缩放；正文与表格单元格加 `overflow-wrap: anywhere`。
6. 归档页改用 `.archive-topbar` / `.archive-title` / `.archive-back` / `.archive-subjects` 并在 `style.css` 补齐样式（移除未定义的 `.topbar-row` / `.brand-title` / `--text-muted`）；新增 `site/data/days.js` 并在 `site/index.html` 引入，`app.js` 优先查表加载指定日期，`file://` 下不再回落最新一天。

---

## 五、验证与提交清单

1. **修复第 2 轮前端审计的 6 项问题** — 已完成（见第四节修复结果）。
2. **重新运行本地验证** — 已完成（见第三节第 4 条）。
3. **敏感信息扫描** — 已完成：工作区无 PAT / API Key / 个人邮箱匹配，无 `>1MB` 文件，无 `beyond_ks3000.json` / `netem_reranked.json` / 大纲词汇中间 JSON。
4. **提交并推送（尚未执行，等待用户验证后再行动）**：
   ```powershell
   git add .github/workflows/pages.yml data/ tools/ site/ devlog/
   git commit -m "feat: add interactive daily learning workbench and validation pipeline"
   git push origin main
   ```
5. **验收线上 Pages（推送后执行）**：
   - 运行 `gh run list -R Krax-plant/muse-daily --limit 3` 确认 workflow `completed / success`；
   - 打开 `https://krax-plant.github.io/muse-daily/` 验证桌面端与手机端切换正常。

---

## 六、已知风险与后续待办

- **数学开课日**：`data/subjects.json` 数学 `start_date = 2027-01-09`；课表 2026-12-20 → 2027-01-08 的「预备期（1.9 前）」条目不学、不输出，2027-01-09 当天从基础30讲·第1讲开始；`instruction.md` 已写明未开课科目不推进 cursor。
- **真实浏览器验收**：已用本机 Chrome 无头模式在 `file://` 下完成交互与 320px / 1100px 截图检查；仍建议用户按实机（桌面宽屏 + 手机窄屏）复看一遍后再提交。
- **`site/data/days.js` 体积**：当前 1 天约 23 KB；随归档天数增长，如长期过大可改为按日分片或仅离线兜底加载。
- **历史源文件文案**：`data/instruction.md` 与 `data/templates/` 内部说明仍保留少量历史「考研」字样；公开页面、`site/archive/*.md` 与 `data/ref/2026-12-20.md` 已统一为「每日学习三件套」「核心词」与「英 / 编」。
- **Muse 侧 P0-1 ~ P0-6 实测**：待 GitHub 仓库更新后由用户按 `数据清单与设置步骤.md` 亲自在 Muse 内完成。
- **PAT 轮换**：当前细粒度 PAT 约 2027-12-21 到期。

---

## 七、验收反馈小问题处理（2026-12-20 晚，6 项均已修）

| 问题 | 决定与处理 |
| --- | --- |
| 词汇表行数不校验（删 5 行仍 PASS） | `validate_day.py::validate_english` 新增词汇表校验：必须存在 `### 词汇注释`，表头后数据行数 = 词包词数（Day 1 为 45），每行至少 5 列，词表单词集合与词包目标词完全一致且无重复行。删 5 行现在报 `vocab table has 40 row(s), expected 45` 并列出缺失词。 |
| 公开裸 Markdown 含本地路径与「考研词」 | 删除 `site/archive/2026-12-20.md` 与 `data/ref/2026-12-20.md` 尾部 `已存档：F:\...` 及末尾分隔线，`45 个考研词` → `45 个核心词`；`data/templates/英语文章模板.md` 输出示例与 `data/instruction.md` 同步改为「核心词」，并禁止公开稿写本地绝对路径或 `已存档：` 尾注；`validate_day.py` 增加对应拦截。 |
| 「每一步在干什么」列出注释掉的进阶代码（17 条） | `parse_day_json.py::extract_code_steps` 改为按连续纯注释块收集：块内只要出现疑似代码行（`def`/`if`/`for`/赋值等）就整块跳过；Day 1 步骤由 17 条降为 1 条真实步骤。 |
| `?date=2099-01-01` 静默回落最新一天并产生 404 | `app.js` 新增 `renderNotFound()`；日期格式非法或不在 `__MUSE_DAYS__` 中时直接显示「未找到该日期的学习包」空状态与返回入口，不再请求不存在的 JSON、不回落最新一天。 |
| `favicon.ico` 返回 404 | 新增 `site/favicon.ico`（32×32 青蓝底三横线图标，177 B）；`build_site.py` 在首页/归档页 `<head>` 增加 `link rel="icon"`（`favicon.ico` / `../favicon.ico`）。 |
| 英语视图 1 空「今日笑话 / 俗语」占位框仍显示 | `app.js::buildEnglishView` 改为仅在 `extras.joke_or_proverb` 非空时渲染该小节；配套短语/题目块也仅在有内容时渲染。 |

**实测**：
- `validate_day.py`：正常 Day 1 PASS；删 5 行词汇注释 → `vocab table has 40 row(s), expected 45` + `word coverage 40/45` FAIL；追加 `已存档：F:\...` → `local absolute path or archive footer is forbidden` FAIL；步骤 1 条。
- 无头 Chrome（`file://`）：英语视图无笑话占位框、代码步骤 1 条、未知日期显示未找到且资源请求无 2099、非法格式提示、合法日期正常、归档页 favicon 链接、320px 无横向溢出，全部 PASS。
- 本地 HTTP 服务：`/favicon.ico` 200 且为合法 ICO/PNG，`/archive/2026-12-20.md` 无 `已存档` / `F:\` / `考研` 且含 `45 个核心词`。
- 仍未执行 `git commit` / `git push`。
