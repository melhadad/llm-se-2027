"""A minimal tool-using agent: messages, tool calls, loop.

The model is reached through `dspy.LM`, called with a raw list of chat messages and a
list of tool schemas. No signature and no adapter: this is the same request an
OpenAI-compatible chat completions API receives, sent through LiteLLM to whichever
provider `LLM_MODEL` names.
"""

from __future__ import annotations

import json  # noqa: F401 - you will need it in run() and execute()
from dataclasses import dataclass, field
from typing import Any, Protocol

from tools import Gate

import dspy

Message = dict[str, Any]


@dataclass
class Usage:
    """Token and cost accounting, summed over every model call of one run."""

    calls: int = 0
    input_tokens: int = 0  # every prompt token sent, cached or not
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost: float = 0.0
    peak_context: int = 0  # largest single prompt: how full the window got

    def add(self, entry: dict[str, Any], *, agent_call: bool = True) -> None:
        """Add one `lm.history` entry. Calls made by a compactor are not agent calls:
        they cost money but say nothing about how full the agent's context was."""
        u = entry.get("usage") or {}
        details = dict(u.get("prompt_tokens_details") or {})  # OpenAI-style cache counts
        self.calls += 1
        self.input_tokens += u.get("prompt_tokens") or 0
        self.output_tokens += u.get("completion_tokens") or 0
        self.cache_read_tokens += (u.get("cache_read_input_tokens")
                                   or details.get("cached_tokens") or 0)
        self.cache_write_tokens += u.get("cache_creation_input_tokens") or 0
        self.cost += entry.get("cost") or 0.0
        if agent_call:
            self.peak_context = max(self.peak_context, u.get("prompt_tokens") or 0)


@dataclass
class RunResult:
    final: str
    stop_reason: str  # done | max_steps | budget | context_overflow | error
    steps: int
    usage: Usage
    messages: list[Message]  # the final context, after any compaction
    compactions: int = 0
    denied_calls: list[str] = field(default_factory=list)
    trace: list[Message] = field(default_factory=list)  # every message ever sent, in order


class Compactor(Protocol):
    """Decides, before each model call, whether to rewrite the transcript."""

    def maybe_compact(self, messages: list[Message], context_tokens: int) -> list[Message] | None:
        """Return a new, shorter message list, or None to leave the transcript alone."""
        ...


def tool_schema(tool: dspy.Tool) -> dict[str, Any]:
    """The JSON schema the model sees for one tool, in OpenAI function-calling format.

    `dspy.Tool` reads the name, the docstring and the typed parameters of a Python
    function. Everything in this dictionary is rendered into the prompt.
    """
    args = tool.args or {}
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.desc,
            "parameters": {
                "type": "object",
                "properties": args,
                "required": [k for k, v in args.items() if "default" not in v],
            },
        },
    }


def _tool_call_to_dict(call: Any) -> dict[str, Any]:
    """LiteLLM returns tool-call objects; the next request needs plain OpenAI-format dicts."""
    return {
        "id": call.id,
        "type": "function",
        "function": {"name": call.function.name, "arguments": call.function.arguments or "{}"},
    }


class Agent:
    def __init__(
        self,
        lm: dspy.LM,
        tools: list[dspy.Tool],
        system: str,
        *,
        max_steps: int = 30,
        max_cost: float = 0.50,
        compactor: Compactor | None = None,
        gate: Gate | None = None,
    ) -> None:
        self.lm = lm
        self.tools = {str(t.name): t for t in tools}
        self.schemas = [tool_schema(t) for t in tools]
        self.system = system
        self.max_steps = max_steps
        self.max_cost = max_cost
        self.compactor = compactor
        self.gate = gate

    def run(self, task: str) -> RunResult:
        """Run the agent on one task until a stop condition fires.

        TODO (Part 1). Start from `messages = [system, user(task)]`, then repeat, at most
        `self.max_steps` times:

        1. Stop with reason "budget" if `usage.cost >= self.max_cost` (check before
           spending, not after).
        2. If there is a compactor, call `self.compactor.maybe_compact(messages,
           context_tokens)`; if it returns a list, it replaces `messages` (count it).
           A summarizing compactor calls the model too, through the same `self.lm`:
           add the `self.lm.history` entries it created with `agent_call=False`.
        3. Call `self.lm(messages=messages, tools=self.schemas)` and take element [0].
           If the call raises, stop with "context_overflow" when the exception's class
           name contains "ContextWindow", otherwise "error".
        4. `usage.add(self.lm.history[-1])`; remember the prompt size
           (`history[-1]["usage"]["prompt_tokens"]`) as `context_tokens` for step 2.
        5. The output is either a bare `str` (no tool calls) or a dict with "text" and
           maybe "tool_calls". No tool calls: append the assistant message and stop
           with "done".
        6. Otherwise append ONE assistant message carrying all the tool calls (use
           `_tool_call_to_dict`), then ONE "tool" message per call, in order, with the
           matching `tool_call_id`, whose content is `self.execute(...)`.

        If the loop ends without stopping, the reason is "max_steps".
        Return a `RunResult` in every case. Besides `messages` (the final context), fill
        `trace`: every message you append, in order, plus a marker such as
        {"role": "compaction", "step": step} at each compaction. Compaction rewrites
        `messages`; `trace` is what you will read in Part 4 to see what was forgotten.
        """
        raise NotImplementedError

    def execute(self, name: str, raw_args: str | None, denied: list[str]) -> str:
        """Run one tool call and return its result as a string. Never raise.

        TODO (Part 1). In order:
        - unknown tool name: return an error that lists the available tools;
        - `raw_args` is not valid JSON, or not a JSON object: return an error that asks
          the model to re-issue the call;
        - if `self.gate` is set and returns a reason: append a short description of the
          call to `denied` and return "Denied by policy: <reason>";
        - otherwise call the tool with the parsed arguments and return `str(result)`;
          any exception (including schema validation by `dspy.Tool`) becomes
          "Error: <ExceptionType>: <message>".
        """
        raise NotImplementedError
