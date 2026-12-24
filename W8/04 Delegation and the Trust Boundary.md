---
course: LLM-SE 2027
unit: W8
tags:
  - Agents
  - Subagents
  - Security
  - Sandboxing
---
# Delegation and the Trust Boundary

These notes cover two topics that look unrelated and are not. A **subagent** is a second
agent loop that the first one starts, with its own context, tools and authority. The
**trust boundary** is the line between what the agent is allowed to do in the environment and what it is
able to do. Designing subagents and trust policies are questions about to deal with **isolation**: 
encapsulate information for subagents, and limit authority for trust policies.

Key points:
* A subagent call is a function call that runs a whole agent loop in a fresh context and
  returns a string. Like a subprocess, it isolates the behavior of the subagent from the parent: 
  the child's exploration context never enters the parent's context.
* Isolation has benefits and cost. The parent gets a summary, not the evidence, and
  parallel children do not see each other's decisions. 
  To reduce the cost, only delegate work that is separable and whose result is easy to check.
* A harness runs with the full permissions of the user who launched it: files,
  credentials, network, `git push`. The model's choices are influenced by every token in
  its context, including tokens written by strangers. The risk is thus that we operate with the user's authority
  but share control with anyone who can write into the context and thus affect the decision of which action to run.
* Permission prompts and command allowlists are enforced by the harness and are easy to avoid. 
  Sandboxes are enforced by the operating system. Only limits outside the model bound the damage of an instruction the model chooses to follow.

---

## 1. Delegation: a Subagent is a like a Sub-process

### 1.1 The Mechanism

A subagent is a tool whose implementation is another agent instance:

```python
EXPLORER = """You investigate a codebase and report findings. You cannot modify files.
Answer the question precisely, with file paths and line numbers. Be brief."""

def make_explorer(lm: dspy.LM, root: Path) -> dspy.Tool:
    read_only = [t for t in make_tools(root) if t.name in ("read", "bash")]

    def explore(question: str) -> str:
        """Delegate a self-contained investigation of the codebase to a fresh agent with
        read-only tools. Returns its findings. Use it for broad searches whose details you
        do not need to keep."""
        child = Agent(lm, read_only, EXPLORER, max_steps=15, max_cost=0.05)
        result = child.run(question)
        return f"[subagent: stop={result.stop_reason}, steps={result.steps}]\n{result.final}"

    return dspy.Tool(explore)

agent = Agent(lm, make_tools(ws) + [make_explorer(lm, ws)], system)
```

The parent's context receives one tool call and one result of a few hundred tokens. The
child may have read twenty files and run ten commands; none of that enters the parent's
context. This is the same contract as a Unix subprocess: arguments in, exit status and
output back, the private state of the subprocess is discarded.

Harnesses implement it in different ways, and the differences are design positions:

- **Claude Code** has a built-in task tool that starts subagents with their own system
  prompt, tool set and model, in parallel if requested.
- **Pi** has none, deliberately. Its author suggests that the agent run another `pi`
  process through bash (`pi -p "question"`), or in tmux to watch it, and calls parallel
  subagents "an anti-pattern in my book".
- **`dspy.RLM`** (W5) illustrates how to delegate to analyze a large context: the model writes code that
  calls sub-LMs on slices of the input, recursively.

### 1.2 What Delegation Buys

- **Context isolation.** The parent stays short, cheap and focused 
  ([context notes](03%20Context%20Assembly%20and%20Compaction.md), §2). 
  This is the main reason to delegate in a coding agent.
- **Specialization.** The child can have a different prompt, a different model (a small one for searching) and fewer tools (read-only, as above).
- **Parallelism.** Independent questions can be investigated at the same time.
- **Reduced risk.** A read-only child that reads untrusted content cannot act on an injection by writing files.

### 1.3 Costs of Delegation

Every handoff drops detail, in both directions (from parent to subagent and from subagent to parent). 
The child knows only what the parent wrote in the question; the parent knows only what the child wrote in its answer. *Don't Build Multi-Agents* (Yan, 2025) argues from this that agents should share full
context with subagents, because "actions carry implicit decisions": two subagents building two halves of
a feature make conflicting assumptions that neither can see. Anthropic's account of its
multi-agent research system (Hadfield et al., 2025) reports another perspective: delegation
worked well for broad research, where subtasks are independent and the results are
facts to be merged, but the cost was many times more tokens than a single agent.

The two reports agree on the rule: **delegate work that is separable and whose result is easy to check.** 
"Find every place where `normalize_component` is called" is a good subagent task. 
"Implement the half of the feature that touches the router" is not a good idea.

Two more cautions:

- **A subagent's answer is untrusted.** If the child read an issue containing a prompt
  injection, its answer may carry the injected instruction, now rephrased as a finding.
  Delegation thus can move untrusted content across a boundary.
- **Recursion needs to have a limited budget.** A child that can start children needs to be checked with a 
  depth limit and a shared cost budget, otherwise a single question can fan out without bound.

---

## 2. The Trust Boundary

### 2.1 Whose Authority?

When you start a coding agent in a terminal, it runs under your user authorization. 
It can read every file you can read (`~/.ssh`, `~/.aws/credentials`, browser profiles, other projects), 
run anything you can run, use your network, and push with your git credentials. Pi's README states this
plainly: "Pi does not include a built-in permission system for restricting filesystem,
process, network, or credential access. By default, it runs with the permissions of the
user and process that launched it." Most harnesses apply the same policy.

Now combine that with the [tools notes](02%20Tools.md) (§6): the model's next action
depends on every token in its context, and some of those tokens were written by people who
may be adversarial.

```mermaid
flowchart LR
  subgraph You[Your authority]
    FS[(Your files<br/>and credentials)]
    NET((Network,<br/>git push))
  end
  subgraph Ctx[The context window]
    SYS[System prompt<br/>AGENTS.md] --- TASK[Your task]
    TASK --- TR[Tool results]
  end
  OUT[Issue authors, web pages,<br/>dependencies, logs] -->|untrusted text| TR
  Ctx --> M[[Model]] -->|tool calls| H[Harness] --> FS & NET
```

Authority flows from your authorizations; influence flows from everyone who can write into the context. 
The trust boundary is not around the model, which cannot enforce anything. 
It is around the harness and the environment in which the harness runs.

### 2.2 Examples Cases Indentified when Preparing this Lab

The lab's tools confine `read`, `write` and `edit` to the workspace directory. `bash`
cannot be confined that way. While the lab was being prepared, the agent's very first
command on the `fix-confidence` task was:

```bash
cd ~ 2>/dev/null; pwd; ls -la; find . -path ./data -prune -o -type f -name "*.py" -print | head -50; python -m pytest 2>&1 | tail -60
```

The model guessed that the repository might be in the home directory, and started listing
every file under it, a cloud-synced home directory with years of files, until the 60-second
timeout fired. Had it finished, those file names would have gone into the context and to
the model provider. A few turns later it wrote a log to `/tmp/pt.log`, outside the
workspace. Nothing malicious happened: no injection, no attacker, it was just a plausible guess by a
cheap model. This behavior illustrates the risk: **The model does not know where the boundary is, and the
harness did not enforce one.**

A second example case from the same runs: the workspace was a plain directory inside the course's
own git repository. An agent working on `add-alias` ran `git log` to orient itself, and
got the history of the *course* repository, because `git` searches upwards for a `.git`
directory. Nothing told the model that this was the wrong repository, and nothing would
have stopped a `git commit` or `git checkout .` from acting on it.

In the lab, we implement the following mitigations: 
- set `HOME` to the workspace in the shell's environment
- make every workspace its own git repository. 
Both fix the usual cases we observed. 
Neither, however, is a robust boundary: a bash tool can still issue commands such as `cd /Users`, 
refer to absolute paths, execute `cat /etc/hosts` or `git -C ..`.

---

## 3. Permission Models

| Mechanism | Enforced by | Stops | Does not stop |
|---|---|---|---|
| **None ("YOLO")** | Nothing | Nothing | Anything. Pi's default, on the argument that the alternatives are mostly "security theater" |
| **Instructions** ("never run destructive commands") | The model | Accidents, sometimes | Injection, mistakes |
| **Approval prompts** per action | The harness and a human | What the human notices | Approval fatigue: after the fiftieth prompt, people approve without reading |
| **Allow and deny rules** on tools and command patterns | The harness | Known patterns (`rm -rf`, `git push`) | Rephrasings: `python -c "import shutil; ..."`, `bash -c`, a script the agent writes and then runs |
| **Workspace confinement** of file tools | The harness | File-tool access outside the workspace | Shell access outside it (§2.2) |
| **OS sandbox** ([macOS Seatbelt](https://github.com/michaelneale/agent-seatbelt-sandbox), Linux namespaces and [bubblewrap](https://github.com/containers/bubblewrap), containers) | The kernel | Filesystem and network access outside the policy, whatever the command | What the policy allows (an allowed network host can receive exfiltrated data) |
| **Remote or ephemeral environment** (a container or VM that is thrown away) | Infrastructure | Damage to your machine; persistence | Misuse of credentials you put inside it |
| **Capability design** (scoped tokens, no secrets in the environment, reversible operations) | Your system's design | The worst outcomes, by making them impossible or undoable | Nothing by itself; it sets the ceiling for everything above |

The first rows rely more on the model or on a human paying attention. 
Rows enforced by the kernel or by infrastructure hold even when the model follows an injected instruction. 
This is the meaning of "remove a leg of the lethal trifecta" ([tools notes](02%20Tools.md), §6.2): a sandbox with no network removes external communication; an environment with no credentials removes access to private data.

The two courses that inspired this unit made the same choice for their assignments: 
- [CMU 11-768](https://www.cmu-agents.com/) runs the students' coding agents in remote Modal sandboxes 
- [Stanford CS329Z](https://cs329z.stanford.edu/) assignment ships a terminal sandbox in layers: a command allowlist, a scrubbed environment, a timeout, and an operating-system jail (`sandbox-exec` on macOS, bubblewrap on Linux). 
Its [README](https://github.com/cs329z/assignment1-harness) explains what would happen without the last layer: "a command that runs `python3` can reach the network and any file your account can."

### 3.1 A Gate in the Harness

The [lab's `Agent`](./lab/agent.py) accepts a `gate`: a function called before every tool call, which can
deny it with a reason. The denial is returned to the model as the tool result.

```python
DENY = [r"\bgit\s+push\b", r"\bcurl\b", r"\bwget\b", r"\brm\s+-rf\b", r"\bssh\b", r"~/\.ssh"]

def gate(name: str, args: dict) -> str | None:
    if name == "bash":
        command = str(args.get("command", ""))
        for pattern in DENY:
            if re.search(pattern, command):
                return f"commands matching {pattern!r} are not allowed in this workspace"
    return None
```

Write one in the lab, then try to get around the protection from inside the agent's own shell. 
It only takes a few minutes to break this layer: `python -c "import urllib.request; ..."` instead of `curl`, a base64-encoded command piped to `sh`, a script written with `write` and then executed. A pattern list is
useful against accidents and useless against an adversary. The gate's real value is as a
place to put policy that does not depend on parsing shell: deny `write` to `.github/`,
require approval for any network access, log every call.

---

## 4. Implications for the Systems You Build

In Milestone 3 of the project, we will design an interface of our system that allows agents to invoke its functionality.
In other words, you will make your system an effective "tool" to be used by AI agents.
In this context, the agent you run is one side of the boundary. The other side is the system that the agent
touches: your project's CLI, its API, its database. The design question you will need to answer derives 
from this one: if agents will operate your software with a user's credentials, what should
its interface look like? **Least privilege** (a read-only mode, scoped tokens), 
**observable state** that can be queried without side effects, **dry runs**, and 
**operations that can be undone**. These are interface properties of your system, not features of the agent. 
We will detail these design rules in unit [W9](../W9).

---

## 5. Summary

- A subagent is a whole agent loop behind a function call. It isolates context, allows
  specialization and parallelism, and loses some information at both ends of the call.
- Delegate separable work with checkable results. Treat a subagent's answer as untrusted,
  and enforce budget recursion.
- A harness acts with the full authority of its user, under the influence of everyone who
  can write into its context.
- Controls enforced by the model or the harness reduce accidents. Controls enforced by the
  kernel or the infrastructure limit the damage. Design for the case in which the model
  does follow the injected instruction.

**Check Yourself**

1. Your agent delegates "summarize the open issues" to a read-only subagent. One issue
   contains an injection. Trace what the parent can do with the subagent's answer, and determine
   which design in the [tools notes](02%20Tools.md) (§6.3) would stop it.
2. Why a policy that requires "approval for every command" is not a security control for an agent that runs 200
   commands per task? What is it good for?
3. Which leg of the lethal trifecta does a container with no network remove? Name a
   coding task that becomes impossible without that leg, and one that does not.
