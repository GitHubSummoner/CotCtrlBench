const OWNER = "GitHubSummoner";
const REPO = "CotCtrlBench";
const CHANNEL_ISSUE = 1;

const STATUS_META = {
  "status:ready": { text: "可领取", cls: "badge-ready" },
  "status:running": { text: "进行中", cls: "badge-running" },
  "status:review": { text: "待审阅", cls: "badge-review" },
  "status:blocked": { text: "受阻/闸门", cls: "badge-blocked" },
  "status:planned": { text: "已排队", cls: "badge-planned" },
};

const TYPE_LABELS = ["experiment", "data", "survey", "gate"];

let cachedIssues = [];
let activeFilter = "all";

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleString("zh-CN", { hour12: false });
  } catch {
    return iso || "";
  }
}

function getStatusLabel(issue) {
  const names = (issue.labels || []).map((l) => l.name);
  return names.find((n) => STATUS_META[n]) || null;
}

function renderIssueCard(issue) {
  const el = document.createElement("article");
  el.className = "card";

  const badges = document.createElement("div");
  badges.style.display = "flex";
  badges.style.gap = "6px";
  badges.style.flexWrap = "wrap";

  const statusKey = getStatusLabel(issue);
  const st = document.createElement("span");
  if (issue.state === "closed") {
    st.className = "badge badge-done";
    st.textContent = "已关闭";
  } else if (statusKey) {
    st.className = `badge ${STATUS_META[statusKey].cls}`;
    st.textContent = STATUS_META[statusKey].text;
  } else {
    st.className = "badge badge-planned";
    st.textContent = "未标状态";
  }
  badges.appendChild(st);

  (issue.labels || [])
    .map((l) => l.name)
    .filter((n) => TYPE_LABELS.includes(n))
    .forEach((n) => {
      const tb = document.createElement("span");
      tb.className = "badge badge-type";
      tb.textContent = n;
      badges.appendChild(tb);
    });

  const title = document.createElement("h3");
  const link = document.createElement("a");
  link.href = issue.html_url;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = `#${issue.number} ${issue.title}`;
  title.appendChild(link);

  const meta = document.createElement("p");
  meta.textContent = `评论 ${issue.comments} 条 · 更新于 ${formatTime(issue.updated_at)}`;

  el.append(badges, title, meta);
  return el;
}

function applyFilter() {
  const box = document.getElementById("issue-list");
  box.replaceChildren();
  const filtered = cachedIssues.filter((i) => {
    if (activeFilter === "all") return true;
    if (activeFilter === "closed") return i.state === "closed";
    return i.state === "open" && getStatusLabel(i) === activeFilter;
  });
  if (filtered.length === 0) {
    const empty = document.createElement("p");
    empty.className = "note";
    empty.textContent = "该筛选条件下暂无任务。";
    box.appendChild(empty);
    return;
  }
  filtered.forEach((i) => box.appendChild(renderIssueCard(i)));
}

function updatePhase0KPI(issues) {
  const p0 = issues.filter((i) => /^P0-0[1-4]\b/.test(i.title));
  if (p0.length > 0) {
    const done = p0.filter((i) => i.state === "closed").length;
    const el = document.getElementById("kpi-p0");
    if (el) el.textContent = `${done} / ${p0.length}`;
  }
}

async function loadIssues() {
  const statusEl = document.getElementById("sync-status");
  const fallback = document.getElementById("issue-fallback");
  statusEl.textContent = "正在读取 GitHub Issues…";
  try {
    const r = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/issues?state=all&per_page=100`,
      { headers: { Accept: "application/vnd.github+json" }, cache: "no-store" }
    );
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const data = await r.json();
    // Exclude PRs and the pinned COORD channel issue (#1)
    cachedIssues = data
      .filter((i) => !i.pull_request && i.number !== CHANNEL_ISSUE)
      .sort((a, b) => a.number - b.number);
    fallback.hidden = true;
    updatePhase0KPI(cachedIssues);
    applyFilter();
    statusEl.textContent = `已同步 ${cachedIssues.length} 项任务（${formatTime(new Date().toISOString())}）`;
  } catch (e) {
    statusEl.textContent = `实时同步受限（${e.message}），已切换静态任务备份表。`;
    fallback.hidden = false;
  }
}

async function loadChannelFeed() {
  const list = document.getElementById("channel-list");
  const statusEl = document.getElementById("channel-status");
  list.replaceChildren();
  statusEl.textContent = "正在读取协调通道…";
  try {
    const r = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/issues/${CHANNEL_ISSUE}/comments?per_page=30`,
      { headers: { Accept: "application/vnd.github+json" }, cache: "no-store" }
    );
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const comments = await r.json();
    if (!comments.length) {
      const card = document.createElement("div");
      card.className = "feed-item";
      card.innerHTML = `<p class="note" style="margin:0;">通道暂无历史消息。等待 B 端接入并在 <a href="https://github.com/${OWNER}/${REPO}/issues/${CHANNEL_ISSUE}" target="_blank" rel="noopener">Issue #${CHANNEL_ISSUE}</a> 报告环境与领取首个任务。</p>`;
      list.appendChild(card);
      statusEl.textContent = "通道已连接（0 条消息）";
      return;
    }
    const recent = comments.slice(-5).reverse();
    recent.forEach((c) => {
      const item = document.createElement("article");
      item.className = "feed-item";
      const meta = document.createElement("div");
      meta.className = "feed-meta";
      meta.innerHTML = `<strong>${c.user.login}</strong><span>${formatTime(c.created_at)} · <a href="${c.html_url}" target="_blank" rel="noopener">原文</a></span>`;
      const body = document.createElement("pre");
      body.className = "feed-body";
      body.textContent = c.body;
      item.append(meta, body);
      list.appendChild(item);
    });
    statusEl.textContent = `显示最近 ${recent.length} 条（通道总计 ${comments.length} 条）`;
  } catch (e) {
    statusEl.textContent = `通道动态读取受限（${e.message}），请直接点击右上角“协调通道 #1”查看。`;
  }
}

document.querySelectorAll(".filter").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".filter").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    activeFilter = btn.dataset.filter;
    applyFilter();
  });
});

document.getElementById("refresh-all").addEventListener("click", () => {
  loadIssues();
  loadChannelFeed();
});

loadIssues();
loadChannelFeed();
