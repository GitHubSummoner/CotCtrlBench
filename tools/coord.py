"""Read and post to the CotCtrlBench coordination channel.

  python3 tools/coord.py --read                   new comments since the last read
  python3 tools/coord.py --read --since 2026-12-08 comments from a date on
  python3 tools/coord.py --read --all             full history
  python3 tools/coord.py --send "message"         post a new comment (requires GH_TOKEN)

Without --all or --since, the first read covers the last 24 hours.
Token is read from GH_TOKEN (or local ~/.git-credentials fallback on A-side) and never printed.
"""

import argparse
import datetime
import json
import os
import pathlib
import urllib.error
import urllib.parse
import urllib.request

REPO = "GitHubSummoner/CotCtrlBench"
ISSUE = 1


def load_token():
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok.strip()
    cred = pathlib.Path.home() / ".git-credentials"
    if cred.exists():
        for line in cred.read_text(encoding="utf-8").splitlines():
            if "github.com" in line:
                parsed = urllib.parse.urlparse(line.strip())
                if parsed.password:
                    return parsed.password
    return None


def auth_header():
    token = load_token()
    return {"Authorization": f"Bearer {token}"} if token else {}


def request(path, data=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}{path}",
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers={
            **auth_header(),
            "User-Agent": "cotctrlbench-coord",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404):
            raise SystemExit(
                f"GitHub 请求失败：HTTP {e.code}。可能原因：匿名每小时额度用完，或 GH_TOKEN 未设置/缺少权限。"
            ) from None
        raise SystemExit(f"GitHub 请求失败：HTTP {e.code}") from None


def cursor_path():
    d = pathlib.Path.home() / ".agent-coord"
    d.mkdir(exist_ok=True)
    return d / (REPO.replace("/", "_") + f"_{ISSUE}.json")


def load_cursor():
    p = cursor_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def read(since, all_history):
    comments, page = [], 1
    while True:
        batch = request(f"/issues/{ISSUE}/comments?per_page=100&page={page}")
        if not batch:
            break
        comments += batch
        if len(batch) < 100:
            break
        page += 1
    comments.sort(key=lambda c: (c["created_at"], c["id"]))
    cur = load_cursor()
    if all_history:
        fresh = comments
    elif since:
        fresh = [c for c in comments if c["created_at"] >= since]
    elif cur:
        fresh = [
            c
            for c in comments
            if (c["created_at"], c["id"]) > (cur["created_at"], cur["id"])
        ]
    else:
        day_ago = (
            datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        fresh = [c for c in comments if c["created_at"] >= day_ago]
    for c in fresh:
        print(f"\n[{c['created_at']}] {c['user']['login']} (#comment-{c['id']})")
        print(c["body"])
    print(f"\n{len(fresh)} 条新消息（通道总计 {len(comments)} 条）。 https://github.com/{REPO}/issues/{ISSUE}")
    if comments:
        last = comments[-1]
        cursor_path().write_text(
            json.dumps({"created_at": last["created_at"], "id": last["id"]}),
            encoding="utf-8",
        )


def send(body):
    if not load_token():
        raise SystemExit("发送失败：未检测到 GH_TOKEN，请先在环境变量中配置。")
    res = request(f"/issues/{ISSUE}/comments", {"body": body.strip()})
    print(f"已发送：{res.get('html_url')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Read/post CotCtrlBench coordination channel")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--read", action="store_true", help="读取通道消息")
    g.add_argument("--send", help="发送一条消息到通道")
    ap.add_argument("--all", action="store_true", help="读取全部历史")
    ap.add_argument("--since", help="从指定日期开始读取，格式 YYYY-MM-DD")
    a = ap.parse_args()
    read(a.since, a.all) if a.read else send(a.send)
