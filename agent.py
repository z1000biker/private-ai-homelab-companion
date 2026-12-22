# Safe agent from Chapter 16. pip install ollama
# Prerequisite: the Chapter 12 stack is running and qwen3.5:9b was pulled
# into that Ollama container (or into the native variant you chose).
import os
from pathlib import Path
from ollama import Client

NOTES = Path.home() / "ai-notes"
MODEL = "qwen3.5:9b"  # any tool-capable local model
THINK = False  # explicit: tool routing, not reasoning (Chapter 8).
# Flip to True only if your model routes better with thinking on,
# then re-run the six agent tests; latency per step will grow.
client = Client(host=os.environ.get("OLLAMA_HOST",
                                    "http://127.0.0.1:11434"))

def read_note(path: Path) -> str:
    """Read UTF-8 notes; tolerate older Greek Windows cp1253 files."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1253")

def search_notes(keyword: str) -> str:
    """Search notes for a keyword; return filename plus excerpt."""
    if not isinstance(keyword, str) or not keyword.strip():
        return "Error: keyword must be non-empty text."
    hits = []
    for path in sorted(NOTES.glob("*.md")):
        text = read_note(path)
        at = text.lower().find(keyword.lower())
        if at >= 0:
            start = max(0, at - 60)
            excerpt = " ".join(
                text[start:at + len(keyword) + 60].split())
            hits.append(f"{path.name}: ...{excerpt}...")
    return "Matches:\n" + ("\n".join(hits) if hits else "none")

def create_draft(filename: str, text: str) -> str:
    """Create a new draft file inside the notes folder."""
    name = Path(str(filename)).name  # strip any directories
    if not name.endswith(".md") or not isinstance(text, str):
        return "Error: filename must end in .md and text must be text."
    target = NOTES / name
    if target.exists():
        return f"Error: {name} already exists; not overwriting."
    answer = input(f"Create {target}? Type yes to confirm: ")
    if answer.strip().lower() != "yes":
        return "Cancelled by user. Nothing was written."
    target.write_text(text, encoding="utf-8")
    return f"Created {name} ({len(text)} characters)."

TOOLS = {"search_notes": search_notes,
         "create_draft": create_draft}

def run_agent(question: str, max_steps: int = 6) -> str:
    messages = [{"role": "system",
                 "content": "Use tools when needed. Never invent "
                            "file contents."},
                {"role": "user", "content": question}]
    for step in range(max_steps):
        response = client.chat(model=MODEL, messages=messages,
                               think=THINK,
                               tools=list(TOOLS.values()))
        messages.append(response.message)
        calls = response.message.tool_calls or []
        if not calls:
            return response.message.content or "(no answer)"
        for call in calls:
            name = call.function.name
            args = dict(call.function.arguments or {})
            print(f"[tool] {name}({args})")
            fn = TOOLS.get(name)
            if fn is None:
                result = f"Error: tool {name} is not allowed."
            else:
                try:
                    result = fn(**args)
                except TypeError as exc:
                    result = f"Error: bad arguments: {exc}"
            messages.append({"role": "tool", "tool_name": name,
                             "content": str(result)})
    return "Stopped: step limit reached. Review the tool log."

if __name__ == "__main__":
    NOTES.mkdir(exist_ok=True)
    print(run_agent("Search my notes for 'timetable' and "
                    "summarise which files mention it."))
