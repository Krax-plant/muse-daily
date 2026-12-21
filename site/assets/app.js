(() => {
  "use strict";

  const state = {
    day: null,
    activeSubjectId: null,
    activeView: 1, // 1: 文章/题目 | 2: 生词/知识点 | 3: 答案/参考翻译
    englishScrollY: 0,
    clockTimer: null,
  };

  const VIEW_LABELS = {
    1: "文章/题目",
    2: "生词/知识点",
    3: "答案/译文",
  };

  function escHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeUrl(url) {
    const trimmed = String(url ?? "").trim();
    if (/^(https?:\/\/|mailto:)/i.test(trimmed)) return trimmed;
    return "";
  }

  function renderInline(md) {
    let s = escHtml(md);
    s = s.replace(/`([^`]+)`/g, (_, code) => `<code class="inline-code">${code}</code>`);
    s = s.replace(/\*\*([^*]+)\*\*/g, (_, txt) => `<strong>${txt}</strong>`);
    s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, url) => {
      const ok = safeUrl(url);
      if (!ok) return label;
      return `<a href="${ok}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    });
    return s;
  }

  // Turn bare http(s) URLs into clickable links (skip URLs already inside markdown links).
  function linkifyBareUrls(text) {
    return String(text ?? "").replace(/(^|[^\w"(])(https?:\/\/[^\s<>()（）]+)/g, (_, pre, url) => `${pre}[${url}](${url})`);
  }

  // Render unknown/extra H3 subsections (e.g. 编程科的「今日真题（洛谷）」) as list or paragraphs.
  function renderExtraSections(extras) {
    return (extras || [])
      .map((sec) => {
        const title = escHtml(sec.title || "");
        const lines = String(sec.content || "")
          .split(/\n+/)
          .map((l) => l.trim())
          .filter(Boolean);
        if (!lines.length) return "";
        const isList = lines.every((l) => /^[-*]\s+/.test(l));
        const body = isList
          ? `<ul class="plain-list">${lines.map((l) => `<li>${renderInline(linkifyBareUrls(l.replace(/^[-*]\s+/, "")))}</li>`).join("")}</ul>`
          : lines.map((l) => `<p>${renderInline(linkifyBareUrls(l))}</p>`).join("");
        return `<div class="section-block"><h3>${title}</h3>${body}</div>`;
      })
      .join("");
  }

  function getWeekDayLabel(isoDate) {
    const d = new Date(`${isoDate}T00:00:00`);
    if (Number.isNaN(d.getTime())) return "";
    return ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"][d.getDay()];
  }

  function formatNowClock() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
  }

  function shortLabel(subj) {
    if (subj.id === "math") return "数";
    if (subj.id === "english") return "英";
    if (subj.id === "lanqiao") return "编";
    return (subj.name || "科").trim().charAt(0);
  }

  function viewButtonLabel(subj, num) {
    if (!subj) return VIEW_LABELS[num];
    if (subj.kind === "english_words") {
      if (num === 1) return "文章";
      if (num === 2) return `生词(${(subj.data?.vocab || []).length})`;
      return "答案";
    }
    if (subj.kind === "lanqiao") {
      if (num === 1) return "题目";
      if (num === 2) return "知识点";
      return "答案";
    }
    if (subj.kind === "math_schedule") {
      if (num === 1) return "今日";
      if (num === 2) return "知识点";
      return "答案";
    }
    return VIEW_LABELS[num];
  }

  function loadStorage(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  }

  function saveStorage(key, val) {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch {
      // ignore storage errors
    }
  }

  function renderTopbar(day) {
    const topbar = document.getElementById("topbar");
    const weekday = getWeekDayLabel(day.date);
    const todoKey = `muse_todos_${day.date}`;
    const todoDone = loadStorage(todoKey, {});

    const chips = (day.subjects || [])
      .map((subj) => {
        const checked = !!todoDone[subj.id];
        return `
          <label class="todo-chip ${checked ? "done" : ""}" data-todo-id="${escHtml(subj.id)}">
            <input type="checkbox" ${checked ? "checked" : ""} data-todo-check="${escHtml(subj.id)}" />
            <span>${escHtml(subj.name)}</span>
          </label>
        `;
      })
      .join("");

    const pauseHtml =
      day.paused_until && day.date < day.paused_until
        ? `<div class="pause-banner">⏸ 今日暂停中 · 至 ${escHtml(day.paused_until)} 自动恢复，届时从第 ${escHtml(day.day)} 天继续</div>`
        : "";

    topbar.innerHTML = `
      <div class="topbar-meta">
        <div class="meta-left">${escHtml(day.date)} · ${escHtml(weekday)}</div>
        <div class="meta-center" id="live-clock">${formatNowClock()}</div>
        <div class="meta-right">累计第 <strong>${escHtml(day.day)}</strong> 天</div>
      </div>
      ${pauseHtml}
      <div class="todo-bar">
        <span class="todo-label">待办</span>
        ${chips || '<span class="empty-hint">今日无启用科目</span>'}
        <a class="todo-archive-link" href="archive/index.html">历史归档 →</a>
      </div>
    `;

    topbar.querySelectorAll("[data-todo-check]").forEach((el) => {
      el.addEventListener("change", (ev) => {
        const id = ev.target.getAttribute("data-todo-check");
        const next = loadStorage(todoKey, {});
        next[id] = ev.target.checked;
        saveStorage(todoKey, next);
        const chip = topbar.querySelector(`[data-todo-id="${CSS.escape(id)}"]`);
        if (chip) chip.classList.toggle("done", ev.target.checked);
      });
    });

    if (state.clockTimer) clearInterval(state.clockTimer);
    state.clockTimer = setInterval(() => {
      const el = document.getElementById("live-clock");
      if (el) el.textContent = formatNowClock();
    }, 1000);
  }

  function mathCheckKey(day, subj) {
    return `muse_math_check_${day.date}_${subj.id}`;
  }

  function selectSubject(day, id) {
    const target = (day.subjects || []).find((s) => s.id === id);
    if (!target) return;

    if (id !== state.activeSubjectId) {
      state.activeSubjectId = id;
      state.activeView = 1;
      state.englishScrollY = 0;
      renderSidebar(day);
      renderMain(day);
      window.scrollTo({ top: 0 });
      return;
    }

    if (state.activeView !== 1) {
      state.activeView = 1;
      renderMain(day);
      window.scrollTo({ top: state.englishScrollY || 0 });
    }
  }

  function renderSidebar(day) {
    const sidebar = document.getElementById("sidebar");
    const buttons = (day.subjects || [])
      .map((subj) => {
        const active = subj.id === state.activeSubjectId;
        return `
          <button type="button" class="chat-switch-btn ${active ? "active" : ""}" data-subject-id="${escHtml(subj.id)}" title="${escHtml(subj.name)}">
            <span class="s-short">${escHtml(shortLabel(subj))}</span>
            <span class="s-full">${escHtml(subj.name)}</span>
          </button>
        `;
      })
      .join("");

    sidebar.innerHTML = `
      <h2 class="sidebar-title">科目</h2>
      <div class="chat-switch-list">${buttons}</div>
    `;

    sidebar.querySelectorAll("[data-subject-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-subject-id");
        if (id) {
          selectSubject(day, id);
        }
      });
    });
  }

  function buildEnglishView(subj, viewNum) {
    const d = subj.data || {};
    const vocabList = d.vocab || [];
    const paras = d.article_paragraphs || [];
    const extras = d.extras || {};
    const quiz = d.quiz || {};
    const ans = d.answers || {};

    if (viewNum === 1) {
      const jokeBlock = extras.joke_or_proverb
        ? `
        <div class="section-block">
          <h3>今日笑话 / 俗语</h3>
          <p>${renderInline(extras.joke_or_proverb)}</p>
        </div>`
        : "";
      const hasQuizBlock =
        (extras.phrases || []).length > 0 ||
        !!quiz.prompt ||
        (quiz.questions || []).length > 0;
      const quizBlock = hasQuizBlock
        ? `
        <div class="section-block">
          <h3>配套短语与题目</h3>
          ${
            (extras.phrases || []).length
              ? `<ul class="plain-list">${extras.phrases.map((x) => `<li>${renderInline(x)}</li>`).join("")}</ul>`
              : ""
          }
          ${quiz.prompt ? `<p style="margin-bottom:8px;">${renderInline(quiz.prompt)}</p>` : ""}
          ${
            (quiz.questions || []).length
              ? `<ol class="plain-list">${quiz.questions.map((q) => `<li>${renderInline(q)}</li>`).join("")}</ol>`
              : ""
          }
        </div>`
        : "";
      return `
        <div class="article-body">
          ${paras.map((p) => `<p>${renderInline(p)}</p>`).join("")}
        </div>
        ${jokeBlock}${quizBlock}
      `;
    }

    if (viewNum === 2) {
      return `
        <div class="table-wrap">
          <table class="vocab-table">
            <thead>
              <tr><th>段落</th><th>单词</th><th>音标</th><th>词性 · 释义</th><th>文中搭配</th></tr>
            </thead>
            <tbody>
              ${vocabList
                .map(
                  (v) => `
                <tr>
                  <td>${escHtml(v.group)}</td>
                  <td><strong>${escHtml(v.word)}</strong></td>
                  <td>${escHtml(v.phonetic)}</td>
                  <td>${escHtml(v.meaning)}</td>
                  <td>${escHtml(v.collocation)}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
    }

    return `
      <div class="section-block">
        <h3>逐段参考译文（答案）</h3>
        ${(ans.translations || []).map((t) => `<p>${renderInline(t)}</p>`).join("")}
      </div>
      ${
        ans.quiz_answer_line
          ? `<div class="section-block"><h3>配套题答案与详解</h3><p><strong>${renderInline(ans.quiz_answer_line)}</strong></p>${
              (ans.quiz_explanations || []).length
                ? `<ol class="plain-list">${ans.quiz_explanations.map((e) => `<li>${renderInline(e)}</li>`).join("")}</ol>`
                : ""
            }</div>`
          : ""
      }
      ${
        (d.review || []).length
          ? `<div class="section-block"><h3>今日复盘</h3><ul class="plain-list">${d.review.map((r) => `<li>${renderInline(r)}</li>`).join("")}</ul></div>`
          : ""
      }
    `;
  }

  function buildCodingView(subj, viewNum) {
    const d = subj.data || {};
    const ok = d.official_knowledge || {};
    const ans = d.answers || {};

    if (viewNum === 1) {
      return `
        ${renderExtraSections(d.extra_sections)}
        <div class="section-block">
          <h3>编程大题</h3>
          ${(d.problem_md || "")
            .split(/\n+/)
            .filter(Boolean)
            .map((l) => `<p>${renderInline(l)}</p>`)
            .join("")}
        </div>
        <div class="section-block">
          <h3>小的概念问题</h3>
          ${
            (d.concept_questions || []).length
              ? `<ol class="plain-list">${d.concept_questions.map((q) => `<li>${renderInline(q)}</li>`).join("")}</ol>`
              : `<div class="empty-hint">今日源稿暂未单列小概念快问快答，可切换到右上角「2」查看知识点。</div>`
          }
        </div>
        ${
          (d.tasks || []).length
            ? `<div class="section-block"><h3>今日任务</h3><ul class="plain-list">${d.tasks.map((t) => `<li>${renderInline(t)}</li>`).join("")}</ul></div>`
            : ""
        }
      `;
    }

    if (viewNum === 2) {
      return `
        <div class="section-block">
          <h3>考点与数据结构知识点</h3>
          ${(ok.items || [])
            .map((it) => `<p><strong>${escHtml(it.label)}：</strong>${renderInline(it.text)}</p>`)
            .join("")}
        </div>
        <div class="section-block">
          <h3>解题思路</h3>
          <ul class="plain-list">
            ${(ok.approach || []).map((a) => `<li>${renderInline(a)}</li>`).join("")}
          </ul>
        </div>
      `;
    }

    return `
      <div class="section-block">
        <h3>参考代码（${escHtml(ans.code_lang || "python")}）</h3>
        <pre class="code-block"><code>${escHtml(ans.code || "")}</code></pre>
        ${ans.complexity ? `<p>${renderInline(ans.complexity)}</p>` : ""}
      </div>
      ${
        (ans.steps || []).length
          ? `<div class="section-block"><h3>每一步在干什么</h3><ol class="step-list">${ans.steps.map((s) => `<li>${escHtml(s)}</li>`).join("")}</ol></div>`
          : ""
      }
      ${
        (ans.pitfalls || []).length
          ? `<div class="section-block"><h3>易错点</h3><ul class="plain-list">${ans.pitfalls.map((p) => `<li>${renderInline(p)}</li>`).join("")}</ul></div>`
          : ""
      }
    `;
  }

  function buildMathView(subj, day, viewNum) {
    const d = subj.data || {};
    const checkKey = mathCheckKey(day, subj);
    const saved = loadStorage(checkKey, {});

    if (viewNum === 1) {
      return `
        <div class="info-grid">
          <div class="info-card">
            <div class="label">今日课程</div>
            <div class="value">${escHtml(d.course_title || "按课表")}</div>
          </div>
          <div class="info-card">
            <div class="label">预计视频</div>
            <div class="value">${escHtml(d.video_min || "—")}</div>
          </div>
          <div class="info-card">
            <div class="label">建议总时长</div>
            <div class="value">${escHtml(d.suggest_min || "—")}</div>
          </div>
        </div>
        ${
          (d.tasks || []).length
            ? `<div class="section-block"><h3>今日节奏</h3><ol class="plain-list">${d.tasks.map((t) => `<li>${renderInline(t)}</li>`).join("")}</ol></div>`
            : ""
        }
        ${
          (d.checklist || []).length
            ? `<div class="section-block"><h3>打卡标准</h3><ul class="checklist">${d.checklist
                .map((c, idx) => {
                  const checked = saved[idx] !== undefined ? !!saved[idx] : !!c.done;
                  return `<li><label><input type="checkbox" ${checked ? "checked" : ""} data-math-check="${idx}" /><span>${renderInline(c.text)}</span></label></li>`;
                })
                .join("")}</ul></div>`
            : ""
        }
      `;
    }

    if (viewNum === 2) {
      return `
        <div class="section-block">
          <h3>今日知识点脉络（30 秒抓重点）</h3>
          <ul class="plain-list">
            ${(d.key_points || []).map((k) => `<li>${renderInline(k)}</li>`).join("")}
          </ul>
        </div>
        ${(d.fields || [])
          .filter((f) => f.label !== "今日课程")
          .map((f) => `<p><strong>${escHtml(f.label)}：</strong>${renderInline(f.text)}</p>`)
          .join("")}
      `;
    }

    return `
      <div class="section-block">
        <h3>自测例题与答案</h3>
        ${
          (d.examples || []).length
            ? d.examples.map((e) => `<p>${renderInline(e)}</p>`).join("")
            : `<div class="empty-hint">今日暂无例题自测。</div>`
        }
      </div>
    `;
  }

  function buildCustomView(subj, viewNum) {
    const d = subj.data || {};
    const subs = d.subsections || [];
    if (viewNum === 1) {
      return `${d.preamble ? `<p>${renderInline(d.preamble)}</p>` : ""}${subs[0] ? `<div class="section-block"><h3>${escHtml(subs[0].title)}</h3><p>${renderInline(subs[0].content)}</p></div>` : '<div class="empty-hint">暂无内容</div>'}`;
    }
    if (viewNum === 2) {
      return subs[1]
        ? `<div class="section-block"><h3>${escHtml(subs[1].title)}</h3><p>${renderInline(subs[1].content)}</p></div>`
        : `<div class="empty-hint">暂无扩展知识点。</div>`;
    }
    return subs.slice(2).length
      ? subs
          .slice(2)
          .map((s) => `<div class="section-block"><h3>${escHtml(s.title)}</h3><p>${renderInline(s.content)}</p></div>`)
          .join("")
      : `<div class="empty-hint">暂无答案或参考内容。</div>`;
  }

  function renderMain(day) {
    const main = document.getElementById("main-content");
    const subj = (day.subjects || []).find((s) => s.id === state.activeSubjectId) || day.subjects?.[0];
    if (!subj) {
      main.innerHTML = `<div class="empty-hint">暂无内容可展示。</div>`;
      return;
    }
    if (state.activeSubjectId !== subj.id) {
      state.activeSubjectId = subj.id;
      const sidebar = document.getElementById("sidebar");
      if (sidebar) {
        sidebar.querySelectorAll("[data-subject-id]").forEach((btn) => {
          btn.classList.toggle("active", btn.getAttribute("data-subject-id") === subj.id);
        });
      }
    }

    const switcherHtml = [1, 2, 3]
      .map(
        (num) => `
      <button type="button" class="view-btn ${state.activeView === num ? "active" : ""}" data-view-num="${num}">
        <span class="v-num">${num}</span>
        <span class="v-label">${escHtml(viewButtonLabel(subj, num))}</span>
      </button>`
      )
      .join("");

    let bodyHtml = "";
    if (subj.kind === "english_words") {
      bodyHtml = buildEnglishView(subj, state.activeView);
    } else if (subj.kind === "lanqiao") {
      bodyHtml = buildCodingView(subj, state.activeView);
    } else if (subj.kind === "math_schedule") {
      bodyHtml = buildMathView(subj, day, state.activeView);
    } else {
      bodyHtml = buildCustomView(subj, state.activeView);
    }

    main.innerHTML = `
      <div class="panel-header">
        <div>
          <h2 class="subject-title">${escHtml(subj.name)}</h2>
          <p class="subject-subtitle">${escHtml(subj.data?.meta_line || subj.intro || "")}</p>
        </div>
        <div class="view-switcher" role="tablist" aria-label="视图切换">
          ${switcherHtml}
        </div>
      </div>
      <div id="panel-body">${bodyHtml}</div>
    `;

    main.querySelectorAll("[data-view-num]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextNum = Number(btn.getAttribute("data-view-num"));
        if (nextNum === state.activeView) return;
        if (subj.kind === "english_words" && state.activeView === 1) {
          state.englishScrollY = window.scrollY;
        }
        state.activeView = nextNum;
        renderMain(day);
        if (subj.kind === "english_words" && nextNum === 1) {
          window.scrollTo({ top: state.englishScrollY });
        }
      });
    });

    if (subj.kind === "math_schedule" && state.activeView === 1) {
      const checkKey = mathCheckKey(day, subj);
      main.querySelectorAll("[data-math-check]").forEach((el) => {
        el.addEventListener("change", (ev) => {
          const idx = ev.target.getAttribute("data-math-check");
          const next = loadStorage(checkKey, {});
          next[idx] = ev.target.checked;
          saveStorage(checkKey, next);
        });
      });
    }
  }

  function hydrate(day) {
    state.day = day;
    state.activeSubjectId = day.subjects?.[0]?.id || null;
    state.activeView = 1;
    state.englishScrollY = 0;
    renderTopbar(day);
    renderSidebar(day);
    renderMain(day);
  }

  function getOfflineDay(reqDate) {
    const days = window.__MUSE_DAYS__;
    if (!days || typeof days !== "object") return null;
    if (!Object.prototype.hasOwnProperty.call(days, reqDate)) return null;
    return days[reqDate] || null;
  }

  function renderNotFound(reqDate, reason) {
    const latest = window.__INITIAL_DAY__?.date || "";
    document.title = "未找到该日期 · 每日学习三件套";
    const shell = document.querySelector(".app-shell");
    if (!shell) return;
    shell.innerHTML = `
      <header class="topbar">
        <div class="topbar-meta">
          <div class="meta-left">每日学习三件套</div>
          <div class="meta-center">404</div>
          <div class="meta-right">${latest ? `最新：${escHtml(latest)}` : ""}</div>
        </div>
      </header>
      <main class="main-card">
        <div class="empty-hint">
          <p style="margin-top:0;"><strong>${escHtml(reason)}</strong>：<code>${escHtml(reqDate || "")}</code></p>
          <p>该日期没有已发布的学习包，请返回最新一天或查看历史归档。</p>
          <p style="margin-bottom:0;"><a href="index.html">← 返回最新一天</a> · <a href="archive/index.html">历史归档 →</a></p>
        </div>
      </main>
    `;
  }

  async function init() {
    const params = new URLSearchParams(window.location.search);
    let reqDate = params.get("date");

    // 未替换的模板占位符（如 ?date={today}）：按未指定日期处理，回落最新一天
    if (reqDate && /^\{\s*[A-Za-z0-9_]+\s*\}$/.test(reqDate.trim())) {
      reqDate = null;
    }

    if (reqDate) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(reqDate)) {
        renderNotFound(reqDate, "日期格式无效（应为 YYYY-MM-DD）");
        return;
      }
      const offlineDay = getOfflineDay(reqDate);
      if (offlineDay) {
        hydrate(offlineDay);
        return;
      }
      const hasOfflineIndex =
        !!window.__MUSE_DAYS__ && typeof window.__MUSE_DAYS__ === "object";
      if (!hasOfflineIndex) {
        try {
          // Check the manifest first so an unknown date never triggers a 404 request.
          const mRes = await fetch("data/manifest.json", { cache: "no-store" });
          if (mRes.ok) {
            const manifest = await mRes.json();
            const dates = Array.isArray(manifest.dates) ? manifest.dates : [];
            if (dates.includes(reqDate)) {
              const res = await fetch(`data/${reqDate}.json`, { cache: "no-store" });
              if (res.ok) {
                hydrate(await res.json());
                return;
              }
            }
          }
        } catch {
          // fall through to not-found hint
        }
      }
      renderNotFound(reqDate, "未找到该日期的学习包");
      return;
    }

    if (window.__INITIAL_DAY__) {
      hydrate(window.__INITIAL_DAY__);
      return;
    }

    try {
      const mRes = await fetch("data/manifest.json", { cache: "no-store" });
      if (mRes.ok) {
        const manifest = await mRes.json();
        const latest = manifest.latest;
        if (latest) {
          const dRes = await fetch(`data/${latest}.json`, { cache: "no-store" });
          if (dRes.ok) {
            hydrate(await dRes.json());
            return;
          }
        }
      }
    } catch {
      // handled below
    }

    document.getElementById("main-content").innerHTML =
      '<div class="empty-hint">未能加载今日数据，请检查是否已生成 <code>site/data/YYYY-MM-DD.json</code>。</div>';
  }

  document.addEventListener("DOMContentLoaded", init);
})();
