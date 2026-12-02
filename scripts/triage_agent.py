import os
import json
import urllib3
import requests

# Disable SSL warnings for local CRC self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OLLAMA_URL = "https://apps-crc.testing"
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
REPO = os.environ["GITHUB_REPOSITORY"]
ISSUE_NUMBER = os.environ.get("ISSUE_NUMBER", "")
ISSUE_TITLE = os.environ.get("ISSUE_TITLE", "Test autonomous agent run")
ISSUE_BODY = os.environ.get("ISSUE_BODY", "Verify that the Ollama agent can classify and respond.")

def think_with_ollama(title: str, body: str) -> dict:
    prompt = f"""
You are an autonomous DevOps triage agent for an OpenShift GitOps repository.
Analyze the GitHub issue below and respond ONLY with valid JSON containing two keys:
- "label": one of ["bug", "enhancement", "documentation", "question"]
- "reply": a concise, helpful 2-sentence response acknowledging the issue and suggesting next steps.

Issue Title: {title}
Issue Body: {body}
"""
    payload = {
        "model": "llama3.2:1b",
        "prompt": prompt,
        "format": "json",
        "stream": False
    }
    resp = requests.post(OLLAMA_URL, json=payload, verify=False, timeout=60)
    resp.raise_for_status()
    raw_text = resp.json().get("response", "{}")
    return json.loads(raw_text)

def act_on_github(issue_number: str, decision: dict):
    if not issue_number:
        print("Manual run without an issue number — skipping GitHub API write.")
        return

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json"
    }
    base_url = f"https://github.com{REPO}/issues/{issue_number}"

    # Tool 1: Add Label
    label = decision.get("label", "question")
    requests.post(f"{base_url}/labels", headers=headers, json={"labels": [label]})

    # Tool 2: Post Comment
    reply = decision.get("reply", "Thanks for opening this issue! Our team will review it shortly.")
    comment_body = f"🤖 **Autonomous Triage Agent**\n\n{reply}\n\n*Applied label: `{label}`*"
    requests.post(f"{base_url}/comments", headers=headers, json={"body": comment_body})

def main():
    print(f"1. SENSING issue: {ISSUE_TITLE}")
    decision = think_with_ollama(ISSUE_TITLE, ISSUE_BODY)
    print(f"2. THINKING result: {json.dumps(decision, indent=2)}")

    print("3. ACTING on GitHub...")
    act_on_github(ISSUE_NUMBER, decision)

    # Save audit log for MinIO upload
    audit = {
        "repo": REPO,
        "issue_number": ISSUE_NUMBER,
        "input": {"title": ISSUE_TITLE, "body": ISSUE_BODY},
        "agent_decision": decision
    }
    with open("agent-log.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

if __name__ == "__main__":
    main()
