"""Print raw answers of GitHub Models endpoint variants (diagnostics)."""
import os
import requests
T = os.environ["GITHUB_TOKEN"]
H = {"Authorization": f"Bearer {T}", "Content-Type": "application/json", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
body = {"model": "openai/gpt-4.1-mini", "messages": [{"role": "user", "content": "say hi"}]}
for name, method, url, js in [
    ("catalog", "GET", "https://models.github.ai/catalog/models", None),
    ("inference", "POST", "https://models.github.ai/inference/chat/completions", body),
    ("org-inference", "POST", f"https://models.github.ai/orgs/{os.environ.get('OWNER','')}/inference/chat/completions", body),
    ("azure", "POST", "https://models.inference.ai.azure.com/chat/completions", dict(body, model="gpt-4o-mini")),
    ("api.github", "GET", "https://api.github.com/models", None),
]:
    try:
        r = requests.request(method, url, headers=H, json=js, timeout=30, allow_redirects=False)
        print(name, r.status_code, r.headers.get("content-type"), r.headers.get("location"), repr(r.text[:300]))
    except Exception as ex:
        print(name, "ERR", ex)
