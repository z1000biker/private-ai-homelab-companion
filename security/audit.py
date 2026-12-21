#!/usr/bin/env python3
"""Security audit: report exposure, change nothing.

Checks listening sockets for the model API and interface, and
Tailscale Funnel state. Note: `tailscale funnel status` also
prints Serve configuration (https address, "tailnet only"), so
an https URL alone is NOT Funnel. Funnel is on only when the
output says so explicitly ("Funnel on").
"""
import subprocess, sys

def listening(port):
    hits = []
    try:
        out = subprocess.run(["ss", "-tln"], capture_output=True,
                             text=True, timeout=10).stdout
    except Exception:
        return hits
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 4 and (parts[3].endswith(f":{port}")):
            hits.append(parts[3])
    return hits

def funnel_enabled(status_text):
    """True only if Funnel is actually publishing."""
    return "funnel on" in status_text.lower()

def main():
    problems = 0
    for port, label in [(11434, "Ollama API"), (3000, "Open WebUI")]:
        addrs = listening(port)
        if not addrs:
            print(f"NOTE {label} not listening on {port}")
        for addr in addrs:
            if addr.startswith(("127.0.0.1", "[::1]")):
                print(f"OK   {label} on {addr}")
            else:
                print(f"FAIL {label} listening beyond loopback: {addr}")
                problems += 1
    try:
        out = subprocess.run(["tailscale", "funnel", "status"],
                             capture_output=True, text=True,
                             timeout=10).stdout
        if funnel_enabled(out):
            print("FAIL Funnel is publishing a service publicly")
            problems += 1
        else:
            print("OK   Funnel not publishing (Serve/tailnet only is fine)")
    except Exception as exc:
        print(f"NOTE tailscale check skipped: {exc}")
    print("AUDIT", "FAILED" if problems else "PASSED")
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
