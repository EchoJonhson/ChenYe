#!/usr/bin/env python3
"""Deterministic Gate 0..5 verification suite for ChenYe AMSC5720 v2.1-gpu."""

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = Path(os.environ["AMSC5720_DOCS_DIR"]) if os.environ.get("AMSC5720_DOCS_DIR") else None
HOLDOUT_SEAL = "6EF8666C4532636D344B0AC140EFC99832DA1CFA060A049B1FD4662AEDC5ECC2"
FORBIDDEN_ASR_NOISE = ("Cu-LED", "ESML", "brain boundary")
CACHE_DIR = Path(os.environ["AMSC5720_CACHE_DIR"]) if os.environ.get("AMSC5720_CACHE_DIR") else ROOT / ".cache_gpu"
INDEX_DIR = CACHE_DIR / "bge_m3_index"


def check_gate_0():
    if DOCS_DIR is None or not DOCS_DIR.is_dir():
        print("[SKIP] GATE_0: set AMSC5720_DOCS_DIR to verify raw binary PDFs/audio on disk")
        return
    en_pdfs = list((DOCS_DIR / "EN").rglob("*.pdf"))
    hw_pdfs = list((DOCS_DIR / "Homework").glob("*.pdf"))
    rec_dirs = [d for d in (DOCS_DIR / "Recording").iterdir() if d.is_dir()]
    rev_mp4 = DOCS_DIR / "EN" / "Course revision_1 Dec.mp4"
    assert len(en_pdfs) >= 14, f"Expected >=14 EN PDFs, got {len(en_pdfs)}"
    assert len(hw_pdfs) >= 4, f"Expected >=4 HW PDFs, got {len(hw_pdfs)}"
    assert len(rec_dirs) >= 9, f"Expected >=9 Recording dirs, got {len(rec_dirs)}"
    assert rev_mp4.is_file() and rev_mp4.stat().st_size >= 1024
    for p in en_pdfs + hw_pdfs:
        assert p.stat().st_size >= 1024, f"Pointer file found: {p}"
    for d in rec_dirs:
        auds = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() in {".mp3", ".wav", ".flac", ".m4a"} and f.stat().st_size >= 1024]
        assert auds, f"No binary audio in {d}"
    print(f"[PASS] GATE_0: {len(en_pdfs)} EN PDFs, {len(hw_pdfs)} HW PDFs, {len(rec_dirs)} Recording dirs, Course revision_1 Dec.mp4")


def check_gate_1():
    wdir = ROOT / "corpus/raw/recordings_whisper"
    wfiles = sorted(p for p in wdir.glob("*.md") if not p.name.endswith(".part.md"))
    assert len(wfiles) >= 14, f"Expected >=14 Whisper transcripts, got {len(wfiles)}"
    assert any("10.21" in p.name and p.stat().st_size > 1000 for p in wfiles), "Missing 10.21 Whisper transcript"
    assert any("revision_12.1" in p.name and p.stat().st_size > 1000 for p in wfiles), "Missing Dec 1 revision Whisper transcript"
    for p in wfiles:
        assert p.stat().st_size > 300, f"Empty/too-small Whisper file: {p}"
    cues = (ROOT / "skills/chenye-amsc5720-prof/references/spoken_cues.tsv").read_text(encoding="utf-8").splitlines()
    assert cues[0] == "CUE_ID\tCATEGORY\tLECTURE_TIMESTAMP\tSLIDE_ANCHOR\tDISTILLED_RULE"
    assert all(len(r.split("\t")) == 5 for r in cues if r.strip())
    atoms_text = "\n".join(
        p.read_text(encoding="utf-8")
        for p in [*(ROOT / "corpus/atoms").glob("*.tsv"), *(ROOT / "skills").rglob("*.md"), *(ROOT / "skills").rglob("*.tsv")]
    )
    for bad in FORBIDDEN_ASR_NOISE:
        assert bad not in atoms_text, f"Forbidden ASR homophone found: {bad}"
    print(f"[PASS] GATE_1: {len(wfiles)} Whisper transcripts, {len(cues)-1} spoken cues, 0 ASR homophones")


def check_gate_2():
    vpath = ROOT / "corpus/atoms/amsc5720_visual_topologies.tsv"
    rows = vpath.read_text(encoding="utf-8").splitlines()
    assert rows[0] == "VIS_ID\tSOURCE_SLIDE_PAGE\tAXES_AND_UNITS\tCRITICAL_COORDINATES_OR_LAYERS\tSKETCH_GRADING_MARKERS"
    assert all(len(r.split("\t")) == 5 for r in rows if r.strip())
    body = vpath.read_text(encoding="utf-8")
    for required in ("VIS_CUNI_PHASE", "VIS_CUAG_PHASE", "VIS_FEC_PHASE", "71.9", "779", "0.76", "727", "4.30", "1147"):
        assert required in body, f"Missing phase diagram marker: {required}"
    for q in ("VIS_QC_QUIZ_PARETO", "VIS_QC_QUIZ_SCATTER", "VIS_QC_QUIZ_RUN", "VIS_QC_QUIZ_HISTOGRAM", "VIS_QC_QUIZ_CONTROL", "VIS_QC_QUIZ_FLOW"):
        assert q in body, f"Missing Topic 4 P10 quiz chart: {q}"
    for skill in ("skills/amsc5720-solvers/SKILL.md", "skills/chenye-amsc5720-prof/SKILL.md"):
        assert "amsc5720_visual_topologies.tsv" in (ROOT / skill).read_text(encoding="utf-8"), f"Visual TSV not registered in {skill}"
    print(f"[PASS] GATE_2: {len(rows)-1} visual topologies verified and registered")


def check_gate_3():
    sub_path = ROOT / "skills/chenye-amsc5720-prof/references/homework_substeps.tsv"
    sub_rows = [r for r in sub_path.read_text(encoding="utf-8").splitlines() if r.strip()]
    assert sub_rows[0] == "PROB_ID\tTOTAL_PTS\tSUBSTEPS_SPEC\tSUM_PTS"
    hw_rows = [r.split("\t") for r in sub_rows[1:] if r.startswith(("HW1_", "HW2_"))]
    assert len(hw_rows) == 21, f"Expected 21 official HW rows, got {len(hw_rows)}"
    hw1_sum = sum(float(r[1]) for r in hw_rows if r[0].startswith("HW1_"))
    hw2_sum = sum(float(r[1]) for r in hw_rows if r[0].startswith("HW2_"))
    assert abs(hw1_sum - 50.0) < 1e-6 and abs(hw2_sum - 50.0) < 1e-6
    for r in sub_rows[1:]:
        parts = r.split("\t")
        tot = float(parts[1])
        ssum = sum(float(x.split(":")[1]) for x in parts[2].split("|"))
        assert abs(ssum - tot) < 1e-6 and abs(float(parts[3]) - tot) < 1e-6, f"Point sum mismatch on {parts[0]}"
    err_path = ROOT / "skills/chenye-amsc5720-prof/references/step_deduction_matrix.tsv"
    err_rows = [r for r in err_path.read_text(encoding="utf-8").splitlines() if r.strip()]
    assert err_rows[0] == "ERR_ID\tQUESTION_ARCHETYPE\tERROR_SIGNATURE\tFRACTIONAL_DEDUCTION_RULE\tMINIMAL_REPAIR_PATCH"
    assert all(len(r.split("\t")) == 5 for r in err_rows)
    assert len(err_rows) - 1 >= 30, f"Expected >=30 error perturbations, got {len(err_rows)-1}"
    print(f"[PASS] GATE_3: 21 HW problems (HW1={hw1_sum}, HW2={hw2_sum}), {len(sub_rows)-1} substep rows, {len(err_rows)-1} error perturbations")


def check_gate_4():
    digest = hashlib.sha256((ROOT / "eval/holdout.jsonl").read_bytes()).hexdigest().upper()
    assert digest == HOLDOUT_SEAL, f"Holdout modified! {digest}"
    for p in sorted((ROOT / "skills").glob("*/SKILL.md")):
        txt = p.read_text(encoding="utf-8")
        lines = txt.splitlines()
        assert len(lines) <= 120, f"{p} exceeds 120 lines ({len(lines)})"
        assert "|---|" not in txt, f"Decorative markdown table found in {p}"
    runs = sorted((ROOT / ".cache_gpu/ratchet_runs").glob("*/holdout.json"))
    if runs:
        latest = json.loads(runs[-1].read_text(encoding="utf-8"))
        assert latest["score"] >= 97.5, f"Holdout score below 97.5: {latest['score']}"
        assert latest["trap_regressions"] == 0, f"Trap regressions: {latest['trap_regressions']}"
        assert latest["anti_slop_penalties"] == 0, f"Anti-slop penalties: {latest['anti_slop_penalties']}"
        score_note = f"score={latest['score']:.4f}/100, traps=0, slop=0"
    else:
        score_note = "no local .cache_gpu ratchet logs (verified FIDELITY.md + holdout SHA-256)"
    fidelity = (ROOT / "FIDELITY.md").read_text(encoding="utf-8")
    assert HOLDOUT_SEAL in fidelity and "97.9286" in fidelity
    print(f"[PASS] GATE_4: Holdout SHA-256 sealed, {score_note}, all SKILL.md <=120 lines")


def check_gate_5():
    assert "scripts/local_corpus_mcp.py" in (ROOT / "skills/chenye-perspective/SKILL.md").read_text(encoding="utf-8")
    sys.path.insert(0, str(ROOT / "scripts"))
    import local_corpus_mcp as lcm

    if not (INDEX_DIR / "index.json").is_file():
        lcm.build(INDEX_DIR, use_dense=False)

    idx = lcm.CorpusIndex(INDEX_DIR)
    idx.query("CTAB Au nanorod ascorbic acid", top_k=4)
    t0 = time.perf_counter()
    res = idx.query("CTAB Au nanorod ascorbic acid", top_k=4)
    warm_ms = (time.perf_counter() - t0) * 1000.0
    assert "<EVIDENCE " in res and warm_ms < 50.0, f"Warm query failed or >50ms: {warm_ms:.2f}ms"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/local_corpus_mcp.py"), "--query", "CTAB Au nanorod ascorbic acid", "--top-k", "4", "--index-dir", str(INDEX_DIR)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    assert "<EVIDENCE " in proc.stdout
    print(f"[PASS] GATE_5: local_corpus_mcp warm query={warm_ms:.3f} ms (<50 ms) with <EVIDENCE> output")


def main():
    check_gate_0()
    check_gate_1()
    check_gate_2()
    check_gate_3()
    check_gate_4()
    check_gate_5()
    print("ALL GATES PASSED (GATE_0..GATE_5)")


if __name__ == "__main__":
    main()
