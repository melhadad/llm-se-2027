"""The four tools of a minimal coding agent: read, write, edit, bash.

Given in full: read it, but you do not need to change it until Part 5.

Each tool is a plain Python function with type hints and a docstring. `dspy.Tool` turns
it into the JSON schema the model sees: the function name, the docstring and the
parameter names are prompt text. Every tool returns a string, and every failure is
returned as a string too, so the model can read the error and try something else.

Two different trust levels live in this file:

* `read`, `write` and `edit` refuse paths outside the workspace.
* `bash` does not, and cannot. A shell can `cd ..`, `cat /etc/passwd` or `curl` anything.
  The only protections here are a scrubbed environment (no API keys, HOME set to the
  workspace), stdin closed, and a timeout.
  Part 5 of the lab is about this asymmetry.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import dspy

# Tool outputs are cut at whichever limit is hit first. The numbers are small on purpose:
# the lab runs with a small context budget so that compaction actually happens.
MAX_LINES = 200
MAX_CHARS = 12_000

# A tool-call gate: given the tool name and its arguments, return None to allow the call
# or a reason to deny it. See Part 5.
Gate = Callable[[str, dict[str, object]], str | None]


def truncate_head(text: str, max_lines: int = MAX_LINES, max_chars: int = MAX_CHARS) -> str:
    """Keep the beginning (for files): the reader can ask for the next page."""
    lines = text.splitlines()
    out = "\n".join(lines[:max_lines])[:max_chars]
    if len(out) < len(text.rstrip("\n")):
        shown = out.count("\n") + 1
        out += f"\n[... truncated: showed {shown} of {len(lines)} lines. Use offset to read more.]"
    return out


def truncate_tail(text: str, max_lines: int = MAX_LINES, max_chars: int = MAX_CHARS) -> str:
    """Keep the end (for command output): errors and summaries come last."""
    lines = text.splitlines()
    out = "\n".join(lines[-max_lines:])[-max_chars:]
    if len(out) < len(text.rstrip("\n")):
        out = f"[... truncated: {len(lines)} lines, {len(text)} chars; showing the end]\n" + out
    return out


def scrubbed_env(root: Path) -> dict[str, str]:
    """The environment the agent's shell gets: no secrets, this lab's Python first on PATH,
    and HOME pointing at the workspace.

    HOME matters more than it looks. While this lab was being prepared, an agent's first
    command was `cd ~; find . -type f`: it went looking for the repository in the user's
    home directory and started listing every file name there into its context, which is
    sent to the model provider. Pointing HOME at the workspace stops that habit. It is not
    a sandbox: `cd /Users`, `cat /etc/hosts` and absolute paths still work (Part 5).
    """
    secret_markers = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL")
    env = {k: v for k, v in os.environ.items() if not any(m in k.upper() for m in secret_markers)}
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env["HOME"] = str(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def make_tools(root: Path) -> list[dspy.Tool]:
    """Build the four tools, bound to one workspace directory."""
    root = root.resolve()

    def inside(path: str) -> Path:
        p = (root / path).resolve()
        if not p.is_relative_to(root):
            raise PermissionError(f"{path} is outside the workspace")
        return p

    def read(path: str, offset: int = 1, limit: int = MAX_LINES) -> str:
        """Read a text file in the workspace. Lines are numbered. Use offset (1-based) and
        limit to page through long files."""
        try:
            lines = inside(path).read_text(encoding="utf-8").splitlines()
        except Exception as e:  # noqa: BLE001 - every failure becomes an observation
            return f"Error: {e}"
        start = max(offset, 1) - 1
        page = [f"{i + 1:5d}  {line}" for i, line in enumerate(lines[start : start + limit], start)]
        text = "\n".join(page)
        if start + limit < len(lines):
            rest = len(lines) - start - limit
            text += f"\n[... {rest} more lines; next offset={start + limit + 1}]"
        return truncate_head(text, max_lines=limit + 1)

    def write(path: str, content: str) -> str:
        """Create or overwrite a file in the workspace with the given content. Use edit to
        change part of an existing file."""
        try:
            p = inside(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            return f"Error: {e}"
        return f"Wrote {len(content)} characters to {path}."

    def edit(path: str, old_text: str, new_text: str) -> str:
        """Replace old_text with new_text in a file. old_text must match the file exactly,
        including whitespace, and must occur exactly once. Read the file first."""
        try:
            p = inside(path)
            text = p.read_text(encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            return f"Error: {e}"
        count = text.count(old_text)
        if count != 1:
            return f"Error: old_text occurs {count} times in {path}; it must occur exactly once."
        p.write_text(text.replace(old_text, new_text), encoding="utf-8")
        return f"Edited {path}."

    def bash(command: str, timeout_s: int = 60) -> str:
        """Run a shell command in the workspace directory and return its exit code and
        output (stdout and stderr together). Use it for ls, grep, find, python and tests."""
        # A new session, so that on timeout we can kill the shell *and* everything it
        # started (a `find` or a server left running would outlive the shell otherwise).
        proc = subprocess.Popen(
            command, shell=True, cwd=root, env=scrubbed_env(root), text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            output, _ = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            output, _ = proc.communicate()
            return f"Error: command timed out after {timeout_s}s and was killed.\n" + \
                truncate_tail(output or "(no output)")
        return f"exit code: {proc.returncode}\n" + truncate_tail(output or "(no output)")

    return [dspy.Tool(f) for f in (read, write, edit, bash)]
