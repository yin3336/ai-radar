import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

STATE_FILE = "sent.json"

KEYWORDS = [
    "AI agent", "MCP server", "agent skills",
    "AI automation", "LLM agent", "Claude skills",
    "AI workflow", "multi-agent", "AI coding",
    "open source AI", "AI tutorial"
]

def load_sent():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_sent(sent):
    with open(STATE_FILE, "w") as f:
        json.dump(list(sent), f)

def github_search(keyword):
    q = urllib.parse.quote(
        f'{keyword} created:>{(datetime.now(timezone.utc)-timedelta(days=7)).date()}'
    )
    url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=5"
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "ai-radar"}
    github_token = os.environ.get("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

def translate_to_chinese(text):
    if not text:
        return "暂无简介"
    # Already contains Chinese characters: keep as is
    if any("\u4e00" <= ch <= "\u9fff" for ch in text):
        return text
    try:
        url = "https://edge.microsoft.com/translate/translatetext?from=en&to=zh-Hans"
        data = json.dumps([text]).encode()
        req = urllib.request.Request(
            url, data=data,
            headers={"User-Agent": "Mozilla/5.0",
                     "Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            result = json.loads(r.read())
        translated = result[0]["translations"][0]["text"]
        return translated or text
    except Exception as e:
        print(f"Translate failed: {e}")
        return text

def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": text,
        "disable_web_page_preview": "true"
    }).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        print(r.read().decode())

def main():
    sent = load_sent()
    found = []

    for keyword in KEYWORDS:
        try:
            repos = github_search(keyword)
            for repo in repos.get("items", []):
                if repo["full_name"] in sent:
                    continue
                if repo["stargazers_count"] < 5:
                    continue
                found.append(repo)
        except Exception as e:
            print(f"Search failed: {keyword}: {e}")

    # Remove duplicate repositories
    unique = {r["full_name"]: r for r in found}
    found = sorted(
        unique.values(),
        key=lambda r: r["stargazers_count"],
        reverse=True
    )[:10]

    for repo in found:
        message = (
            "🚀 AI Radar 发现新项目\n\n"
            f"📦 {repo['full_name']}\n"
            f"⭐ Stars: {repo['stargazers_count']}\n"
            f"📝 {translate_to_chinese(repo['description'])}\n\n"
            f"🔗 {repo['html_url']}"
        )
        send_telegram(message)
        sent.add(repo["full_name"])

    save_sent(sent)
    print(f"Done. Sent {len(found)} repositories.")

if __name__ == "__main__":
    main()
