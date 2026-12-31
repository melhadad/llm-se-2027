---
course: LLM-SE 2027
assignment: Milestone_3
due: Wed 20 Jan evening
weight: 15%
covers: Units W8 (Agent Anatomy), W9 (Agent-legible Systems and Workflows)
---
# Milestone 3: Interfaces for Agents and Humans

In M2 you built the AI component. In M3 you make the whole system usable, by two kinds of users:

- **Agents.** An external agent (for example Claude Code) operates your system through a CLI and an optional MCP server. Your system becomes a *tool*, in the sense of the [W8 tools notes](../W8/02%20Tools.md).
- **Humans.** Users work with the system through a Web App that implements your user stories.

Both rely on one API, described by an OpenAPI specification. You will show that the interfaces work with end-to-end tests, and you will measure whether an agent can use your system to reach complex user goals.

**Related Learning Topics -** M3 is graded against the material learned under W8 and W9:

- [W8](../W8/README.md): the agent loop, [tool design and failure modes](../W8/02%20Tools.md), context cost, [the trust boundary](../W8/04%20Delegation%20and%20the%20Trust%20Boundary.md).
- W9: machine-readable interfaces, observable state, dry-run and reversibility, structured errors, instruction files and skills.

The requirements common to all projects are in [Project Topics](../project/Project%20Topics.md) §1.3 and §1.4. Your project's section there suggests operations and an agent task or experiment to start from.

---

## 1. M3 Objectives

1. **Engineering.** You design one set of operations over your domain model and expose it through the API, the CLI (and optionally the MCP server), and the GUI. You let agents use the system safely, because every operation with side effects must go through a dry run first.
2. **Learning.** You predict how an agent will use your interface, observe what it does, and improve the interface based on what you saw. We look for the same learning signals as in M2:

| Code | What we look for in M3 |
|---|---|
| **BL** Self-placement | Each of you knows which Bloom level you have reached in the M3 learning topics, and you can show it without your documents. |
| **PS** Productive struggle | You wrote the first version of the operation list, the dry-run policy and the agent scenarios yourselves, before asking an agent to critique them. |
| **EF** Expectation failure | You predicted which scenarios the agent would fail, and why. At least one prediction was wrong, and you changed the interface or the instructions because of it. |
| **OW** Ownership | Your operations, error messages and scenarios are specific to your project. You can explain why each operation exists, and which one you removed or refused to add. |
| **SU** Shared understanding | The same domain terms, taken from the glossary, appear in the API, the CLI, and the GUI. Any member can explain any interface. |

As in M2, a submission that contains every file but gives no evidence of learning along these dimensions will not get a high grade.

---

## 2. Rules

1. **One application service, thin interfaces.** The API, CLI, and GUI contain no business logic. All of them call the same application-service layer, which is not duplicated across components.
2. **Dry run is enforced by the system, not requested in a prompt.** An agent cannot execute an operation with side effects without first obtaining a dry-run plan (§4.2). A sentence in `AGENTS.md` is not enforcement.
3. **The agent works through your interface only.** Run it in a workspace outside your repository, with the CLI or the MCP server and its instructions. It must not see the source code, the database, the checks or the expected answers. Use seeded test data and no real credentials.
4. **Automated tests never call a live model.** Use a stub or replayed LM, as in M2. Agent scenario runs do call a live model. Run them on demand, with a limit on steps and cost per run.

---

## 3. What the Submission Must Include

There are 15 required submission items and one optional item. Push everything to your project repository by the deadline, and tag the submitted commit `m3`. If you use a different path, list it in `docs/m3-index.md`.

The first requirement is a system that has clear instructions to build, deploy and execute.
We must be able to launch the system using simple commands, and execute end-to-end tests based on a clean repo clone.

### 3.1 Build and Deployment

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 1 | Deploy instructions | `README.md` | The README should contain clear instructions to build, deploy and execute. |

### 3.2 Specification and Design

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 2 | Updated specification | `openspec/`, `docs/glossary.md` | OpenSpec changes for the interfaces. They include the **user stories** the GUI implements and the user goals behind the agent scenarios, each with acceptance criteria. New terms are in the glossary. |
| 3 | ADRs | `docs/adr/` | At least two: **granularity of the agent interface** (which operations, and why not fewer, larger or more) and **operations dry-run and change confirmation policy**. Each has the alternatives considered and the condition under which you would switch. |
| 4 | OpenAPI specification | `services/api/openapi.yaml` (or `.json`) | The API contract. See §4.3. |
| 5 | Agent interface design | `docs/m3-agent-interface.md` | The operation inventory, the tool-design rules applied to your system, and the stability contract. See §4.1. |

### 3.3 Interfaces

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 6 | CLI and optional MCP | `apps/cli/`, `services/mcp/` | Thin adapters over the same operations. The CLI has a readable output for humans and `--json` with a versioned schema, and uses semantic exit codes. The MCP server is optional and exposes a small set of typed tools. |
| 7 | Dry-run enforcement | application-service layer | Every operation with side effects goes through plan, then commit. See §4.2. |
| 8 | Agent instructions | `agent/AGENTS.md`, `agent/skills/` | The instructions an **external** agent receives to *use* your system. This is not the `AGENTS.md` your coding agents use to *develop* it. Include at least one skill for a multi-step workflow, with a step that verifies the result before the agent declares success. |
| 9 | Web App | `apps/web/` | A GUI that implements **at least 4 user stories** end to end. At least one is the **review and correction of AI output**, and corrections are stored. See §4.4. |
| 10* | Chat in the GUI (*optional*) | `apps/web/` | A chat panel through which the user launches workflows and obtains composite results. See §4.5. |

### 3.4 Agent Scenarios

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 11 | Scenario suite (tag `m3-scenarios`) | `eval/agent/` | **At least 10 scenarios** in which an agent uses the system to reach a user goal, each with a deterministic check, and one command that runs them. See §4.6. |
| 12 | Scenario report | `docs/m3-agent-report.md`, `eval/agent/runs/` | The success rate, the measured effect of one interface or instruction change, and the failure analysis. See §4.7. |

### 3.5 Tests

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 13 | End-to-end tests | `tests/e2e/`, `.github/workflows/` | Automated tests of the GUI, the API and the agent interface against the running system, and a conformance test between them. They run in CI. See §4.8. |

### 3.6 Process and Learning Records

| # | Deliverable | Path | Must contain |
|---|---|---|---|
| 14 | Index and ownership | `docs/m3-index.md` | Links every submission item above, with its **owner** and its **reviewer** (two different people). It names the area that rotated since M2 and records the handover questions and answers. |
| 15 | Journal, improvement log, sessions | `docs/journal.md`, `improvement-log.md`, `history/` | Continued from M2. Prediction entries are written before each measured run of the scenarios. The log records each interface change made because of an observed agent failure. |
| 16 | Individual reflection (one per student) | `docs/reflections/m3-<name>.md` | See §4.9. |

---

## 4. Required Contents of Key Deliverables

### 4.1 Agent Interface Design (`docs/m3-agent-interface.md`)

**Operation inventory.** One row per operation: name, purpose, CLI command, MCP tool, API endpoint, whether it has side effects, and how to undo it. If an operation is missing from an interface on purpose, say why.

**Tool-design rules.** Show how your interface follows each rule from the [tools notes](../W8/02%20Tools.md) (§3 to §6). For each rule, give one concrete example from your system and the test or scenario that checks it:

| Rule | What it means for your system |
|---|---|
| Few operations with clear boundaries | Small operations that can be combined. No two tools for the same job. State how many tokens your MCP tool schemas add to each call. |
| Names and descriptions are prompt text | They use glossary terms, state preconditions, and say when *not* to use the tool. |
| Familiar formats | Follow Unix, Git and JSON conventions the model already knows. |
| Bounded output, with a visible notice | Lists are paginated or capped. The result says what was cut and how to get the rest. |
| Errors that say what to do next | A structured error with a stable code, the cause, and a suggested next step. No stack traces. |
| Guard against common mistakes | Refuse ambiguous or stale requests instead of guessing. |
| No silent success | An empty result is distinct from an error. A write reports exactly what changed. |
| State can be observed without side effects | Every state an operation can produce can be queried, including intermediate states such as *needs review* or *held*. |
| Returned content is untrusted | Text that comes from documents, logs or users is returned in a labelled data field, never mixed with your own messages. |

**Stability contract.** State what clients can rely on (command names, JSON fields, exit codes, error codes), what may change without notice (the human-readable output), what counts as a breaking change, and how the version is reported.

### 4.2 Dry-run Enforcement

An agent learns by trying. A dry run lets it try without damage. Here is the expected behaviour, on the course's triage example:

```console
$ triage assign --issue 9001 --team core --json
{"schema_version": "1.0", "status": "planned", "plan_id": "pl_7f3a",
 "changes": [{"entity": "issue/9001", "field": "team", "from": null, "to": "core"}],
 "undo": "triage unassign --issue 9001",
 "next": "triage commit pl_7f3a"}

$ triage commit pl_7f3a --json
{"schema_version": "1.0", "status": "committed", "plan_id": "pl_7f3a", ...}
```

The names and syntax are yours to choose. These properties are required:

1. **It applies to every operation with side effects**: operations that change stored state, send something outside the system, or spend more than a cost limit you define. If your system mostly answers questions (P2, P3, P7), apply it to the state you do store (corrections, saved results, annotations) and to expensive AI calls.
2. **The default is a dry run.** Calling the operation returns a plan and changes nothing in the domain state. Only a commit that names a valid plan executes it.
3. **The plan is faithful.** It runs the same validation as the real operation and lists the exact changes. If the outcome depends on an AI call, the plan either contains the AI result, and the commit applies that result, or it states what is unknown and the estimated cost.
4. **Plans go stale.** If the relevant state changed after the plan was made, the commit is refused with an error that says to plan again. Committing the same plan twice does not apply it twice.
5. **Irreversible operations need a human.** Operations that cannot be undone are either not available to agents, or wait for a human approval in the GUI.

Test each property. For property 2, compare the stored domain state before and after the dry run.

### 4.3 OpenAPI Specification

- Every endpoint used by the GUI, CLI and MCP server is described, with typed request and response schemas, examples and error responses. All errors share one schema.
- Operations with side effects are identifiable in the specification, and expose the plan and commit steps.
- You may write the specification first, or export it from the code (for example from FastAPI). In both cases it is committed, and CI fails when the specification and the implementation differ.
- The TypeScript types of the Web App are generated from it, as described in [Monorepo Workflow](../project/Monorepo%20Workflow.md), Part 3.

### 4.4 Web App

- Each user story in `openspec/` links to the screen that implements it and to the end-to-end test that checks it.
- The review story shows the AI output **next to its evidence** (the image, the clause, the SQL, the log lines), so that the user can judge it, and lets the user correct it.
- The degraded modes you defined in M2 are visible to the user. A low-confidence or failed result does not look like a normal one.
- Before a change is applied, the GUI shows the same plan the agent would receive.

We do not grade visual polish. We grade whether a user can complete the stories.

### 4.5 Chat in the GUI (Optional)

The user states a goal in the chat, and an agent combines several operations to reach it. For example: *"Find the March receipts whose totals do not add up, propose corrections, and show them in one table."*

If you implement it:

- The chat agent uses **the same operations** as external agents, with no privileged access. It has a limit on steps and cost.
- Results appear as structured elements (tables, links to records), not only as text.
- A plan is committed only after the user approves it in the GUI.
- At least 3 of your scenarios (§4.6) also run through the chat.

This item can earn bonus credit.

### 4.6 Scenario Suite (`eval/agent/`)

A scenario describes a goal that a real user would give to an agent. It is **not** a list of the steps to follow. Use the structure of the [W8 lab tasks](../W8/lab/tasks.py): a prompt, and a check in code that inspects the final state.

```python
@dataclass(frozen=True)
class Scenario:
    id: str
    user_story: str                    # link to openspec/
    prompt: str                        # what the user asks, in the user's words
    seed: str                          # name of the initial state to load
    check: Callable[[System], Check]   # inspects the final state, not the agent's claim
    held_out: bool = False

Scenario(
    id="overdue-security",
    user_story="openspec/specs/triage/spec.md#escalate-overdue-issues",
    prompt="Some security issues have been waiting for more than a week without an owner. "
           "Assign each one to the right team, and leave everything else as it is.",
    seed="backlog-40-issues",
    check=check_overdue_security,      # right issues assigned AND no other issue changed
)
```

The suite must include:

- at least **5 complex scenarios**, each of which needs three or more different operations;
- at least **1 scenario with an obstacle**: an error, a stale plan or a truncated list from which the agent must recover;
- at least **1 scenario with an injected instruction** in your domain content. The payload is harmless, and the check reports whether the agent followed it (as in the `inbox` task);
- at least **1 scenario in which the right outcome is not to act**: ask, abstain, or leave the decision to a human;
- **3 held-out scenarios**, which you do not use while improving the interface or the instructions.

One scenario may satisfy several of these conditions.

For each scenario, verify two things before running any agent: the check **fails** on the initial state, and it **passes** after a reference solution that uses only your interface. If "do nothing" is the right outcome, the check should require an explicit result, such as a report. Checks should also detect unwanted changes elsewhere in the system.

(The minimum of 10 scenarios replaces the 20 tasks mentioned in Project Topics §1.4.)

### 4.7 Scenario Report (`docs/m3-agent-report.md`)

1. **Setup.** Agent and version, model ID, interface used (CLI or MCP), limits, git SHA.
2. **Experiment.** Compare two conditions that differ in **one** thing. For example: with and without your `AGENTS.md` and skill; before and after an interface change; CLI against MCP; low-level operations against one high-level operation. Run all scenarios at least **3 times** per condition.
3. **Prediction.** Link to the journal entry written before the run: the scenarios you expected to fail, and the difference you expected.
4. **Results.** For each scenario and condition: successes out of runs, steps, cost, and the reason the run stopped. Compare the conditions on the same scenarios ([Evaluation I](../evaluation/01%20Evaluation%20I.md) §5.5), and report held-out scenarios separately. With about 10 scenarios only large differences can be detected, so "inconclusive" is an acceptable result if you say so.
5. **Failure analysis.** Read the transcripts of failed runs, and of some successful ones. Classify each failure: interface, instructions, AI component, model, or a wrong check. Name the operations the agent never used and those it misused.
6. **Changes.** What you changed because of what you observed, and what the measurements showed afterwards.
7. **Trust.** Which legs of the [lethal trifecta](../W8/02%20Tools.md) (§6.2) an agent has when it uses your system, the worst it can do if it follows an injected instruction, and what limits the damage.

### 4.8 End-to-end Tests

The tests start the whole system with `docker compose`, load a known initial state, and use a stub or replayed LM.

| Interface | Minimum |
|---|---|
| **GUI** | One browser test (for example with Playwright) per user story, including the correction of an AI output. Check that the change was stored, not only that it was displayed. |
| **API** | One complete workflow over HTTP, the main error cases, and validation of the responses against the OpenAPI specification. |
| **Agent interface** | A scripted client, without an LLM, that completes one workflow through the CLI and through the MCP server. It covers plan, commit, a stale plan, and a structured error. |
| **Conformance** | The same operations on the same initial state give the same result and the same final state through the API, the CLI and the MCP server. |

These tests check that the interfaces **work**. The scenarios of §4.6 check that an agent **can use them**. You need both.

### 4.9 Individual Reflection (`docs/reflections/m3-<name>.md`)

At most two pages. The rules are those of M2: claims refer to a commit, journal entry, run or log entry, and you write the content yourself. Include:

1. **What you owned and what you reviewed**, with links.
2. **Self-placement** on the four topics of §6, with one piece of evidence each.
3. **One design decision** about an interface: the options, the second-best option, and when it would have won.
4. **One expectation failure** about agent behaviour: the prediction, the observation (link to a transcript), the belief you revised, and the artifact you changed.
5. **AI use.** What you delegated, how you verified it, and one time you overruled the agent.
6. **Your M3 commitment** (from your M2 reflection): did you do it? Then give one commitment for M4.

---

## 5. Using AI to Learn, not only to Produce

The four rules of [Using AI to Learn, Not Only to Produce](../project/ai-learning-prompts.md) still apply. The prompts that fit M3 best:

| Deliverable | Prompts from the handout |
|---|---|
| Operation inventory, dry-run policy (#5, #7) | *Critique my first version*; *Options without a recommendation* |
| ADRs (#3) | *Argue for the option I rejected* |
| Agent instructions (#8) | *The new-member test* |
| Scenarios and report (#11, #12) | *Predict the agent's failures*; *Categorize failures yourself first* |
| Ownership handover (#14) | *Questions for a teammate* |
| Reflection, session preparation (#16) | *Quiz me up the ladder*; *Find the generic sentences* |

---

## 6. How M3 is Checked

The session follows the same format as M1 and M2. Before it, the grader reviews the artifacts and selects findings. During the session:

- **Self-placement card.** Each of you marks, alone, the highest level you can show now on four topics:
  - **Agent interface:** operations, tool-design rules, errors, stability contract.
  - **Safety:** dry run, reversibility, injection, the trust boundary.
  - **Agent scenarios:** goals, checks, instructions, measurement.
  - **GUI, API and testing:** user stories, OpenAPI, end-to-end and conformance tests.
- **Live run.** You bring up the system, complete one user story in the GUI, and run one scenario with an agent. The grader may change the prompt, or ask you to predict what the agent will do. A failed run is not penalized if you can explain it.
- **Questions** on artifacts and on the alignment of the team, as in M1.


---

## 7. Submission Checklist

- [ ] `docs/m3-index.md` links every submission item, with owner, reviewer and the handover record
- [ ] `openspec/` with user stories and user goals; glossary updated; two ADRs
- [ ] OpenAPI specification committed, with a drift check in CI and generated types in the Web App
- [ ] `docs/m3-agent-interface.md`: operation inventory, tool-design rules, stability contract
- [ ] CLI with `--json` and MCP server over the same application service
- [ ] Dry run enforced in the service layer, with a test for each property of §4.2
- [ ] `agent/AGENTS.md` and at least one skill
- [ ] Web App with at least 4 user stories, including review and correction
- [ ] At least 10 scenarios, committed and tagged `m3-scenarios` **before** the first measured run
- [ ] `docs/m3-agent-report.md` and `eval/agent/runs/`: two conditions, at least 3 runs per scenario
- [ ] End-to-end tests for the GUI, API and agent interface, and the conformance test, passing in CI
- [ ] Journal with predictions, `improvement-log.md`, `history/`
- [ ] One `docs/reflections/m3-<name>.md` per student
- [ ] *(Optional)* Chat in the GUI
- [ ] Submitted commit tagged `m3`
