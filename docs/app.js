const OWNER = "GitHubSummoner";
const REPO = "CotCtrlBench";
const CHANNEL_ISSUE = 1;
const ICML_ABSTRACT_DEADLINE = new Date("2027-01-14T23:59:59+08:00");

const STATUS_META = {
  "status:ready": { text: "可领取", cls: "chip-next" },
  "status:running": { text: "进行中", cls: "chip-doing" },
  "status:review": { text: "待审阅", cls: "chip-doing" },
  "status:blocked": { text: "等待条件", cls: "chip-gate" },
  "status:planned": { text: "已排队", cls: "chip-later" },
};

function formatTime(iso) {
  try {
    return new Date(iso).toLocaleString("zh-CN", { hour12: false });
  } catch {
    return iso || "";
  }
}

// 距 ICML 摘要截止的天数
(function countdown() {
  const el = document.getElementById("days-left");
  if (!el) return;
  const ms = ICML_ABSTRACT_DEADLINE - new Date();
  const days = Math.floor(ms / 86400000);
  el.textContent = days >= 0 ? `${days} 天` : "已截止";
})();

function issueCard(issue) {
  const names = (issue.labels || []).map((l) => l.name);
  const statusKey = names.find((n) => STATUS_META[n]);
  const el = document.createElement("article");
  el.className = "card";
  const chip = document.createElement("span");
  if (issue.state === "closed") {
    chip.className = "chip chip-done";
    chip.textContent = "已关闭";
  } else if (statusKey) {
    chip.className = `chip ${STATUS_META[statusKey].cls}`;
    chip.textContent = STATUS_META[statusKey].text;
  } else {
    chip.className = "chip chip-later";
    chip.textContent = "未标状态";
  }
  const title = document.createElement("h3");
  const link = document.createElement("a");
  link.href = issue.html_url;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = `#${issue.number} ${issue.title}`;
  title.appendChild(link);
  const meta = document.createElement("p");
  meta.className = "note";
  meta.textContent = `评论 ${issue.comments} 条 · 更新于 ${formatTime(issue.updated_at)}`;
  el.append(chip, title, meta);
  return el;
}

async function loadIssues() {
  const statusEl = document.getElementById("sync-status");
  const box = document.getElementById("issue-list");
  try {
    const r = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/issues?state=all&per_page=100`,
      { headers: { Accept: "application/vnd.github+json" }, cache: "no-store" }
    );
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const data = await r.json();
    const issues = data
      .filter((i) => !i.pull_request && i.number !== CHANNEL_ISSUE)
      .sort((a, b) => a.number - b.number);
    issues.forEach((i) => box.appendChild(issueCard(i)));
    statusEl.textContent = `已同步 ${issues.length} 项任务。`;
  } catch (e) {
    statusEl.textContent = `实时状态读取失败（${e.message}）。请到 GitHub 的任务列表查看。`;
  }
}

async function loadChannel() {
  const list = document.getElementById("channel-list");
  const statusEl = document.getElementById("channel-status");
  try {
    const r = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/issues/${CHANNEL_ISSUE}/comments?per_page=30`,
      { headers: { Accept: "application/vnd.github+json" }, cache: "no-store" }
    );
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const comments = (await r.json()).slice(-4).reverse();
    comments.forEach((c) => {
      const item = document.createElement("article");
      item.className = "feed-item";
      const meta = document.createElement("div");
      meta.className = "feed-meta";
      const who = document.createElement("span");
      who.textContent = c.user.login;
      const when = document.createElement("span");
      when.textContent = formatTime(c.created_at);
      const link = document.createElement("a");
      link.href = c.html_url;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = "原文";
      when.appendChild(document.createTextNode(" · "));
      when.appendChild(link);
      meta.append(who, when);
      const body = document.createElement("pre");
      body.className = "feed-body";
      body.textContent = c.body;
      item.append(meta, body);
      list.appendChild(item);
    });
    statusEl.textContent = `显示最近 ${comments.length} 条。`;
  } catch (e) {
    statusEl.textContent = `读取失败（${e.message}）。请打开协调通道查看。`;
  }
}

loadIssues();
loadChannel();
