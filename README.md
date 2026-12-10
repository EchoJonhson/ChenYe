# 5720skills (v2.0 AI-IR Edition) — Zero-Human-Fluff Agent Kernel for AMSC5720 (Prof. Ye CHEN)

> **Design Target**: Compiled strictly for **LLM self-attention efficiency, deterministic instruction following, and pre-output trap assertion** (Claude Code, Codex CLI, Cursor, Gemini CLI, OpenClaw, DeepSeek Harness). Human-oriented narrative prose, decorative markdown tables, and bilingual redundancies are stripped, cutting active skill token footprint by **>66%** while preserving 100% of `AMSC5720` equations, spoken classroom cues, and anti-sycophancy constraints.

## Architecture (`v2.0-ai-ir`)

| Path | Role | Token-Efficiency Pattern |
| :--- | :--- | :--- |
| `corpus/atoms/amsc5720_knowledge_atoms.tsv` | **Lossless Course Atom Bank** | 27 dense `ATOM_ID \| TOPIC \| LAW \| PREMISE \| EQUATION/MECH \| TRAP_ASSERTION` records replacing 8 long narrative wiki chapters |
| `skills/chenye-perspective/SKILL.md` | **Cognitive Kernel (`<AGENT_KERNEL>`)** | First-order axioms (`A1..A5`), strict conflict precedence (`P1..P5`), banned-phrase/refutation AST, and `references/case_atoms.xml` |
| `skills/chenye-amsc5720-prof/SKILL.md` | **Exam & Grading Engine (`<EXAM_ENGINE>`)** | Dec 15 exam invariants, probability-weighted Tier S/A/B sets, 9 deduction assertions (`G1..G9`), and `references/a4_sheet_ir.md` |
| `skills/amsc5720-solvers/SKILL.md` | **Deterministic Solvers (`<SOLVER_PIPELINES>`)** | 4 executable pseudocode procedures (`S1..S4`) with inline `ASSERT()` sanity guards |
| `corpus/raw/` | **Immutable Primary Evidence** | Extracted Markdown from all 14 EN slide PDFs, 8 classroom recording dates (`9.8`–`11.17`), `Assignment 1` + `HW_Q1_Q9`, and `9.16.html` |
| `eval/` & `FIDELITY.md` | **Darwin v3.0 Behavioral Ratchet** | Sealed `Assignment 2` holdout benchmark (`holdout.jsonl`), `rubric.yaml`, and v1 vs. v2 AI-IR blind verification |
| `scripts/transcribe_recordings.py` | **Local GPU Whisper Upgrader** | Domain-prompted `faster-whisper` script for remaining raw audio (`Recording/10.21`) |

## Install

```bash
# Copy the 3 compiled AI-IR skills into your Agent runtime:
cp -r skills/chenye-perspective skills/chenye-amsc5720-prof skills/amsc5720-solvers ~/.claude/skills/
# (or ~/.codex/skills/ , ~/.cursor/skills/ )
```
