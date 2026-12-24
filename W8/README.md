---
course: LLM-SE 2027
unit: W8
---
# W8: Agent Anatomy

In [Unit W5](../W5/), we described an LLM as a typed component inside a program you develop. 
In this unit, we consider a situation where an LLM controls the program: 
an **agent** is a model calling tools in a loop, and the **harness**
around it builds the context, executes the tool calls, decides when to stop, and sets the
limits of what the agent can and cannot do. We build such a harness from scratch using
`dspy.LM`, and compare it with two real minimal harnesses: [mini-swe-agent](https://mini-swe-agent.com/latest/) and [Pi](https://pi.dev).

We use our usual running example: [W1 triage code](../W1/). In the lab session, we consider how our agent 
can fix a seeded bug in the triage system, extend the system, audit its tests, and summarize an inbox of issues, 
one of which contains an injected instruction.

W9 takes the other side of the same boundary: how to design a software product so that
agents can operate it safely.

## Lectures

| Lecture | Notes | Topics |
|---|---|---|
| 1 (2 h) | [01 Agent Anatomy and the Loop](01%20Agent%20Anatomy%20and%20the%20Loop.md) | Workflows vs. agents; components; the stateless messages protocol; the loop in DSPy; stop conditions; native vs. text tool calls (`dspy.ReAct`); planning; memory |
| | [02 Tools](02%20Tools.md) | Tool calls as tokens (chat templates); how models are trained to call tools; tool design (ACI); minimal core vs. large inventories; failure modes of tool results; indirect prompt injection; the lethal trifecta |
| 2 (2 h) | [03 Context Assembly and Compaction](03%20Context%20Assembly%20and%20Compaction.md) | Layers of the context; instruction files; the cost of context; prompt caching and what invalidates it; progressive disclosure (skills); compaction strategies, measured |
| | [04 Delegation and the Trust Boundary](04%20Delegation%20and%20the%20Trust%20Boundary.md) | Subagents as sub-processes with fresh context; harnesses running with the user's full permissions; permission models from prompts to sandboxes |
| Lab | [lab.md](lab.md), code in [`lab/`](lab/) | Build the loop; break it; read mini-swe-agent and Pi; swap compaction strategies and measure; probe injection and escape; optional subagent |

A suggested split of each lecture: about 50 minutes per note, with 10 minutes on the lab
code (Lecture 1: run the reference agent live on `fix-confidence` and read the transcript;
Lecture 2: show the cache numbers and one compaction transcript).

## Key points

- An agent is a model running tools in a loop. The model API is stateless, so the context
  is a data structure the harness rebuilds on every call.
- Tool schemas and tool results are ordinary tokens in the prompt. Anything that reaches a
  tool result can act as an instruction.
- A minimal core (read, write, edit, bash) composes capability from programs the model
  already knows, at a small fixed context cost, and gives the agent everything the user's
  shell can do.
- Stop conditions are either the model's claim or the harness's limits. Record which one
  fired, and check outcomes with code.
- Prompt caching rewards an append-only context with a stable prefix. Every edit of the
  past (timestamps, new tools, compaction) is paid for in cache misses.
- Compaction strategies forget different things. Observation masking is a cheap, strong
  baseline; a summarizer is a component to specify, evaluate and protect from injection.
- A subagent isolates context at the price of information lost at both ends of the call.
- A harness acts with its user's full authority under the influence of everyone who can
  write into its context. Only limits outside the model bound the damage.

## Courses

- [Addy Osmany Agent Engineer Course](https://addyosmani.com/agents/) - Dec 2026
- [CMU 11-768: AI Agents](https://www.cmu-agents.com/) - Fall 2026
- [Stanford CS 329Z: Engineering AI Agents](https://cs329z.stanford.edu/) - Fall 2026


## Readings

- E. Schluntz, B. Zhang, [*Building effective
  agents*](https://www.anthropic.com/engineering/building-effective-agents), Anthropic,
  December 2024.
- P. Rajasekaran, E. Dixon, C. Ryan, J. Hadfield, [*Effective context engineering for AI
  agents*](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents),
  Anthropic, September 2025.
- M. Zechner, [*What I learned building an opinionated and minimal coding
  agent*](https://mariozechner.at/posts/2025-11-30-pi-coding-agent/), November 2025 (Pi).
- K. Lieret, C. Jimenez, J. Yang, O. Press, [*Building a minimal AI agent from
  scratch*](https://minimal-agent.com/) (the mini-swe-agent tutorial).
- S. Willison, [*The lethal trifecta for AI agents: private data, untrusted content, and
  external communication*](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/),
  June 2025.

### Papers

- S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, Y. Cao, [*ReAct: Synergizing
  Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629), ICLR 2023.
- T. Schick et al., [*Toolformer: Language Models Can Teach Themselves to Use
  Tools*](https://arxiv.org/abs/2302.04761), NeurIPS 2023.
- S. G. Patil, T. Zhang, X. Wang, J. E. Gonzalez, [*Gorilla: Large Language Model Connected
  with Massive APIs*](https://arxiv.org/abs/2305.15334), 2023.
- Y. Qin et al., [*ToolLLM: Facilitating Large Language Models to Master 16000+ Real-world
  APIs*](https://arxiv.org/abs/2307.16789), 2023.
- Z. Wang, Z. Cheng, H. Zhu, D. Fried, G. Neubig, [*What Are Tools Anyway? A Survey from the
  Language Model Perspective*](https://arxiv.org/abs/2403.15452), 2024.
- X. Wang et al., [*Executable Code Actions Elicit Better LLM
  Agents*](https://arxiv.org/abs/2402.01030) (CodeAct), ICML 2024.
- J. Yang, C. E. Jimenez, A. Wettig, K. Lieret, S. Yao, K. Narasimhan, O. Press,
  [*SWE-agent: Agent-Computer Interfaces Enable Automated Software
  Engineering*](https://arxiv.org/abs/2405.15793), NeurIPS 2024.
- T. Sumers, S. Yao, K. Narasimhan, T. Griffiths, [*Cognitive Architectures for Language
  Agents*](https://arxiv.org/abs/2309.02427) (CoALA), TMLR 2024.
- T. Lindenbauer, I. Slinko, L. Felder, E. Bogomolov, Y. Zharov, [*The Complexity Trap:
  Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context
  Management*](https://arxiv.org/abs/2508.21433), DL4C workshop at NeurIPS 2025.
- K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, M. Fritz, [*Not what you've
  signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt
  Injection*](https://arxiv.org/abs/2302.12173), 2023.
- L. Beurer-Kellner et al., [*Design Patterns for Securing LLM Agents against Prompt
  Injections*](https://arxiv.org/abs/2506.08837), 2025.
- E. Debenedetti et al., [*Defeating Prompt Injections by
  Design*](https://arxiv.org/abs/2503.18813) (CaMeL), 2025.

### Background (optional)

- E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, F. Tramèr,
  [*AgentDojo*](https://arxiv.org/abs/2406.13352), NeurIPS 2024 Datasets and Benchmarks.
- K. Hong, A. Troynikov, J. Huber, [*Context Rot: How Increasing Input Tokens Impacts LLM
  Performance*](https://www.trychroma.com/research/context-rot), Chroma, July 2025.
- C. Packer et al., [*MemGPT: Towards LLMs as Operating
  Systems*](https://arxiv.org/abs/2310.08560), 2023.
- Y. Dong et al., [*XGrammar: Flexible and Efficient Structured Generation Engine for Large
  Language Models*](https://arxiv.org/abs/2411.15100), MLSys 2025.
- Anthropic, [*Writing effective tools for agents, with
  agents*](https://www.anthropic.com/engineering/writing-tools-for-agents),
  September 2025.
- J. Hadfield et al., [*How we built our multi-agent research
  system*](https://www.anthropic.com/engineering/multi-agent-research-system), Anthropic,
  June 2025.
- W. Yan, [*Don't Build Multi-Agents*](https://cognition.com/blog/dont-build-multi-agents),
  Cognition, June 2025.
- [AGENTS.md](https://agents.md/) and [Agent Skills](https://agentskills.io/): the
  instruction-file and skill formats.
- Anthropic, [*Prompt caching*](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  (prices, minimum lengths, breakpoints).
- Related courses: CMU [11-768 AI Agents](https://www.cmu-agents.com/) (Fall 2026) and
  Stanford [CS329Z Engineering AI Agents](https://cs329z.stanford.edu/) (Fall 2026). Both
  have students build a harness from scratch before using a framework.
