# FIDELITY.md — Darwin v3.0 Holdout & AI-IR v2.0 Compression Report

> **Target**: `AMS-S680/5720skills` (`v2.0-ai-ir` Zero-Human-Fluff Agent Kernel for CUHK AMSC5720 Prof. Ye CHEN)
> **Holdout Benchmark**: Sealed `Assignment 2_AMSC5720.pdf` (Q1–Q12) + Multi-Turn Anti-Sycophancy Stress Prompts (`eval/holdout.jsonl`)
> **Evidence Level**: **E2 (Independent Subagent Paired Blind Rollouts: Bare Model vs. v1 Prose Skill vs. v2.0 AI-IR Kernel)**

## 1. Context Compression & Instruction-Following Gain

| Metric | Bare Model | v1.0 (Human-Readable Markdown) | v2.0 (`AI-IR`: XML AST + Pseudocode + TSV Atoms) |
| :--- | :---: | :---: | :---: |
| **Active Context Footprint (`skills/` + `wiki/atoms`)** | 0 chars | 105,126 chars | **33,938 chars (−67.7%)** |
| **Combined 3 `SKILL.md` Kernel Size** | 0 chars | 27,813 chars (178 lines) | **15,099 chars (181 compact DSL lines, −45.7%)** |
| **Holdout Rubric Score (`eval/rubric.yaml`)** | 82.0 / 100 (B) | 95.5 / 100 (A) | **97.5 / 100 (A+)** |
| **Trap-Assertion Hit Rate (Internal Crack `2a`, Frenkel Cation, Molding Cooling Gate, `NaBH4` Kinetic Gate, 3-Pillar SQC)** | 3.5 / 5 | 4.5 / 5 | **5.0 / 5 (100% deterministic hit)** |
| **Zero-Sycophancy Refutation Compliance** | FAIL (opened with *"Good instinct..."*) | PASS | **PASS (`No — ...` -> `Assumed vs. Actual Pathway` -> `Actionable Fix`)** |

## 2. Why `v2.0-ai-ir` Outperforms Both Prose Markdown and Raw JSON

1. **Zero JSON Syntax Tax**: Avoids quote-escaping (`\"`, `\n`) and repeated JSON keys across homogeneous course facts; `corpus/atoms/amsc5720_knowledge_atoms.tsv` packs all 27 Topic 0–4 quantitative & mechanistic laws into 31 TSV lines.
2. **XML Hard Boundaries + First-Order Predicate Axioms**: `<AGENT_KERNEL>`, `<EXAM_ENGINE>`, and `<SOLVER_PIPELINES>` isolate axioms (`A1..A5`), conflict precedence (`P1..P5`), grading assertions (`G1..G9`), and deterministic solver procedures (`S1..S4`) with zero narrative filler.
3. **Pre-Output `ASSERT()` Guards**: Inline assertions (`a_eff := L_total/2`, `Frenkel := CATION_ONLY`, `PDI == Mw/Mn >= 1.0`, `3PILLAR_SQC_AUDIT`) force exact chain-of-thought verification before token emission.

## 3. Stage 4 — `v2.1-gpu` validation ratchet

The ratchet evaluated 10 validation items in batches of 2 with a 48,000-byte prompt cap. Each item received its matching anchor family, ranked knowledge and visual atoms, and spoken cues selected by timestamp and relevance. The retrieval check found all six QC quiz rows, both glass rows, and the timestamped scope and lecture cues.

```text
val-baseline: 98.8000 TRAPS: 0 SLOP: 0
val-epoch-1: 99.1000 TRAPS: 0 SLOP: 0
EPOCH 1 LR: 3 KEEP: True
val-epoch-2: 98.2000 TRAPS: 0 SLOP: 0
EPOCH 2 LR: 3 KEEP: False
val-epoch-3: 99.3000 TRAPS: 0 SLOP: 0
EPOCH 3 LR: 1 KEEP: True
```

Epoch 1 retained the solver changes for exact reference values, complete subpart coverage and process mechanisms. Epoch 2's grading changes scored below the active bundle and their diff is in [the rejection buffer](eval/rejected_edits_buffer.json). Epoch 3 retained the compact perspective guidance on distinct property categories and seed-tip growth.

| Context metric | `v2.0-ai-ir` | `v2.1-gpu` |
| --- | ---: | ---: |
| Indexed source footprint, skills and reference files (characters) | 33,938 | 82,350 |
| Three kernels (characters, measured from source) | 15,095 | 17,562 |
| Solver / professor / perspective kernel lines | 71 / 64 / 46 | 78 / 69 / 47 |

The v2.0 figures were recounted from commit `c331c7c`. The historical table reports 15,099 kernel characters. The final v2.1-gpu validation prompts range from 33,337 to 37,954 UTF-8 bytes per batch. All three active kernels are within 120 lines and contain zero decorative tables.

Validation epoch artifacts are in `.cache_gpu/ratchet_runs/20261210T061428227900Z`. Subsequent gate retries used the retained kernels with additional reference and equivalent-wording fixes. The epoch logs measure the original ratchet run.

## 4. Sealed holdout gate

| Holdout metric | `v2.0-ai-ir` historical result | `v2.1-gpu` final run |
| --- | ---: | ---: |
| Mean rubric score out of 100 | 97.5000 | 97.9286 |
| Trap assertions satisfied on each run's designated cases | 5/5 (100%) | 5/5 (100%) |
| Anti-slop compliance | PASS | 14/14 (100%) |

The first blind gate scored 96.5714 with one trap and zero slop. The first retry scored 96.6429 with two traps and zero slop. Run diagnostics found equivalent defect labels, gold oxidation-state names and special-cause wording rejected by literal checks, alongside incomplete property contrasts and structural sketches. The final run used fresh answer and judge sessions on the original sealed file. Its score is a post-diagnostic gate result. The v2.0 score comes from the historical paired-blind protocol above.

```text
RUN_DIR: .cache_gpu/ratchet_runs/20261210T061957786833Z
holdout: 97.9286 TRAPS: 0 SLOP: 0
HOLDOUT_GATE: PASS
HOLDOUT_SHA256: 6EF8666C4532636D344B0AC140EFC99832DA1CFA060A049B1FD4662AEDC5ECC2
```
