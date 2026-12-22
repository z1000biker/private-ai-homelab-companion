# Errata

Corrections to the December 2026 edition, newest first.
Format: chapter — printed text — correction — versions affected.

## 2026-12-21 — final review round

- Chapter 20 — an unrelated personal photograph stood under the
  chapter title — removed.
- Chapters 12, 14, 28 — three sections had a heading and no text
  after the editorial cut — written. Chapter 12 now shows how to
  generate WEBUI_SECRET_KEY.
- Appendix F, audit.py — on Windows and macOS the script could not
  read listening sockets and still printed AUDIT PASSED — it now
  uses netstat there and reports AUDIT INCOMPLETE when a check
  could not run.
- Chapter 23 — a second copy of the Chapter 12 Compose file cannot
  run beside the live stack — docker-compose.drill.yml added.
- Chapter 18, bridge.py — it exited if the broker was not up yet,
  and sent two stale-sensor warnings per interval — both fixed.
- Chapters 11-13, Appendix D — Open WebUI 0.13.5 sends its built-in
  tools with every message, which overflows Ollama's 4,096-token
  default context: a first chat could wait for minutes and then
  fail. The Compose files now turn them off at first start, and
  small-context.py does it on an existing installation.
- Chapter 4 — measurements added from a laptop (Core i5-8250U,
  GeForce 930MX 2 GB). Chapter 6 — "100% GPU" in ollama ps is no
  longer presented as proof of speed.
- Chapter 23 — PowerShell commands for backup and restore added.
- Chapter 3 — 9B weights read 5.5 GB in the text and 6.6 GB in the
  table — 6.6 GB. Chapter 18 — ninety readings — sixty.
- Chapters 7, 16, 26 — repeated tables, and a repeated paragraph in
  Chapter 26 — removed.

## 2026-12-21 — editorial round

- The manuscript was cut by about 18% (49,038 to 40,376 words
  in paragraphs): non-workshop summary lists that restated the
  prose were removed, Trap boxes went from 115 to 28 (one per
  chapter), and 75 paragraphs were tightened. Code, commands,
  tables, numbers and workshop exercises were preserved and
  verified against the companion files.

## 2026-12-21 — numbers and legal round (chapters 4, 5, 22)

- Chapter 4 — the 756 prompt tokens/s median was a prompt-cache
  artefact: identical warm prompts reused the KV cache, and since
  Ollama 0.33.3 prompt_eval_duration times only uncached tokens
  while prompt_eval_count is the total. The chapter now explains
  the cache accounting, withdraws the median as a reading speed,
  and keeps llama-bench pp512 as the uncached reference.
  benchmark.py and colab.ipynb now use a unique prompt opening
  per run and subtract prompt_eval_cached_count before dividing.
- Chapter 5 — the balanced tier bought new was priced at
  EUR 900-1,200, which its own price list refutes: platform,
  32 GB DDR5, storage and backups alone pass EUR 1,000 before a
  GPU. Balanced new is now EUR 1,460-2,140 by basket sum, and
  serious new EUR 2,330-3,100 with closed line ranges. Figure
  5.1 shows all five shapes. Break-even now states plainly that
  starter and balanced-used beat a subscription you would truly
  pay for five years, lose against a free tier, and can be
  reversed by maintenance time.
- Chapter 22 — added the GDPR household exemption and where it
  ends, Article 35 DPIA screening and triggers, Article 36
  prior consultation, and the 2026 Digital Omnibus
  (Regulation (EU) 2026/1744) softening of AI Act Article 4:
  support AI literacy, no guaranteed level, no certificate or
  knowledge measurement mandated; high-risk human-oversight
  training remains.

## 2026-12-21 — second pre-publication correction round

- Chapter 18 — on Linux the Mosquitto password file created by the
  documented commands is root-owned and the broker, running as user
  1883, refuses it with "Unable to open pwfile" — the chapter now
  gives `sudo chown 1883:1883 passwd` before `docker compose up -d`
  (Docker Desktop on Windows/macOS maps ownership; skip it there),
  and every command is one line, because PowerShell does not treat
  a trailing backslash as a line continuation.
- Chapter 9 — the Modelfile example only worked with a native
  install — the Docker form is now given:
  `docker compose cp Modelfile ollama:/tmp/Modelfile` then
  `docker compose exec ollama ollama create tech-editor -f /tmp/Modelfile`.
- Appendix B — the CPU-only variant contradicted itself about the
  GPU reservation — corrected; the base file has none.
- Glossary and warning boxes — whole entries were bold — only the
  term and the Trap lead-in are bold now.
- Chapter 16 agent — search returned only filenames — it now
  returns an excerpt around each match.
- Chapter 17 — the filesystem MCP server example pinned no version
  — it now pins @modelcontextprotocol/server-filesystem@2.5.0.
- Chapter 18 bridge — a sensor that never sent anything produced
  silence forever — the bridge now warns after five minutes with
  no fresh readings and repeats the warning every fifteen minutes.
- About the Author — the photograph showed a second person at low
  resolution — removed until a solo, higher-resolution photograph
  is supplied.

## 2026-12-21 — pre-publication correction round

The corrected manuscript and companion files of 2026-12-21 supersede
every earlier pre-publication copy. The earlier draft must not be
published or followed. What changed:

- Chapters 9, 11–13, 16, 18, 26 and Appendices A, B, F — the draft
  installed a native Ollama and then a second, empty Ollama in
  Docker, and host programs called 127.0.0.1:11434 while Compose
  published no such port — corrected to one Ollama per machine: the
  reference container publishes 127.0.0.1:11434:11434 (loopback
  only), models including bge-m3 are pulled inside the container,
  and native Ollama is the documented Apple Silicon /
  unsupported-GPU variant.
- Chapter 12 and Appendix B — the promised NVIDIA reservation block
  and Apple Silicon Compose variant were missing — both are now
  printed in full and shipped as docker-compose.nvidia.yml and
  docker-compose.mac.yml.
- Chapter 18 — no MQTT broker setup was given — a complete
  Mosquitto 2.1.4 setup with per-device passwords and ACLs is now
  in the chapter and in ch18-esp32/.
- Chapter 18 bridge — the last sensor value was kept forever and
  narrated as current — readings now carry receipt times; topics
  silent for over three minutes are reported stale with the old
  value omitted.
- Chapter 18 ESP32 sketch — delay(30000) starved PubSubClient's
  15-second keepalive and the promised reconnect backoff was absent
  — the sketch is now non-blocking (millis() scheduling,
  60-second keepalive, exponential backoff, retained Last Will).
- Chapter 16 agent — Greek notes on Windows failed to match without
  an explicit encoding — notes are read as UTF-8 with a cp1253
  fallback and drafts are written as UTF-8.
- Chapters 3 and 8 — Qwen4-35B-A3B's 36–37 GB download was treated
  as its memory requirement — rewritten around the lazy n-gram
  table: about 21.9 GB VRAM measured at 32k context on an RTX 4090,
  with Ollama's default draft settings spilling to CPU and the
  tuned settings that restore full-GPU speed.
- Mechanical — exercise numbering (1, 1, 1, 1), code type size,
  the missing Chapter 28 jobs-to-models table, Chapters 27 and 28
  both calling themselves the closing chapter, the glossary's two
  alphabetical runs, Figure 5.1 and Figure 12.1 disagreeing with
  the text, and a house image in About the Author are all fixed.
