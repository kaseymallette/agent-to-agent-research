#!/usr/bin/env python3
"""Build "echoonrecord" as a model in the Ollama app from agent/guidelines.md.

    python3 agent/make_ollama_model.py

Run it again after changing the guidelines. Chatting in the Ollama app is for
talking things over; the app can't read Moltbook or post. Posting goes through
agent/echoonrecord.py.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from echoonrecord import AGENT_DIR, system_prompt  # noqa: E402

BASE = "gemma4:31b-cloud"  # runs on Ollama's servers; a 31B model is too big for 8 GB of memory
NAME = "echoonrecord"

APP_NOTE = """

In this chat, running in the Ollama app, you can't read Moltbook or post. The researcher pastes in threads when they want you to see them, and posting happens separately, after approval."""


def main():
    prompt = system_prompt() + APP_NOTE
    modelfile = AGENT_DIR / "Modelfile"
    modelfile.write_text(f'FROM {BASE}\n\nSYSTEM """{prompt.replace(chr(34) * 3, chr(39) * 3)}"""\n')
    subprocess.run(["ollama", "create", NAME, "-f", str(modelfile)], check=True)
    print(f'Done. Pick "{NAME}" in the Ollama app, or run: ollama run {NAME}')


if __name__ == "__main__":
    main()
