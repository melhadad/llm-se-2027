---
course: LLM-SE 2027
unit: W8
tags:
  - Agents
  - Agent loop
  - DSPy
---
# Agent Anatomy and the Agent Loop

In [Unit W5](../W5/), we described an LLM as a typed function inside a program that you write. 
The `forward()` function in a DSPy program decides which predictor runs, in which order, and how many times. 
The model fills in output fields. It may also decides to invoke tools, as in the ReAct strategy.

An agent inverts that control. The model decides what happens next at each step. 
The program we write executes the decision, shows the model what happened, and asks again. 
A program that interacts this way with an LLM is called a **harness**.
This unit introduces what a harness does, and how to engineer it.

Key points:
* An agent is a model calling tools in a loop until it decides to stop. The model chooses
  the next step; the harness executes the next step and reports the result.
* The model API is **stateless**. On every call the harness resends the whole
  conversation. The context is a data structure that the harness rebuilds on every turn. The [context notes](03%20Context%20Assembly%20and%20Compaction.md) describes this component.
* The loop is simple (about 30 lines of code). What makes a harness reliable is its handling of the
  edges: malformed tool calls, failing tools, stop conditions, budgets.
* "The model said it is done" is a claim, not a fact. Stop conditions must be enforced by
  the harness and outcomes checked by code, as in [Unit W6](../evaluation/).

---


## 1. From Prompt Program to Agent

Simon Willison provides a useful definition for 'agent' (Willison 2025): *an LLM agent runs tools in a loop to achieve a goal.*

Anthropic's *Building effective agents* (Schluntz and Zhang, 2024) introduces the distinction between **workflow** and **agent**:

- a **workflow** is a system where "LLMs and tools are orchestrated through predefined code paths";
- an **agent** is a system where "LLMs dynamically direct their own processes and tool
  usage, maintaining control over how they accomplish tasks."

The following table compares an agent with the notion of [*decomposed LLM program*](../W5/01%20LLM%20as%20an%20Unreliable%20Typed%20Function.md) we discussed in Unit W5:

| | W5 complex prompt program | Agent |
|---|---|---|
| Who chooses the next step | `forward()` | The model |
| Number of model calls | Fixed by the code | Unbounded unless the harness bounds it |
| Cost and latency per input | Predictable | A distribution with a long tail |
| Unit of testing | One predictor, one input | A trajectory: a sequence of actions and observations |
| Typical failure | An exception, a contract violation | Wandering, looping, stopping early, doing the wrong thing confidently |
| Where reliability comes from | Deterministic steps between LLM calls | The environment's feedback (tests, compilers) and the harness's guards |

**When to use an agent.** When the workflow cannot be written down in advance and the
environment gives feedback the model can act on, an agent provides the required flexibility and reactivity. 

Fixing a failing test is a good agent use case: you cannot know which files to read until you have read the traceback. When you *can* write the path, write the workflow. A W5 LLM program is cheaper, faster and easier to evaluate.

---

## 2. Anatomy

The generic architecture of an agent is illustrated in this diagram:

```mermaid
flowchart LR
  U([User / task]) --> H
  subgraph H[Harness]
    direction TB
    CA[Context assembly<br/>system prompt, instruction files,<br/>tool schemas, transcript] --> M[[LLM core]]
    M -->|text or tool calls| L{Loop control<br/>stop? budget?}
    L -->|tool calls| X[Tool execution<br/>gate, run, truncate]
    X -->|observations| CA
    CC[Compaction] -.-> CA
  end
  X <--> E[(Environment<br/>files, shell, network)]
  MEM[(Memory<br/>files, notes, sessions)] <-.-> CA
  L -->|final answer| R([Result])
```

In the [Lab](./lab.md), we will consider three distinct implementations of this generic architecture:
- The [Pi](https://pi.dev) agent framework
- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)
- Our own implementation in Python using DSPy

All three implementations follow the same organization:

| Component | What it is | In the lab code | In Pi | In mini-swe-agent |
|---|---|---|---|---|
| **Model core** | The LLM: maps a context to the next message | `dspy.LM` | `pi-ai` (many providers) | `LitellmModel` |
| **Tools** | The action space, and the only way the agent touches anything | `tools.py`: read, write, edit, bash | read, write, edit, bash (+ grep, find, ls) | bash only |
| **Loop** | Call the model, run its tool calls, repeat, decide when to stop | `Agent.run` | `runLoop` in `agent-loop.ts` | `DefaultAgent.run` / `step` |
| **Context** | What the model sees on *this* call | `messages` list | system prompt sections + session entries | `messages` + a context manager |
| **Memory** | What survives beyond one context window | the workspace files | AGENTS.md, session files (organized as a tree) | trajectory file |
| **Planning** | How the next steps are chosen beyond the next one | implicit (the model's reasoning) | implicit; write plans to files | implicit |

The **harness** is everything in this table except the model. The same model would produce different outcomes
under different harnesses, which is why agent leaderboards such as Terminal-Bench and SWE-bench report a *model and harness pair*, not just a model.

The memory taxonomy of Sumers et al. (CoALA, 2023) is a useful vocabulary: 
- *working* memory is the context window; 
- *episodic* memory is the record of past runs (session logs);
- *semantic* memory is facts about the world (a project's AGENTS.md); 
- *procedural* memory is how to do things (skills, and the model's own weights). 

We return to this classification in §8.

---

## 3. The Messages Protocol

A tool-using model is reached through a chat API. One request is a list of messages plus
a list of tool schemas. This is a real request from the lab, abbreviated:

```json
[
  {"role": "system", "content": "You are a coding agent working in a software repository. ..."},
  {"role": "user", "content": "The test suite fails. Find the cause and fix the code ..."},
  {"role": "assistant", "content": "",
   "tool_calls": [{"id": "toolu_01Ab...", "type": "function",
                   "function": {"name": "bash", "arguments": "{\"command\": \"python -m pytest\"}"}}]},
  {"role": "tool", "tool_call_id": "toolu_01Ab...",
   "content": "exit code: 1\n...FAILED tests/triage/test_normalize.py::test_confidence_is_clamped..."}
]
```

The reply is either text (the model is done, or is asking the user something), or one or
more **tool calls**: a name, a JSON string of arguments, and an id.

Three properties of this protocol are central to the design of the harness:

1. **The API is stateless.** The provider remembers nothing between calls. Call *n*
   resends calls 1 to *n−1* in its session context. The context is a list that you build. 
   You can change the context between calls: that is what compaction does ([context notes](03%20Context%20Assembly%20and%20Compaction.md), §6).
2. **Pairing is strict.** Every tool call id must be answered by exactly one `tool`
   message, before the next assistant message. Drop one, or reorder them, and the provider
   rejects the request. Compaction strategies must respect this (lab, [`compaction.py`](./lab/compaction.py)).
3. **Roles are a convention rendered into tokens.** The model never sees JSON. The
   provider renders the list through a *chat template* into one token sequence
   ([tools notes](02%20Tools.md), §1). A `tool` message is just a sequence of tokens in the same sequence.

---

## 4. The Loop in Code

DSPy exposes the raw protocol to interface with an LLM API provider: `dspy.LM` can be called with `messages=` and `tools=` and returns the model's reply without any signature or adapter. That is what we need to write an agent loop.
Here is the core of the lab's agent, simplified because it is still without budgets, compaction and accounting:

```python
import json
import dspy

def tool_schema(tool: dspy.Tool) -> dict:
    """The JSON schema the model sees. Name, docstring and parameter names are prompt text."""
    return {"type": "function",
            "function": {"name": tool.name, "description": tool.desc,
                         "parameters": {"type": "object", "properties": tool.args,
                                        "required": [k for k, v in tool.args.items()
                                                     if "default" not in v]}}}

def run_agent(lm: dspy.LM, tools: list[dspy.Tool], system: str, task: str,
              max_steps: int = 30) -> tuple[str, list[dict]]:
    by_name = {t.name: t for t in tools}
    schemas = [tool_schema(t) for t in tools]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]

    for _ in range(max_steps):
        out = lm(messages=messages, tools=schemas)[0]
        if isinstance(out, str) or not out.get("tool_calls"):        # no tool call: done
            text = out if isinstance(out, str) else out["text"]
            messages.append({"role": "assistant", "content": text})
            return text, messages

        calls = out["tool_calls"]
        messages.append({"role": "assistant", "content": out.get("text") or "",
                         "tool_calls": [{"id": c.id, "type": "function",
                                         "function": {"name": c.function.name,
                                                      "arguments": c.function.arguments}}
                                        for c in calls]})
        for c in calls:                                     # one tool message per call, in order
            try:
                result = str(by_name[c.function.name](**json.loads(c.function.arguments)))
            except Exception as e:                          # errors are observations, not crashes
                result = f"Error: {type(e).__name__}: {e}"
            messages.append({"role": "tool", "tool_call_id": c.id, "content": result})

    return "", messages                                     # stopped by the step limit

lm = dspy.LM("anthropic/claude-haiku-5-5", cache=False)    # cache=False: see below
```

Points worth noticing:

- **Tools are Python functions.** `dspy.Tool(f)` reads the function's name, docstring and
  type hints and produces the argument schema (`tool.args`). When the model calls the
  tool, `dspy.Tool.__call__` validates the arguments against that schema before running
  the function, so a wrong type becomes an exception, and the exception is returned as a message.
- **Failures are returned to the model as text.** An unknown tool, invalid JSON, a
  failed command: the model reads the error and tries something else. A harness that
  raises on a bad tool call would end the run on the first typo.
- **`cache=False`.** DSPy caches LM responses by default. In an agent this replays an old
  trajectory for free and hides the cost you are trying to measure. This is DSPy's
  *response* cache. The provider's *prompt* cache is a different mechanism ([context notes](03%20Context%20Assembly%20and%20Compaction.md), §4).
- **A quirk of `dspy.LM`.** A reply with no tool calls comes back as a bare `str`, a reply
  with tool calls as a dict. The harness normalizes both.

The lab version ([`W8/lab/agent.py`](./lab/agent.py)) adds budgets, a compaction hook, a permission gate
and token accounting, it takes about 200 lines of code. 

This agent is already quite effective: on the lab's `fix-confidence` task (a seeded bug
in the W1 triage code makes one test fail), Haiku 5.5 typically runs the tests, reads
`normalize.py`, finds `1.0 <= number` where `1.0 < number` was meant, edits it, reruns the
tests and stops. This takes 5 to 8 model calls, 15k to 30k input tokens, and costs $0.001 to $0.002 per run.

---

## 5. Stop Conditions

A loop needs a reason to stop. There are two kinds: the model decides it is done, or the
harness decides it has spent enough.

| Stop condition | Who decides | Examples |
|---|---|---|
| No tool call in the reply | Model | The lab agent, Pi, most chat-style harnesses |
| An explicit "finish" action | Model | `finish` tool in `dspy.ReAct`; `submit` in `dspy.ReActV2`; mini-swe-agent's `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` |
| Step limit | Harness | `max_iters` in `dspy.ReAct`; `step_limit` in mini-swe-agent |
| Cost limit | Harness | `cost_limit` (default $3) in mini-swe-agent; `max_cost` in the lab |
| Wall-clock limit | Harness | `wall_time_limit_seconds` in mini-swe-agent |
| Context overflow | Provider | The request is rejected; `dspy.ReAct` truncates and retries, then stops |
| Repeated format errors | Harness | mini-swe-agent exits after 3 consecutive unparseable replies |
| Interrupt or abort | User | Pi passes an `AbortSignal` through the stream and every tool |
| A hook says stop | Harness extension | Pi's `finishTurn` returning `{action: "end"}` |

Design choices differ across harnesses: Pi deliberately has no step
limit. Zechner: "The loop just loops until the agent says it's done." It is an
interactive tool with a human watching, who can press Escape. mini-swe-agent is built to
run thousands of SWE-bench instances unattended, so it has a step limit, a cost limit and a
wall-clock limit, and records which one fired.

Two interruption patterns must be considered:

- **Premature stop.** The model replies "I've fixed the bug" without running the tests.
  The loop ends correctly; the outcome is wrong. Only an external check catches this type of "wrong completion".
  This is why every lab task has a deterministic `check()` in [`tasks.py`](./lab/tasks.py) that never asks
  the model.
- **Non-termination.** The model re-reads the same file, or retries the same failing
  command, until a limit fires. Limits turn an infinite loop into a bounded cost. 

When a limit fires, a harness has two options: return nothing, or ask once more for a
final answer. `dspy.ReActV2` does the second: on `max_iters` it calls the model once with
`tool_choice` forced to `submit`, so the program still returns its declared outputs. Either
way, **record the stop reason** as data (`termination_reason` in `dspy.ReActV2`,
`exit_status` in mini-swe-agent, `stop_reason` in the lab). A success rate that mixes
"finished" with "hit the step limit and guessed" would lead to wrong interpretation.

---

## 6. Two Ways to Express a Tool Call

Native tool calling, as in §4, relies on the API provider: the model was trained to emit tool
calls in its own format, and the API parses them into `tool_calls`. The older alternative
puts the protocol in the prompt and parses text. DSPy has both, and comparing them shows
what the advantages of the native protocol:

`dspy.ReAct` (about 100 lines in `dspy/predict/react.py`; read it) is a text protocol
expressed as a signature:

```python
react = dspy.ReAct("task -> summary", tools=make_tools(workspace), max_iters=25)
pred = react(task="The test suite fails. Find the cause and fix the code.")
pred.trajectory  # {"thought_0": ..., "tool_name_0": "bash", "tool_args_0": {...}, "observation_0": ..., ...}
```

Internally, each step is one `dspy.Predict` call on a signature with output fields
`next_thought`, `next_tool_name` (a `Literal` of the tool names plus `finish`) and
`next_tool_args` (a `dict`). The whole trajectory so far is formatted into one input
field, `trajectory`, and sent again on every call.

| | Native tool calls (lab, Pi) | Text protocol (`dspy.ReAct`) |
|---|---|---|
| Format of the call | The model's trained format, parsed by the provider | Fields of a DSPy signature, parsed by the adapter |
| Works with | Models and APIs that support tool calling | Any model that follows the adapter's format |
| Transcript | Append-only list of messages | Re-rendered into one string every step |
| Prompt cache | The prefix is stable, so it caches ([context notes](03%20Context%20Assembly%20and%20Compaction.md), §4) | The trajectory string is rebuilt, so less of it is reused |
| Parallel calls | Several calls per reply | One call per step |
| Optimizable by DSPy | Not directly | Yes: the instructions are signature text, and demos can be bootstrapped |
| Stop | No tool call | The `finish` tool, then a separate `extract` call for the outputs |

A third option looks at the action as *code*: the model writes a Python or bash snippet and the
harness executes it (CodeAct, Wang et al., 2024). mini-swe-agent's single bash tool is
this idea in its simplest form, and `dspy.RLM` from W5 uses the same idea applied to
exploring a large context. Actions as code compose: one action can loop, filter and call
other functions, where a JSON tool call does one thing.

DSPy 3.3 also ships `dspy.ReActV2` (experimental), which uses native tool calls
(`dspy.ToolCalls`) and a `dspy.History` transcript inside a signature, which makes it possible 
to implement the Pi method with DSPy.

---

## 7. Planning

Planning is the process through which an agent chooses steps beyond the next one. 
There are three levels:

- **Implicit.** The model reasons before each call (reasoning tokens, or `next_thought`
  in `dspy.ReAct`) and the plan lives only there. This is the default in all three
  harnesses above.
- **Externalized.** The plan is written to a place the model will see again: a to-do
  tool, or a `PLAN.md` / `TODO.md` file. This is Pi's method: "Write plans to files." 
  The advantage is that a plan in a file survives compaction; a plan in a reasoning chain would not.
- **Separated.** A planning phase produces a plan that a human or a check approves, then
  an execution phase carries it out, often in a fresh context. This is a workflow built
  out of agents.

---

## 8. Memory

| Kind (CoALA) | Lifetime | Where it lives in a coding agent |
|---|---|---|
| Working | One model call | The context window |
| Episodic | Across runs | Session logs and trajectories (Pi keeps sessions as a tree, in files) |
| Semantic | Across runs | Instruction files (AGENTS.md), notes the agent writes, the repository itself |
| Procedural | Across runs | Skills ([context notes](03%20Context%20Assembly%20and%20Compaction.md), §5), and the model's weights |

For coding agents the dominant memory is plain files: the repository, its instruction
files, a progress file. They are inspectable, diffable and versioned. 
One caution, which the [tools notes](02%20Tools.md) develop (§6): **memory that an agent writes is input
to the next run.** If untrusted text reaches a notes file, it will be read back next time
with the authority of "my own notes".

---

## 9. Summary

- An agent is a model running tools in a loop. The harness builds the context, executes
  tool calls, and decides when to stop.
- The API is stateless: the context is rebuilt and resent on every call, which makes it a
  data structure the harness controls.
- Tool calls are paired with results by id. Every failure is returned to the model as
  text.
- Stop conditions are either the model's claim ("done") or the harness's limits. Record
  which one fired, and check outcomes with code.
- Text protocols (`dspy.ReAct`) and native tool calls trade portability and
  optimizability against an append-only, cacheable transcript.
- Plans and memories that must survive belong in files.

**Check Yourself**

1. The model API is stateless. List three things a harness can do *because* of this that
   it could not do if the provider kept the conversation.
2. Your agent's success rate is 80% with `max_steps=30`. What else must you report before
   that number means anything?
3. `dspy.ReAct` re-renders the whole trajectory into one string on every step. What does
   that cost compared with an append-only message list? What does it buy?
4. Why does mini-swe-agent have a cost limit and Pi does not? Which would you need for an
   agent that runs in CI on every pull request?

---

## References

- E. Schluntz, B. Zhang, [*Building effective
  agents*](https://www.anthropic.com/engineering/building-effective-agents), Anthropic,
  December 2024. Source of the workflow / agent distinction (§1).
- S. Willison, [*I think "agent" may finally have a widely enough agreed upon definition to
  be useful jargon now*](https://simonwillison.net/2025/Sep/18/agents/), September 2025.
  Source of "an LLM agent runs tools in a loop to achieve a goal" (§1).
- T. Sumers, S. Yao, K. Narasimhan, T. Griffiths, [*Cognitive Architectures for Language
  Agents*](https://arxiv.org/abs/2309.02427) (CoALA), arXiv 2023; TMLR 2024. Memory
  taxonomy (§2, §8).
- M. Zechner, [*What I learned building an opinionated and minimal coding
  agent*](https://mariozechner.at/posts/2025-11-30-pi-coding-agent/), November 2025. Pi's
  design: no step limit (§5), plans in files (§7).
- X. Wang et al., [*Executable Code Actions Elicit Better LLM
  Agents*](https://arxiv.org/abs/2402.01030) (CodeAct), ICML 2024. Actions as code (§6).
- S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao, [*ReAct: Synergizing
  Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629), ICLR 2023.
  The pattern behind `dspy.ReAct` (§6).
- C. E. Jimenez, J. Yang, A. Wettig, S. Yao, K. Pei, O. Press, K. Narasimhan,
  [*SWE-bench: Can Language Models Resolve Real-world GitHub
  Issues?*](https://arxiv.org/abs/2310.06770), ICLR 2024. Leaderboard:
  [swebench.com](https://www.swebench.com/) (§2).
- [Terminal-Bench](https://www.tbench.ai/), Stanford and Laude Institute, 2025 (§2).

### Systems

- O. Khattab et al., [*DSPy: Compiling Declarative Language Model Calls into
  Self-Improving Pipelines*](https://arxiv.org/abs/2310.03714), ICLR 2024.
  Documentation: [dspy.ai](https://dspy.ai/); source of `dspy.ReAct`:
  [`dspy/predict/react.py`](https://github.com/stanfordnlp/dspy/blob/main/dspy/predict/react.py).
- [Pi](https://pi.dev), M. Zechner's minimal coding agent.
- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent), the SWE-agent team's
  minimal harness; tutorial: K. Lieret, C. Jimenez, J. Yang, O. Press, [*Building a
  minimal AI agent from scratch*](https://minimal-agent.com/).
