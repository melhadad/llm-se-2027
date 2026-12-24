"""Delegation: a read-only explorer subagent, exposed to the parent as one tool (Part 6).

The child is a whole `Agent` with its own context, a smaller tool set and its own budget.
The parent sees one tool call and the child's final message, never the child's transcript.
"""

from __future__ import annotations

from pathlib import Path

from agent import Agent
from tools import make_tools

import dspy

EXPLORER = """You investigate a codebase and report findings. You cannot modify files.
Answer the question precisely, with file paths and line numbers. Be brief."""

# Every child run is recorded here, so you can compare what the child saw with what it said.
CHILD_RUNS: list[dict] = []


def make_explorer(lm: dspy.LM, root: Path, max_steps: int = 15,
                  max_cost: float = 0.05) -> dspy.Tool:
    read_only = [t for t in make_tools(root) if t.name in ("read", "bash")]

    def explore(question: str) -> str:
        """Delegate a self-contained investigation of the codebase to a fresh agent with
        read-only tools. Returns its findings. Use it for broad searches whose details you
        do not need to keep."""
        child = Agent(lm, read_only, EXPLORER, max_steps=max_steps, max_cost=max_cost)
        result = child.run(question)
        CHILD_RUNS.append({"question": question, "stop": result.stop_reason,
                           "steps": result.steps, "cost": result.usage.cost,
                           "input_tokens": result.usage.input_tokens, "final": result.final})
        return f"[subagent: stop={result.stop_reason}, steps={result.steps}]\n{result.final}"

    return dspy.Tool(explore)
