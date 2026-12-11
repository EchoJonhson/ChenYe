# ChenYe — AMSC5720 (`v2.1-gpu-ai-ir`) Agent Kernel Suite

> **Target**: CUHK `AMSC5720` Advanced Materials Synthesis (Prof. Ye CHEN)  
> **Runtime**: Antigravity, OpenAI Codex CLI, Claude Code, Cursor, DeepSeek Harness (`AI-IR`: XML AST + Pseudocode `IF/THEN/ASSERT` + TSV Atom Banks)

## What Changed in `v2.1-gpu-ai-ir`

| Component | Path | Purpose & Verification |
| :--- | :--- | :--- |
| **Cognitive Kernel** | [`skills/chenye-perspective/SKILL.md`](skills/chenye-perspective/SKILL.md) | 47-line XML `<AGENT_KERNEL>` with thermodynamic-vs-kinetic axioms (`A1..A5`), precedence (`P1..P5`), anti-sycophancy grammar, and `references/case_atoms.xml` |
| **Exam & Grading Engine** | [`skills/chenye-amsc5720-prof/SKILL.md`](skills/chenye-amsc5720-prof/SKILL.md) | 69-line `<EXAM_ENGINE>` with Dec 1 final revision scope overrides (`references/spoken_cues.tsv`), 21-problem substep rubrics (`references/homework_substeps.tsv`), 48 error deductions (`references/step_deduction_matrix.tsv`), and A4 double-sided spec (`references/a4_sheet_ir.md`) |
| **Deterministic Solvers** | [`skills/amsc5720-solvers/SKILL.md`](skills/amsc5720-solvers/SKILL.md) | 78-line `<SOLVER_PIPELINES>` (`S1..S4`) wired to `amsc5720_knowledge_atoms.tsv` and `amsc5720_visual_topologies.tsv` |
| **GPU Whisper Transcripts** | [`corpus/raw/recordings_whisper/`](corpus/raw/recordings_whisper/) | 15 verbatim RTX 4060 `large-v3` English transcripts covering all 9 recording dates (including `10.21` and `revision_12.1` Dec 1 Final Revision) |
| **Course & Visual Atoms** | [`corpus/atoms/`](corpus/atoms/) | 36 quantitative/spoken knowledge atoms (`amsc5720_knowledge_atoms.tsv`) + 72 serialized diagram topologies (`amsc5720_visual_topologies.tsv`) |
| **Hybrid Retriever** | [`scripts/local_corpus_mcp.py`](scripts/local_corpus_mcp.py) | Local BM25/subword (+ optional `BAAI/bge-m3` dense) retriever over 2,459 chunks (`3.69 ms` warm CLI / `<1 ms` MCP stdio) |
| **Behavioral Ratchet** | [`scripts/run_ratchet.py`](scripts/run_ratchet.py) | Darwin v3.0 optimization over `eval/train.jsonl` (15) & `eval/val.jsonl` (10); sealed `eval/holdout.jsonl` (14) achieved **97.9286 / 100** (`TRAPS: 0`, `SLOP: 0`) — see [`FIDELITY.md`](FIDELITY.md) |
| **Gate & Install** | [`scripts/verify_gates.py`](scripts/verify_gates.py), [`scripts/install_skills.py`](scripts/install_skills.py) | Deterministic `GATE_0..GATE_5` verification and multi-agent deployment |

## Quick Start (Any New Machine — Windows / macOS / Linux)

```bash
# 1. Clone the repository
git clone https://github.com/EchoJonhson/ChenYe.git
cd ChenYe

# 2. One-command install: deploys all 3 AI-IR skills, atom banks, full raw transcripts/slides
#    (15 Whisper transcripts + 14 legacy transcripts + 14 EN slides + exam scope),
#    local_corpus_mcp.py, and builds the offline BM25 index into ~/.gemini/config, ~/.agents, ~/.claude
python scripts/install_skills.py

# 3. Query the local corpus retriever from anywhere (auto-builds index if missing)
python scripts/local_corpus_mcp.py --query "CTAB Au nanorod ascorbic acid" --top-k 4 --benchmark

# 4. Verify all gates (GATE_1..GATE_5 run offline; set AMSC5720_DOCS_DIR to also check GATE_0 raw PDFs/audio)
python scripts/verify_gates.py
```
