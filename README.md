# The Private AI Homelab — companion files

Runnable examples from the book, organised by chapter. Copy a folder,
read the file, then run it. Versions checked December 2026:
Ollama 0.40.22, Open WebUI v0.13.5, llama.cpp b12977.

- ch04-benchmarks/  benchmark.py, colab.ipynb, worksheet.csv
- ch09-modelfile/   Modelfile
- ch12-compose/     docker-compose.yml, .env.example
- ch16-agent/       agent.py (two tools, gated write)
- ch17-mcp/         mcp-config.json (filesystem, read-only)
- ch18-esp32/       sketch.ino, secrets.example.h, bridge.py
- ch20-tailscale/   policy.hujson (grants example)
- ch23-backup/      backup.sh, restore.sh
- evaluation/       prompts.jsonl, evaluate.py
- security/         audit.py
- worksheets/       checklists and log templates

Errata: see ERRATA.md. Report chapter, printed text, correction,
and your software versions.

## Production note (print/PDF)
Cached Contents page numbers in the .docx match the LibreOffice check
render (224 pages; Noto Sans substituted for Calibri). Before exporting
the paperback PDF in Microsoft Word: right-click the Contents list ->
Update Field -> Update entire table, then re-check pagination and spine
width against the Word-exported PDF page count. Upload that PDF as the
paperback interior, not the .docx.
