# The Private AI Homelab — companion files

Runnable examples from the book, organised by chapter. Copy a folder,
read the file, then run it. Versions checked December 2026:
Ollama 0.40.22, Open WebUI v0.13.5, llama.cpp b12977,
Eclipse Mosquitto 2.1.4,
@modelcontextprotocol/server-filesystem 2.5.0 (pinned in ch17-mcp).

One architecture rule runs through every folder: exactly one Ollama
per machine. In the reference stack it is the Chapter 12 container,
published on 127.0.0.1:11434 for host programs only, and every model
is pulled inside that container
(`docker compose exec ollama ollama pull <model>`). Native Ollama is
the separate Apple Silicon / unsupported-GPU variant; its model store
does not merge with the container's.

- ch04-benchmarks/  benchmark.py, colab.ipynb, worksheet.csv
- ch09-modelfile/   Modelfile
- ch12-compose/     docker-compose.yml (reference stack, loopback
                    ports), docker-compose.nvidia.yml (GPU override),
                    docker-compose.mac.yml (Apple Silicon, native
                    Ollama), .env.example, small-context.py (turns off
                    built-in tools on an existing Open WebUI)
- ch16-agent/       agent.py (two tools, gated write, UTF-8 notes
                    with cp1253 fallback)
- ch17-mcp/         mcp-config.json (filesystem 2.5.0 pinned, read-only)
- ch18-esp32/       sketch.ino (non-blocking, keepalive-safe),
                    secrets.example.h, bridge.py (stale readings
                    reported, never narrated as current),
                    docker-compose.yml + mosquitto.conf +
                    acl.example + .env.example (Mosquitto broker
                    with per-device passwords and ACLs)
- ch20-tailscale/   policy.hujson (grants example)
- ch23-backup/      backup.sh, restore.sh, docker-compose.drill.yml +
                    .env.example (second Open WebUI on port 3001 for
                    the restore drill)
- evaluation/       prompts.jsonl, evaluate.py
- security/         audit.py (Linux, Windows, macOS; reports
                    INCOMPLETE when a check could not run)
- worksheets/       checklists and log templates

Errata: see ERRATA.md. Report chapter, printed text, correction,
and your software versions.

## Production note (print/PDF)
Cached Contents page numbers in the .docx match the LibreOffice check
render (175 pages; Carlito, metric-compatible with Calibri, and
DejaVu Sans Mono substituted for Consolas). Before exporting the
paperback PDF in Microsoft Word: right-click the Contents list ->
Update Field -> Update entire table, then re-check pagination and
spine width against the Word-exported PDF page count. Upload that
PDF as the paperback interior, not the .docx.
