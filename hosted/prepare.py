"""Generate a proxy adapter from a bounded snapshot of public repository documentation."""
import html
import json
import os
import pathlib
import urllib.request

root = pathlib.Path("submitted/source")
docs = {}
for path in sorted(root.glob("*")):
    if path.is_symlink() or not path.is_file():
        continue
    if path.name.lower().startswith(("readme", "dockerfile", "compose", "docker-compose")):
        with path.open("rb") as source:
            docs[path.name] = source.read(5000).decode(errors="replace")
    if len(docs) >= 4:
        break

prompt = pathlib.Path(__file__).with_name("SETUP_AGENT.md").read_text()
context = {"docs": docs, "notes": pathlib.Path("submitted/notes.txt").read_text(),
           "base": pathlib.Path("compose.yaml").read_text()}
if pathlib.Path("previous/feedback.txt").exists():
    context["previous_attempt"] = {
        "adapter": pathlib.Path("previous/adapter.yaml").read_text(errors="replace")[:20000],
        "test_output": pathlib.Path("previous/feedback.txt").read_text(errors="replace")[-20000:],
    }
    prompt += "\nThe previous attempt failed. Use its output to revise the configuration."

body = {"model": os.environ.get("OPENROUTER_MODEL", "recursive/flint-v1.1:free"), "max_tokens": 3000, "messages": [
    {"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(context)}]}
request = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions",
    data=json.dumps(body).encode(), headers={"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
                                            "Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=90) as response:
    answer = json.load(response)["choices"][0]["message"]["content"].strip()
# Preserve the response even when the model returns invalid JSON.
if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write("## Setup agent output\n\n<pre>" + html.escape(answer[:100000]) + "</pre>\n")

adapter = json.loads(answer.removeprefix("```json").removesuffix("```").strip())
if adapter["error"] or not adapter["compose"].strip():
    raise SystemExit("Model could not prepare this proxy adapter")
pathlib.Path("adapter.yaml").write_text(adapter["compose"])
