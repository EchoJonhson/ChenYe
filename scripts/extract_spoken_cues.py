import argparse
from collections import Counter
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "corpus/raw"
HEADER = "CUE_ID\tCATEGORY\tLECTURE_TIMESTAMP\tSLIDE_ANCHOR\tDISTILLED_RULE"
CATEGORIES = {
    "X": "SPOKEN_SCOPE_EXCLUSIONS",
    "E": "SPOKEN_EMPHASIS_DELTAS",
    "Q": "QA_CORRECTION_PAIRS",
}
LECTURES = {
    "12.1": "whisper_revision_12.1_",
    "10.21": "whisper_10.21_",
    "11.17-QC": "whisper_11.17_录音_2026-11-21T06-21-04",
    "11.17-S3": "whisper_11.17_录音_2026-11-21T06-20-37",
}
SLIDES = {
    "Topic 0 Part 1": "AMS5720_Topic_0_Part_1",
    "Failure": "AMSC5720_Topics_0-1_Failure_Mechanical_Properties_of_Metals",
    "Metals Part II": "AMSC5720_Topic_1_Metals_Part_II_Phase_Diagram_Processing",
    "Ceramics Part I": "AMSC5720_Topic_1_Ceramics_Part_I",
    "Ceramics Part II PDF": "AMSC5720_Topic_1_Ceramics_Part_II",
    "Polymers": "AMSC5720_Topic_1_Polymers_and_Composites",
    "Nano Part I": "AMSC5720_Topics_2-3_Nanomaterialm_synthesis_Part_I_1",
    "Semi": "AMSC5720_Topics_2-3_Semiconductors_Photolithography_4D_printing",
    "Topic 4 QC": "AMSC5720_Topics_4_Quality_Control",
    "Announcement": "Annoucement_Presentation_Assessment_and_Final_Exam",
}
HOMOPHONES = {
    "cu-led": "QLED", "esml": "ASML", "brain boundar": "grain boundar",
    "ruffing": "graphite", "meteorologists": "materials scientists", "solaring": "fullerene",
}
NOISE = re.compile("|".join(map(re.escape, HOMOPHONES)), re.IGNORECASE)
REPEAT = re.compile(r"\b(\w+)(?:[, ]+\1){2,}\b", re.IGNORECASE)
SEGMENT = re.compile(r"^\[(\d{2}:\d{2}:\d{2})\]\s*(.+)$", re.MULTILINE)

# Reviewed candidates use an exact timestamp, a local evidence phrase, and a slide or companion anchor.
REVIEWED = """
X|12.1|00:06:43|page number three|Topic 0 Part 1 P3-4|FINAL_EXAM_EXCLUDED: P3-4 are reading only.
X|12.1|00:09:53|check your vocabulary|Topic 0 Part 1 P16-35|VOCAB_ONLY: Know English terms such as covalent and ionization; no direct questions on this background.
E|12.1|00:11:20|thermal expansion|Topic 0 Part 1 P38-40|Explain how E-r shape controls thermal expansion; retain bonding-property relationships.
E|12.1|00:13:14|theoretical density|Topic 0 Part 1 P54-56|Practice APF and theoretical density exercises.
X|12.1|00:14:16|index conversion|Topic 0 Part 1 P66-71|FINAL_EXAM_EXCLUDED: Hexagonal three-to-four-index conversion. Cubic plane construction and equivalent planes remain in scope.
X|12.1|00:14:45|given this whole structure|Topic 0 Part 1 P73-78|STRUCTURE_PROVIDED: Read the structure types; if a question needs one, its structure is given.
X|12.1|00:17:02|not directly test|Failure P2-10|VOCAB_ONLY: Recognize mechanical-property terminology; no direct testing of these background pages.
X|12.1|00:18:35|give you the equation|Failure P20-22|EQUATIONS_PROVIDED_IF_ASKED: Reading only for direct recall; apply supplied equations when asked. Later fatigue and creep concepts remain in scope.
X|12.1|00:19:40|26|Failure P26|FINAL_EXAM_EXCLUDED: P26 is reading only; retain the surrounding fatigue, creep and strengthening concepts.
E|12.1|00:20:11|mechanism of strengthening|Failure P29-30 (revision refers to P29-33)|Understand strengthening mechanisms and their effects.
X|12.1|00:22:31|Page 9, not required|Metals Part II P9|FINAL_EXAM_EXCLUDED: Gibbs phase rule.
X|12.1|00:23:28|non-ferrous|Metals Part II P13-17|FINAL_EXAM_EXCLUDED: Nonferrous alloys. Recognize ferrous carbon-content classification and stainless steels.
E|12.1|00:21:46|lever rule|Metals Part II P2-8|Know phase, tie line, lever rule, microstructure development, and invariant reaction concepts.
E|12.1|00:23:01|three different scenarios|Metals Part II P10-12|Understand the Fe-C diagram and cooling-path products from austenite.
E|12.1|00:23:57|forging, rolling|Metals Part II P18-22|Explain basic metal-forming and casting methods with simple schemes as requested.
X|12.1|00:27:48|abrasive ceramics|Ceramics Part I P12-13|FINAL_EXAM_EXCLUDED: Abrasive ceramics are informational; know basic hydraulic and nonhydraulic cement types.
X|12.1|00:28:18|video link|Ceramics Part I P13; Polymers P31-36|FINAL_EXAM_EXCLUDED: Linked video details are never tested; use slide concepts.
E|12.1|00:28:49|biomedical applications|Ceramics Part I P14; Ceramics Part II PDF P1-5|Know properties required for ceramic biomedical use and typical types; study carbon materials and nanocarbons.
X|12.1|00:29:49|unit cell|Ceramics Part II PDF P6-7 (slides 20-21)|STRUCTURE_PROVIDED: Clay unit cell if needed. FINAL_EXAM_EXCLUDED: Clay-product fabrication; recognize clay as commonly aluminosilicate and easy to form.
X|12.1|00:31:31|don't have to draw|Polymers P7|RECOGNITION_ONLY: Know representative polymer names and general structures; no memorized drawing requirement for the final.
E|12.1|00:32:30|study this example|Polymers P8-12|Prioritize the worked Mn/Mw example and distinguish number from weight fractions.
X|12.1|00:32:59|crystallinity|Polymers P18-21|FINAL_EXAM_EXCLUDED: Polymer crystallinity.
X|12.1|00:34:06|23 and 24|Polymers P23-24|FINAL_EXAM_EXCLUDED: P23-24; retain a rough understanding of polymer fracture and deformation.
E|12.1|00:35:09|very important|Polymers P31-36|Prioritize polymer fabrication and processing.
E|12.1|00:36:07|matrix and dispersed phase|Polymers P39-41|Identify matrix and dispersed phase and the geometry of reinforcement.
X|12.1|00:39:47|page 12|Nano Part I P12-14|FINAL_EXAM_EXCLUDED: P12 facet-control example and the stabilizer examples. Charge versus steric stabilization concepts on P13 are important.
E|12.1|00:39:14|formation of nanoparticles|Nano Part I P4-11|Understand SPR and nanoparticle formation; figure reproduction is not required.
X|12.1|00:40:44|micro emulsion|Nano revision continuation P19-25; Semi P10|DEFINITION_ONLY: Microemulsion and sol-gel; skip process details.
X|12.1|00:41:14|Glancing PVD|Semi P10|FINAL_EXAM_EXCLUDED: Glancing-angle PVD. Know basic PVD and CVD; VLS remains in scope.
E|12.1|00:43:06|positive and negative|Semi P7-9|Explain photolithography sequence and resist polarity; understand wavelength versus resolution without memorizing the resolution equation.
X|12.1|00:44:06|not required|Semi P11-12|FINAL_EXAM_EXCLUDED: Nanostructured coating example. Retain the basic 4D printing concept.
E|12.1|00:45:09|draw a star|Topic 4 QC P2-4|Prioritize starred concepts on P2-4, including variation, sampling and control-chart purpose.
E|12.1|00:45:40|case study|Topic 4 QC P5-8|Salt-moisture SQC is essential: R first, investigate and address special causes, recompute limits, then assess Xbar and both charts.
X|12.1|00:46:09|other control tools|Topic 4 QC P9-10|FINAL_EXAM_EXCLUDED: Other QC tools and seven-tool chart identification quiz; retain for coursework and general mastery.
X|12.1|00:46:39|hypothesis testing|Topic 4 QC P11-12|FINAL_EXAM_EXCLUDED: Distributions and hypothesis testing; retain for coursework and general mastery.
E|10.21|00:01:04|biocompatible|Ceramics Part I P14|Biocompatibility comes first for ceramic biomedical uses; identify relevant properties for the application.
E|10.21|00:09:25|conductivity|Ceramics Part II PDF P1-4 (slides 15-18)|Compare diamond, graphite and carbon fibers using bonding, mechanical properties and directional transport.
E|10.21|00:32:17|Personally, I think 99%|Ceramics Part II PDF P5 (slide 19)|Commercial graphene warning: cost, stability and quality limit translation; 99% was the lecturer's personal estimate, not measured prevalence.
E|10.21|00:45:35|water molecules are gradually leaving|Ceramics Part II PDF P7 (slide 21)|Clay shrinks as water leaves during drying; drying and subsequent firing can change final dimensions. Coursework context.
E|10.21|00:46:05|not so uniform|Ceramics Part II PDF P7 (slide 21)|Allow for clay-product shrinkage; nonuniform shrinkage can distort complex shapes. Coursework context.
E|10.21|00:47:08|move on to polymers|Polymers P2-7|Lecture transitioned from ceramics to polymer backbone chemistry, polymerization and representative repeat units.
Q|10.21|01:20:30|actual average value|Polymers P9-12|Q: Use the bin midpoint for Mi? Correction: This exercise gives the actual within-bin mean; use it for Mn and Mw.
E|11.17-S3|00:22:48|battery safety|Guest S3 battery recording + legacy companion|Pilot manufacturing bridges laboratory coin-cell work and roll-to-roll scale-up. For safety, the separator isolates electrons while allowing lithium ions through.
E|11.17-QC|00:19:44|rational group|Topic 4 QC P3-5|Define rational subgroups by sample count and time interval; distinguish common from special causes.
Q|11.17-QC|00:31:15|delete everything|Topic 4 QC P6-8|Q: Delete any point beyond its limit? Correction: Investigate and address a verified special cause before excluding a baseline observation; recompute limits and check R before Xbar.
Q|11.17-QC|00:32:44|didn't actually delete|Topic 4 QC P8|Q: Must every remediation delete a point? Correction: Stabilize ambient humidity and evaluate new R and Xbar charts; remediation alone does not require deletion.
Q|11.17-QC|01:06:03|one correct answer|Announcement P2|Q: More than one correct MCQ option? Correction: Each MCQ has a single correct answer.
Q|12.1|00:01:03|LSK L22|Announcement P2|Q: Which room is the final in? Correction: Use LSK_LT2 from the official announcement.
"""


def clean(text):
    return REPEAT.sub(r"\1", NOISE.sub(lambda m: HOMOPHONES[m[0].lower()], text))


def generate(whisper_dir):
    paths = sorted(p for p in whisper_dir.glob("*.md") if not p.name.endswith(".part.md"))
    transcripts = {p.stem: dict(SEGMENT.findall(p.read_text(encoding="utf-8-sig"))) for p in paths}
    if not transcripts or not all(transcripts.values()):
        raise ValueError("Expected timestamped Whisper transcripts")
    legacy = {p.name: p.read_text(encoding="utf-8-sig") for p in sorted((RAW / "recordings").glob("*.md"))}
    slides = {p.stem: p.read_text(encoding="utf-8-sig") for p in sorted((RAW / "slides_en").glob("*.md"))}
    if not any("pilot line" in content.lower() and "roll to roll" in content.lower().replace("-", " ") for name, content in legacy.items() if "11.17_S3" in name):
        raise ValueError("S3 scale-up companion evidence missing")
    if "LSK_LT2" not in slides[SLIDES["Announcement"]]:
        raise ValueError("Official exam venue evidence missing")
    counts = Counter()
    for segments in [*transcripts.values(), *(dict(enumerate(t.splitlines())) for t in legacy.values())]:
        for raw in segments.values():
            counts["noise"] += len(NOISE.findall(raw)) + len(REPEAT.findall(raw))
    rows = [HEADER]
    for number, entry in enumerate(REVIEWED.strip().splitlines(), 1):
        category, lecture, timestamp, evidence, anchor, rule = entry.split("|")
        matches = [name for name in transcripts if name.startswith(LECTURES[lecture])]
        if len(matches) != 1 or evidence.casefold() not in clean(transcripts[matches[0]].get(timestamp, "")).casefold():
            raise ValueError(f"Missing spoken evidence: {lecture} {timestamp} {evidence}")
        for label, stem in SLIDES.items():
            for pages in re.findall(re.escape(label) + r" P(\d+)(?:-(\d+))?", anchor):
                available = set(re.findall(r"(?m)^## Page (\d+)\b", slides[stem]))
                if any(str(p) not in available for p in range(int(pages[0]), int(pages[1] or pages[0]) + 1)):
                    raise ValueError(f"Missing slide anchor: {anchor}")
        rows.append("\t".join((f"CUE_{number:02d}", CATEGORIES[category], f"{matches[0]} [{timestamp}]", anchor, rule)))
    output = "\n".join(rows) + "\n"
    if NOISE.search(output) or any(len(row.split("\t")) != 5 for row in rows):
        raise ValueError("Invalid cue output")
    print(f"WHISPER_FILES: {len(paths)} LEGACY_FILES: {len(legacy)} SLIDE_FILES: {len(slides)} ASR_NOISE_MATCHES: {counts['noise']}")
    return output, len(rows) - 1


def main():
    parser = argparse.ArgumentParser(description="Extract and validate reviewed AMSC5720 spoken cues.")
    parser.add_argument("--whisper-dir", type=Path, default=RAW / "recordings_whisper")
    parser.add_argument("--out", type=Path, default=ROOT / "skills/chenye-amsc5720-prof/references/spoken_cues.tsv")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    output, count = generate(args.whisper_dir)
    if args.verify_only:
        if args.out.read_text(encoding="utf-8") != output:
            raise SystemExit("FAIL: spoken_cues.tsv differs from reviewed extraction")
    else:
        args.out.write_text(output, encoding="utf-8")
    print(f"{'VERIFIED' if args.verify_only else 'WROTE'} CUES: {count}")


if __name__ == "__main__":
    main()
