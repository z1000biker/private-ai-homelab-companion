"""Turn off built-in tools and thinking by default in Open WebUI 0.13.5.

For an installation that has already started once: Open WebUI copies
its defaults into the database at first start, so editing the Compose
file later does not change them. Run it inside the container
(Chapter 11), then restart Open WebUI. Settings saved for one model
still win over these defaults.
"""
import json, os, sqlite3, time

DB = os.path.join(os.environ.get("DATA_DIR", "/app/backend/data"),
                  "webui.db")
WANTED = {
    "models.default_metadata": {"capabilities": {"builtin_tools": False}},
    "models.default_params": {"think": False},
}

if not os.path.exists(DB):
    raise SystemExit(f"Not found: {DB}. Run this in the container.")
db = sqlite3.connect(DB, timeout=30)
for key, change in WANTED.items():
    row = db.execute("SELECT value FROM config WHERE key = ?",
                     (key,)).fetchone()
    value = (json.loads(row[0]) if row else {}) or {}
    for name, new in change.items():
        if isinstance(new, dict):
            new = {**(value.get(name) or {}), **new}
        value[name] = new
    db.execute("INSERT OR REPLACE INTO config (key, value, updated_at) "
               "VALUES (?, ?, ?)",
               (key, json.dumps(value), int(time.time())))
    print(key, "=", json.dumps(value))
db.commit()
print("Saved. Now restart Open WebUI.")
