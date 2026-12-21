#!/usr/bin/env python3
"""Send prompts.jsonl to the local Ollama API; write dated results.

Thinking is set explicitly off ("think": false, top-level on /api/chat):
this script scores final answers and latency, and a thinking model
would otherwise spend unrecorded tokens reasoning before every answer.
To evaluate thinking quality, flip THINK and say so in your notes;
never compare a think-on run with a think-off run as if equal.
"""
import json, sys, time, urllib.request, datetime

API = "http://127.0.0.1:11434/api/chat"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:4b"
THINK = False

def ask(prompt):
    body = json.dumps({"model": MODEL, "stream": False, "think": THINK,
        "options": {"temperature": 0},
        "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(API, data=body,
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    return data["message"]["content"], round(time.time() - t0, 2), data

def main():
    rows = [json.loads(l) for l in open("prompts.jsonl", encoding="utf-8") if l.strip()]
    out = f"results-{datetime.date.today()}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for row in rows:
            answer, secs, data = ask(row["prompt"])
            f.write(json.dumps({**row, "answer": answer, "seconds": secs,
                                "model": MODEL, "think": THINK,
                                "prompt_tokens": data.get("prompt_eval_count"),
                                "answer_tokens": data.get("eval_count")},
                               ensure_ascii=False) + "\n")
            print(secs, "s", answer[:80])
    print("wrote", out)

if __name__ == "__main__":
    main()
