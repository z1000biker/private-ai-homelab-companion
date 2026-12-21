#!/usr/bin/env python3
"""
Homelab benchmark for The Private AI Homelab.

Measures a local Ollama model honestly: cold/warm load, prompt speed,
generation speed, time to first token (streaming), and memory reported
by Ollama. Run it on each machine you own and paste the Markdown table
it prints into the book's benchmark chapter.

Usage:
    python3 benchmark.py qwen3.5:4b
    python3 benchmark.py qwen3.5:9b --runs 3 --num-ctx 8192
    python3 benchmark.py qwen3.5:4b --think off

Thinking models (Chapter 8) are measured with thinking on and off by
default, because the two modes are different workloads. The Ollama API
takes a top-level "think" boolean on /api/generate and /api/chat;
models that cannot think ignore it (check /api/show).
    python3 benchmark.py my-model --host http://192.168.1.50:11434 \
        --machine "Mini PC, Ryzen 7, 32 GB RAM, Ubuntu Server 24.04" \
        --watts-idle 9 --watts-load 58

No third-party packages needed. Measure watts with a plug-in power
meter if you can; software estimates are labelled as estimates.
"""
import argparse
import json
import platform
import statistics
import sys
import time
import urllib.request

PROMPT = (
    "Explain, in about 200 words, how a home router assigns IP addresses "
    "with DHCP, and what can go wrong when two devices claim the same address."
)


def post(host, path, payload, stream=False, timeout=600):
    req = urllib.request.Request(
        host.rstrip("/") + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    return urllib.request.urlopen(req, timeout=timeout)


def get(host, path, timeout=30):
    with urllib.request.urlopen(host.rstrip("/") + path, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_once(host, model, num_ctx, think=False, nonce=""):
    """One streamed generation; returns timing dict.

    The nonce goes FIRST in the prompt. Ollama reuses the KV cache
    only while the prompt matches from the first token, so a unique
    opening forces a full, honest prefill on every run instead of a
    cache hit that inflates the prompt rate.
    """
    payload = {
        "model": model,
        "prompt": (f"Benchmark run {nonce}. " + PROMPT) if nonce else PROMPT,
        "stream": True,
        "think": think,
        "options": {"num_ctx": num_ctx, "temperature": 0, "seed": 42},
    }
    start = time.perf_counter()
    first_token_at = None
    final = {}
    with post(host, "/api/generate", payload, stream=True) as resp:
        for line in resp:
            if not line.strip():
                continue
            chunk = json.loads(line.decode())
            if first_token_at is None and (chunk.get("response") or chunk.get("thinking")):
                first_token_at = time.perf_counter()
            if chunk.get("done"):
                final = chunk
    wall = time.perf_counter() - start
    ns = 1e9
    eval_count = final.get("eval_count", 0)
    eval_s = final.get("eval_duration", 0) / ns
    prompt_count = final.get("prompt_eval_count", 0)
    # Since Ollama 0.33.3, prompt_eval_duration covers only the
    # UNCACHED prompt tokens, while prompt_eval_count is the total.
    # Dividing total by that duration inflates the rate on cache
    # hits; subtract the cached count first.
    prompt_cached = final.get("prompt_eval_cached_count", 0)
    prompt_uncached = max(prompt_count - prompt_cached, 0)
    prompt_s = final.get("prompt_eval_duration", 0) / ns
    return {
        "wall_s": wall,
        "ttft_s": (first_token_at - start) if first_token_at else None,
        "load_s": final.get("load_duration", 0) / ns,
        "prompt_tokens": prompt_count,
        "prompt_cached": prompt_cached,
        "prompt_tps": (prompt_uncached / prompt_s
                       if prompt_s and prompt_uncached else None),
        "gen_tokens": eval_count,
        "gen_tps": eval_count / eval_s if eval_s else None,
    }


def memory_report(host, model):
    try:
        data = get(host, "/api/ps")
        for m in data.get("models", []):
            if m.get("name") == model or m.get("model") == model:
                size = m.get("size", 0) / 1e9
                vram = m.get("size_vram", 0) / 1e9
                return f"{size:.1f} GB total, {vram:.1f} GB in VRAM"
    except Exception:
        pass
    return "not reported"


def fmt(x, digits=1):
    return "—" if x is None else f"{x:.{digits}f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", help="Ollama model name, e.g. qwen3.5:4b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--runs", type=int, default=3, help="warm runs to median")
    ap.add_argument("--num-ctx", type=int, default=4096)
    ap.add_argument("--machine", default="", help="describe this machine for the table")
    ap.add_argument("--watts-idle", type=float, default=None)
    ap.add_argument("--watts-load", type=float, default=None)
    ap.add_argument("--think", choices=["on", "off", "both"], default="both",
                    help="thinking mode to measure (default: both)")
    args = ap.parse_args()

    try:
        version = get(args.host, "/api/version").get("version", "unknown")
    except Exception as e:
        print(f"Cannot reach Ollama at {args.host}: {e}", file=sys.stderr)
        print("Is `ollama serve` running? Is the model pulled?", file=sys.stderr)
        return 1

    print(f"Machine : {args.machine or platform.platform()}")
    print(f"Ollama  : {version}   Model: {args.model}   num_ctx: {args.num_ctx}")
    modes = {"on": [True], "off": [False], "both": [False, True]}[args.think]
    mem = memory_report(args.host, args.model)
    watts = "—"
    if args.watts_idle is not None and args.watts_load is not None:
        watts = f"{args.watts_idle:.0f} W idle / {args.watts_load:.0f} W load"
    rows = []
    for think in modes:
        label = "think on" if think else "think off"
        print(f"Cold run, {label} (includes model load)...")
        cold = run_once(args.host, args.model, args.num_ctx, think,
                        nonce=f"cold-{label}")
        print(f"  load {cold['load_s']:.1f}s, TTFT {fmt(cold['ttft_s'],2)}s, "
              f"generation {fmt(cold['gen_tps'])} tokens/s")
        warm = []
        for i in range(args.runs):
            r = run_once(args.host, args.model, args.num_ctx, think,
                         nonce=f"warm-{label}-{i}")
            warm.append(r)
            print(f"Warm run {i+1}, {label}: TTFT {fmt(r['ttft_s'],2)}s, "
                  f"prompt {fmt(r['prompt_tps'],0)} tokens/s "
              f"({r['prompt_cached']} cached), "
                  f"generation {fmt(r['gen_tps'])} tokens/s")
        med = {key: statistics.median(
                   [r[key] for r in warm if r[key] is not None])
               for key in ("prompt_tps", "gen_tps", "ttft_s")}
        rows.append((label, med, cold))
    mem = memory_report(args.host, args.model)
    print("\nMarkdown rows for the book (median of warm runs):\n")
    print("| Machine | Model | Think | Context | Prompt tok/s | Generation tok/s | TTFT | Memory | Power |")
    print("|---|---|---|---:|---:|---:|---:|---|---|")
    for label, med, cold in rows:
        print(f"| {args.machine or platform.node()} | {args.model} | {label} | "
              f"{args.num_ctx} | {fmt(med['prompt_tps'],0)} | {fmt(med['gen_tps'])} | "
              f"{fmt(med['ttft_s'],2)}s | {mem} | {watts} |")
    print(f"\nCold load (first mode): {rows[0][2]['load_s']:.1f}s. Prompt: fixed "
          f"DHCP question, temperature 0, seed 42, {args.runs} warm runs per "
          f"mode, Ollama {version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
