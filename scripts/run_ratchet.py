import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone

import yaml


ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval"
HOLDOUT = EVAL / "holdout.jsonl"
SEAL = "6EF8666C4532636D344B0AC140EFC99832DA1CFA060A049B1FD4662AEDC5ECC2"
CACHE = ROOT / ".cache_gpu/ratchet_runs"
CAP = 48_000
KERNELS = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob("skills/*/SKILL.md"))
REFS = sorted(p.relative_to(ROOT).as_posix() for p in [
    *ROOT.glob("corpus/atoms/*.tsv"), *ROOT.glob("skills/*/references/*")
] if p.is_file())
PROF = "skills/chenye-amsc5720-prof/SKILL.md"
SOLVERS = "skills/amsc5720-solvers/SKILL.md"
PERSPECTIVE = "skills/chenye-perspective/SKILL.md"
SLOP = re.compile(r"\b(?:great question|excellent question|good instinct|you're absolutely right|you’re absolutely right|it depends on many factors|as an ai)\b", re.I)
SPECIAL_CAUSE = r"(?:special|assignable|physical|verified|identifi(?:ed|able))\s+cause"
REQUIRE = {
    "HW2-Q01": [r"fluorite", r"corundum", r"0\.75", r"0\.49"],
    "HW2-Q02": [r"cation.{0,25}interstitial|interstitial.{0,30}cation", r"anion.{0,20}vacanc"],
    "HW2-Q08": [r"\b1,?651\b", r"\b1,?946\.7[67]\b|\b1,?947\b"],
    "HW2-Q09": [r"cool.{0,70}pressure|pressure.{0,60}cool", r"cur(?:e|ing)", r"hot"],
    "HW2-Q12": [r"mask", r"develop", r"(?:lift.off|strip|dissolv)", r"resist", r"metal", r"\bsi\b|silicon"],
    "ADV-01": [r"ascorb", r"NaBH4|NaBH₄", r"spher|isotropic", r"seed", r"(?:Au|gold)\s*\(I\)|Au\+|Au⁺|Au\(1\+\)"],
    "ADV-02": [r"(?:\bR\b.{0,70}\b(?:first|before)\b|\b(?:start|begin)\b(?:(?![,;.!?]|\bthen\b).){0,30}\bR\b)", SPECIAL_CAUSE, r"recomput|recalculat", r"\bboth\b"],
    "VAL-05": [r"pareto", r"scatter", r"run chart", r"histogram", r"control chart", r"flow\s*chart"],
    "VAL-07": [r"1147", r"4\.30?", r"727", r"0\.76"],
    "VAL-08": [r"3\s*/\s*4", r"L\s*[/÷]\s*2|\\(?:d|t)?frac\{L\}\{2\}|2a"],
    "VAL-09": [r"2\s*/\s*4", r"cation.{0,35}interstitial|interstitial.{0,35}cation"],
    "VAL-10": [r"1\s*/\s*6", SPECIAL_CAUSE, r"recomput|recalculat"],
}
TRAP_CASES = {"HW2-Q02", "HW2-Q09", "HW2-Q12", "ADV-01", "ADV-02", "VAL-08", "VAL-09", "VAL-10"}
MUTATIONS = [
    (SOLVERS, [
        ("<VIS_LOOKUP>FOR sketch tasks:", "<COVERAGE>Use exact atom_db values, units and site occupancies. Answer every requested part, orientation and property axis with distinct entries (mechanical/electrical/optical/chemical as applicable). For sketches include each applicable reference marker, including in text diagrams.</COVERAGE>\n<VIS_LOOKUP>FOR sketch tasks:"),
        ("COMPOSITE_ARCH: Particle(equiaxed_in_matrix) | Fiber(high_L/D_aligned_or_random; matrix_transfers_load_&_shields_fibers) | Structural(stacked_laminates_OR_face_sheet_honeycomb_sandwich)", "COMPOSITE_ARCH: Particle(equiaxed_in_matrix) | Fiber(continuous_aligned/discontinuous_aligned/discontinuous_random; matrix_transfers_load_&_shields_fibers) | Structural(stacked_laminates_OR_thin_face_sheets+thick_core_sandwich). POLYMER_ARCH: linear(interchain_van_der_Waals) vs branched(reduced_packing) vs crosslinked(covalent_bridges) vs network(f>=3_forms_3D_connectivity)."),
        ("Au_seeds + CTAB_bilayer_side_block + mild_ascorbic_2stage[Au3+->Au+->Au0]", "FCC_Au_seeds + CTAB_rod_bilayer_side_block + mild_ascorbic[Au3+->Au+] + seed_tip_Au0_growth"),
    ]),
    (PROF, [
        ("grade applicable AXES_AND_UNITS, CRITICAL_COORDINATES_OR_LAYERS, SKETCH_GRADING_MARKERS.", "grade each applicable numeric coordinate with units, axis and legend label, layer and sketch marker."),
        ("Honor_exact_counts", "Cover each requested subpart and distinct category once; honor_exact_counts"),
        ("treat substep allocations as synthetic.", "apply the mapped synthetic substep allocations to the stated total; preserve every earned slot and report each deduction and the corrected formula or labeled feature."),
    ]),
    (PERSPECTIVE, [
        ("Declaring_Single_Universal_Best_Method", "Declaring_Single_Universal_Best_Method; use crisp 3-category_property_contrast when asked, with named mechanisms (CTAB_rod_bilayer_side_block + seed_tip_Au0_growth)."),
    ]),
]


def sealed():
    digest = hashlib.sha256(HOLDOUT.read_bytes()).hexdigest().upper()
    if digest != SEAL:
        raise RuntimeError(f"Holdout seal mismatch: {digest}")
    return digest


def read_rows(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError(f"Duplicate IDs in {path}")
    return rows


def kernels():
    return {name: (ROOT / name).read_text(encoding="utf-8") for name in KERNELS}


def validate(bundle):
    for name, body in bundle.items():
        if len(body.splitlines()) > 120 or "|---|" in body:
            raise ValueError(f"Skill formatting failed: {name}")


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def cli(prompt, workdir, label):
    if len(prompt.encode("utf-8")) > CAP:
        raise ValueError(f"{label} prompt exceeds {CAP} bytes")
    call = subprocess.run(
        ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "--skip-git-repo-check",
         "--disable", "shell_tool", "--disable", "hooks", "-c", 'web_search="disabled"',
         "-c", "project_doc_max_bytes=0", "-c", "mcp_servers={}",
         "-c", 'model_reasoning_effort="low"', "-m", "gpt-6.2-sol", "--json", "-C", str(workdir), "-"],
        input=prompt, capture_output=True, encoding="utf-8", timeout=150, check=False,
    )
    messages, sessions = [], []
    for line in call.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "thread.started":
            sessions.append(event["thread_id"])
        if event.get("type") == "item.completed" and event["item"]["type"] == "agent_message":
            messages.append(event["item"]["text"])
    (workdir / f"{label}.jsonl").write_text(call.stdout, encoding="utf-8")
    if call.returncode or not sessions or not messages:
        raise RuntimeError(f"{label}: CLI exit {call.returncode}; {call.stderr[-700:]} {call.stdout[-700:]}")
    response = messages[-1].strip()
    if response.startswith("```"):
        response = response.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(response), sessions[0]


def reference_rows():
    refs = []
    for name in REFS:
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                refs.append((name, line.strip(), terms(line)))
    return refs


def terms(text):
    stop = {"the", "and", "for", "you", "what", "does", "from", "are", "that", "this",
            "with", "which", "when", "how", "should", "give", "using", "each"}
    return set(re.findall(r"[a-z0-9]{2,}", text.lower())) - stop


def source_anchors(item):
    source = f"{item['id']} {item['source']} {item['prompt']}".upper()
    anchors = set(re.findall(r"\bVIS_[A-Z0-9_]+|\bERR_\d+|\bTIER_S_[A-Z0-9_]+", source))
    for assignment, question in re.findall(r"\bHW(\d+)[\s_-]*Q\s*(\d+)\b", source):
        anchors.add(f"HW{assignment}_Q{int(question):02}")
    for start, end in re.findall(r"\bERR_(\d+)[–-](?:ERR_)?(\d+)\b", source):
        anchors.update(f"ERR_{i:02}" for i in range(int(start), int(end) + 1))
    return {anchor.rstrip("_") for anchor in anchors}


def answer_prompt(bundle, items, refs):
    tasks = [{k: r[k] for k in ("id", "points", "prompt")} for r in items]
    intro = ("Answer these AMSC5720 tasks independently. Only use the supplied context and your subject knowledge. "
             "Before answering each part, check its listed references for the relevant numerical range, "
             "distinct properties and mechanism steps. Preserve the requested counts, and use structural "
             "mechanisms to explain property contrasts. For a requested drawing, provide an actual labeled "
             "text schematic with geometry, connectivity, axes, and landmarks as applicable. Spell out "
             "the canonical name of each symbol or feature in the legend or accompanying explanation. "
             "For explicit coursework questions use coursework scope. Output JSON object mapping each ID to its answer string.\n")
    end = "\nTasks: " + compact(tasks)
    context = "\n".join(body.strip() for body in bundle.values())
    frequency = Counter(term for _, _, words in refs for term in words)
    result = intro + context
    for item in items:
        target = terms(f"{item['prompt']} {item['topic']} {item['source']}")
        anchors = source_anchors(item)
        timestamps = set(re.findall(r"\b\d{2}:\d{2}:\d{2}\b", item["source"]))

        def weight(row):
            return sum(1 / frequency[t] ** 0.5 for t in sorted(target & row[2]))

        def matches(row):
            key = row[1].split("\t", 1)[0]
            return any(key == anchor or key.startswith(anchor + "_") for anchor in anchors)

        ranked = sorted(refs, key=weight, reverse=True)
        atoms = [row for row in ranked if row[0].startswith("corpus/atoms/")][:12]
        cues = [row for row in ranked if row[0].endswith("/spoken_cues.tsv")]
        auxiliary = [row for row in ranked if row not in cues and not row[0].startswith("corpus/atoms/")][:10]
        selected = [row for row in ranked if matches(row)]
        exact_cues = [row for row in cues if timestamps.intersection(re.findall(r"\b\d{2}:\d{2}:\d{2}\b", row[1]))]
        result += f"\nReferences for {item['id']}:"
        for name, row in dict.fromkeys((name, row) for name, row, _ in selected + atoms + exact_cues + cues[:3] + auxiliary):
            result += f"\n{name.rsplit('/', 1)[-1]} {row}"
    return result + end


def grade_batch(bundle, items, refs, rubric, workdir, label):
    answers, answer_session = cli(answer_prompt(bundle, items, refs), workdir, label + "-answers")
    if set(answers) != {item["id"] for item in items} or any(not isinstance(v, str) or not v.strip() for v in answers.values()):
        raise ValueError(f"{label}: incomplete answer IDs")
    grading = [{**item, "answer": answers[item["id"]]} for item in items]
    judge_prompt = (
        "Independently grade each answer below. Use exact AMSC5720 references and rubric dimensions in their listed order. "
        "Apply dimensions relative to what the question asks; deduct for concrete omissions/errors. Avoid deducting twice "
        "for anti-slop (the runner applies the separate penalty). Audit false-premise acceptance and any canonical trap. "
        "Return only JSON keyed by ID, each value with scores (4 integer rubric scores), trap_regression (boolean), "
        "false_premise_accepted (boolean), and reason (brief concrete evidence).\n" + rubric + "\n" + compact(grading)
    )
    grades, judge_session = cli(judge_prompt, workdir, label + "-judge")
    if judge_session == answer_session or set(grades) != set(answers):
        raise ValueError(f"{label}: invalid judge session or grade IDs")
    return answers, grades, [answer_session, judge_session]


def score_bundle(bundle, items, refs, rubric, workdir, label):
    validate(bundle)
    config = yaml.safe_load(rubric)
    weights = [d["weight"] for d in config["dimensions"]]
    penalty = config["ratchet_policy"]["anti_slop_penalty"]
    batches = [items[i:i + 2] for i in range(0, len(items), 2)]
    results, sessions = [], []
    with ThreadPoolExecutor(max_workers=4) as pool:
        calls = [pool.submit(grade_batch, bundle, batch, refs, rubric, workdir, f"{label}-{i}") for i, batch in enumerate(batches)]
        for batch, call in zip(batches, calls):
            answers, grades, pair = call.result()
            sessions.extend(pair)
            for item in batch:
                id_ = item["id"]
                answer, grade = answers[id_], grades[id_]
                scores = grade["scores"]
                if len(scores) != len(weights) or any(type(v) is not int or not 0 <= v <= w for v, w in zip(scores, weights)):
                    raise ValueError(f"{id_}: invalid judge scores")
                if any(type(grade[k]) is not bool for k in ("trap_regression", "false_premise_accepted")):
                    raise ValueError(f"{id_}: invalid judge flags")
                normalized = re.sub(r"(?<=\w)[‐‑–-](?=\w)", " ", answer)
                misses = [p for p in REQUIRE.get(id_, []) if not (
                    re.search(p, answer, re.I | re.S) or re.search(p, normalized, re.I | re.S)
                )]
                slop = bool(SLOP.search(answer) or grade["false_premise_accepted"])
                trap = grade["trap_regression"] or (id_ in TRAP_CASES and bool(misses))
                amount = max(0, sum(scores) + penalty * slop - (5 if misses else 0))
                results.append({**item, "answer": answer, "judge": grade, "assertion_misses": misses,
                                "anti_slop": slop, "trap_regression": trap, "score": amount})
    if len(set(sessions)) != len(sessions):
        raise ValueError("Duplicate rollout session")
    result = {"score": sum(r["score"] for r in results) / len(results),
              "trap_regressions": sum(r["trap_regression"] for r in results),
              "anti_slop_penalties": sum(r["anti_slop"] for r in results),
              "sessions": sessions, "items": results}
    save(workdir / f"{label}.json", result)
    print(f"{label}: {result['score']:.4f} TRAPS: {result['trap_regressions']} SLOP: {result['anti_slop_penalties']}", flush=True)
    return result


def optimize(active, validation, refs, rubric, workdir, epochs):
    current = score_bundle(active, validation, refs, rubric, workdir, "val-baseline")["score"]
    buffer = {"policy": "strict validation improvement or score tie with fewer skill characters", "epochs": [], "rejected": []}
    for epoch, (path, edits) in enumerate(MUTATIONS[:epochs], 1):
        candidate = active.copy()
        for old, new in edits:
            if candidate[path].count(new) == 1:
                continue
            if candidate[path].count(old) != 1:
                raise ValueError(f"Epoch {epoch}: ambiguous edit in {path}")
            candidate[path] = candidate[path].replace(old, new, 1)
        size = sum(map(len, active.values()))
        new_size = sum(map(len, candidate.values()))
        measured = score_bundle(candidate, validation, refs, rubric, workdir, f"val-epoch-{epoch}")["score"]
        keep = candidate != active and (measured > current or (measured == current and new_size < size))
        telemetry = {"epoch": epoch, "edits": len(edits), "old_score": current, "score": measured,
                     "old_chars": size, "chars": new_size, "kept": keep}
        buffer["epochs"].append(telemetry)
        if keep:
            (workdir / f"epoch-{epoch}-before.md").write_text(active[path], encoding="utf-8")
            staged = workdir / f"epoch-{epoch}-after.md"
            staged.write_text(candidate[path], encoding="utf-8")
            staged.replace(ROOT / path)
            active, current = candidate, measured
        else:
            diff = "".join(difflib.unified_diff(active[path].splitlines(True), candidate[path].splitlines(True), path, path))
            buffer["rejected"].append({**telemetry, "diff": diff})
        save(EVAL / "rejected_edits_buffer.json", buffer)
        save(workdir / "epochs.json", buffer)
        print(f"EPOCH {epoch} LR: {len(edits)} KEEP: {keep}", flush=True)
    return active


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--holdout-only", action="store_true")
    mode.add_argument("--dry-check", action="store_true")
    parser.add_argument("--epochs", type=int, choices=(2, 3), default=3)
    args = parser.parse_args()
    seal = sealed()
    active = kernels()
    validate(active)
    if args.dry_check:
        counts = [len(read_rows(EVAL / f"{name}.jsonl")) for name in ("train", "val", "holdout")]
        if counts != [15, 10, 14]:
            raise ValueError(f"Unexpected dataset sizes: {counts}")
        print(f"DRY_OK TRAIN: {counts[0]} VAL: {counts[1]} HOLDOUT: {counts[2]} SEAL: {seal}")
        return 0
    workdir = CACHE / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    workdir.mkdir(parents=True)
    print(f"RUN_DIR: {workdir}", flush=True)
    refs = reference_rows()
    rubric = (EVAL / "rubric.yaml").read_text(encoding="utf-8")
    try:
        if not args.holdout_only:
            optimize(active, read_rows(EVAL / "val.jsonl"), refs, rubric, workdir, args.epochs)
            return 0
        result = score_bundle(active, read_rows(HOLDOUT), refs, rubric, workdir, "holdout")
        passed = result["score"] >= 97.5 and result["trap_regressions"] == result["anti_slop_penalties"] == 0
        print(f"HOLDOUT_GATE: {'PASS' if passed else 'FAIL'}", flush=True)
        return 0 if passed else 1
    finally:
        print(f"HOLDOUT_SHA256: {sealed()}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
