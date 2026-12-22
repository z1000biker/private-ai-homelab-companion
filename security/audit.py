#!/usr/bin/env python3
"""Security audit: report exposure, change nothing.

Works on Linux (ss), Windows and macOS (netstat). A check that
could not run is INCOMPLETE, never PASSED. Note: `tailscale
funnel status` also prints private Serve configuration, so only
the words "Funnel on" mean that Funnel is publishing.
Exit codes: 0 passed, 1 failed, 2 incomplete.
"""
import subprocess, sys

def run(*cmd):
    """Return a command's output, or None if it could not run."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None

def listeners():
    """Return local addresses of listening TCP sockets, or None."""
    out = run("ss", "-tln")
    if out is not None:
        rows = [line.split() for line in out.splitlines()]
        return [r[3] for r in rows if len(r) > 4 and r[0] == "LISTEN"]
    out = run("netstat", "-an")
    if out is None:
        return None
    found = []
    for line in out.splitlines():
        r = line.split()
        if len(r) < 4 or not r[0].lower().startswith("tcp"):
            continue
        if r[1].isdigit():      # macOS: proto recv-q send-q local foreign
            r = [r[0]] + r[3:]
        # A listening socket has no remote port, in any language.
        if len(r) > 2 and r[2] in ("0.0.0.0:0", "[::]:0", "*.*"):
            found.append(r[1])
    return found

def main():
    problems = incomplete = 0
    found = listeners()
    if found is None:
        print("SKIP neither ss nor netstat could run")
        found, incomplete = [], 1
    for port, label in [(11434, "Ollama API"), (3000, "Open WebUI")]:
        addrs = [a for a in found
                 if a.endswith((f":{port}", f".{port}"))]
        if not addrs:
            print(f"SKIP {label} not seen on {port}; start it, re-run")
            incomplete = 1
        for addr in addrs:
            if addr.startswith(("127.", "[::1]", "::1")):
                print(f"OK   {label} on {addr}")
            else:
                print(f"FAIL {label} listening beyond loopback: {addr}")
                problems += 1
    out = run("tailscale", "funnel", "status")
    if out is None:
        print("NOTE Funnel not checked: tailscale did not answer")
    elif "funnel on" in out.lower():
        print("FAIL Funnel is publishing a service publicly")
        problems += 1
    else:
        print("OK   Funnel not publishing (Serve only is fine)")
    if problems:
        print("AUDIT FAILED")
        return 1
    if incomplete:
        print("AUDIT INCOMPLETE: this is not a pass")
        return 2
    print("AUDIT PASSED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
