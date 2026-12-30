---
course: LLM-SE 2027
assignment: Milestone_1
due: Tue 08 Dec evening
weight: 15%
covers: Units W1 (Case study), W2 (SDLC with AI, Specs), W4 (Mental Models of Software Projects)
---

# Milestone 1: Initial Specifications

Each team is working on a single chosen [project](../project/Project%20Topics.md) assigned to it. 

## M1 Deliverables

The M1 projects submission must include:

1. Requirements (built with OpenSpec). They should include: 
      1. Scope decisions
      2. Where AI is used and not used
2. ADRs
3. Glossary of terms [format](../project/Project%20Glossary.md)
4. Verifiability of requirements and project hook. Indicate how each spec item can be verified (that is, describe the claims associated to the requirement and their validation methods). Enter this information in `verifiability.md`
5. Team work journal [format](../project/Team%20Activity%20Journal.md)
6. Session history. - Chat history with AI agent , during the building of the requirements. For Claude, use the `/export` command and save into `history` folder.

Please place the files, in the recommended [project Organizational Structure](../project/Monorepo%20Workflow.md)

---

## M1 Objectives

M1 has two goals:

1. **Engineering.** Prepare specs according to the Spec-Driven-Development methodology, using AI coding agents to explore, formulate and cross-validate the emerging specification.  The four topics we want to apply in this milestone relate to these sections of the syllabus:

  - Specification
  - Verifiability
  - AI module definition
  - Domain mental model definition
2. **Learning.** 
We verify in the grading interview of M1 that you have taken advantage of the work as a learning exercise:

| Code | What we look for in M1 |
|---|---|
| **BL** Self-placement | Each of you knows which Bloom level you have reached in the four M1 topics, and you can show that level without your documents. |
| **PS** Productive struggle | You wrote the first version of the prompt program, the error-handling policy and the thresholds yourselves. You decided between alternatives, and you can say when the second-best option would win. |
| **EF** Expectation failure | You wrote predictions down before you ran anything. At least one of them failed, and you changed an artifact because of it. |
| **OW** Ownership | Your numbers have sources. Your choices are specific to your project. You record the times you overruled the agent. |
| **SU** Shared understanding | Two of you label independently and measure κ. Disagreements are settled and recorded in the glossary. Members review each other's work. |

The artifacts you deliver provide evidence we will analyze during grading. 
Even if your submission has every deliverable file but we cannot extract evidence of learning along these dimensions, you will not get a high grade.

---


### Individual reflection (`docs/reflections/m1-<name>.md`)

The reflection is graded on how specific its evidence is, not on the prose. A reflection that would be true of any team on any project will not be accepted. You may use AI to polish the prose only after you have written the content yourself. Include:

1. **What you owned** in M1, with links, and what you reviewed for others.
2. **Self-placement.** For each of the four topics, the highest Bloom level you can show **without documents**, with one piece of evidence each. Name one level you could not reach at the start of M1.
3. **One decision you made.** The options, the second-best option, and the project-specific condition under which it would have won. Say whether an agent recommended an option, and whether you followed it.
4. **One expectation failure**, with all four parts: the prediction (link to the dated journal entry), the observation (link to the run), the belief you revised, and the artifact you changed.
5. **AI-use assessment.** Which tasks you delegated and why. How you verified the output, and at which level of verification. Which failures occurred and how you triaged them. What was measured before and after each iteration.
6. **Learning practice.** One concrete practice, chosen from the [learning prompts handout](../project/ai-learning-prompts.md) or from your own experience.

---

## Using AI to Learn, not only to Produce

You must use AI heavily while working on the project. The grade, however, rests on what you can explain and defend without your documents. Read [Using AI to Learn, Not Only to Produce](../project/ai-learning-prompts.md) and follow its four rules: **you go first; ask for questions, options and critiques, not decisions; predict before you run; log it.**

---

## How M1 is Checked

Before the session, the grader reviews the artifacts and selects findings. During the session:

- **Self-placement card.** At the start, each of you marks, alone, the highest level you can show now on four topics:
  - Specification
  - Verifiability
  - AI module definition
  - Domain mental model definition
- **General Group Questions**: we prepare a specific list of questions about your project to be answered by the whole group about the overall milestone.
- **Specific Questions on Artifacts**: we prepare specific challenge questions on the artifacts you have submitted - 2 to 4 questions for each owner of various artifacts.
- **Alignment Questions**: we prepare specific questions for each team member to verify the team is aligned on a common project mental model.

In addition to the interview, the milestone grade will be based on an assessment of the delivered artifacts.

