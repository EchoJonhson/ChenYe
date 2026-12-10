#!/usr/bin/env python3
"""
Local GPU/Apple-Silicon Whisper Transcription Script for AMSC5720 Recordings
=============================================================================
Transcribes lecture audio/video (Recording/* and EN/Course revision_1 Dec.mp4)
via ffmpeg -> numpy float32 -> faster-whisper with an AMSC5720 domain prompt.
"""

import argparse
import glob
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np


def _bootstrap_runtime(hf_home: str | None) -> None:
    if hf_home and not os.environ.get("HF_HOME"):
        os.environ["HF_HOME"] = hf_home
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    if os.name == "nt":
        for p in sys.path:
            for d in glob.glob(os.path.join(p, "nvidia", "*", "bin")):
                if os.path.isdir(d):
                    os.add_dll_directory(d)
                    os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


AMSC5720_DOMAIN_PROMPT = (
    "CUHK AMSC5720 Advanced Materials Synthesis lecture by Prof. Ye Chen. "
    "Key terms: Callister, interatomic bonding, electronegativity, FCC, HCP, BCC, "
    "Atomic Packing Factor (APF), Miller indices, crystallographic planes, vacancy, "
    "Frenkel defect, Schottky defect, nonstoichiometric FeO, edge and screw dislocation, "
    "Burgers vector, slip system, Griffith crack tip stress concentration, ductile vs brittle fracture, "
    "fatigue S-N curve, creep, Hall-Petch grain boundary strengthening, solid solution, strain hardening, "
    "precipitation hardening, binary eutectic phase diagram, tie line, lever rule, Fe-C austenite, "
    "pearlite, cementite, BCT martensite, tempered martensite, glass annealing, tempering, glass-ceramics, "
    "hydroplasticity, slip casting, vitrification, addition and condensation polymerization, Mn, Mw, "
    "thermoplastics, thermosets, UHMWPE, thermoplastic elastomer, fiber-reinforced composites, "
    "nanoplasmonics, SPR, Turkevich sodium citrate, Brust two-phase, HAuCl4, NaBH4, CTAB micelle bilayer, "
    "Au nanorods, charge and steric stabilization, TOPO, quantum dots, hot injection, CdSe, hydrothermal TiO2, "
    "Fermi energy, n-type donor, p-type acceptor, photolithography, Rayleigh equation, DUV 193 nm, EUV 13.5 nm, "
    "positive and negative photoresist, glancing-angle PVD, VLS CVD, 4D printing, 2D TMD Li intercalation, "
    "2H and 1T' phase engineering, electrochromic WO3, thermochromic VO2, Shewhart control chart, "
    "common cause vs special cause variation, R chart, X-bar chart, Pareto chart, Poisson distribution."
)

EXT_PRIORITY = {".mp3": 0, ".flac": 1, ".m4a": 2, ".mp4": 3, ".wav": 4}


def _decode_audio_ffmpeg(media_path: Path, sample_rate: int = 16000) -> np.ndarray:
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(media_path),
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "f32le",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def _collect_media(audio_dir: Path, extra_media: list[Path]) -> list[Path]:
    raw_files = [
        p for p in audio_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in EXT_PRIORITY and p.stat().st_size >= 1024
    ]
    for p in extra_media:
        if p.is_file() and p.stat().st_size >= 1024:
            raw_files.append(p)

    by_key: dict[tuple[str, str], Path] = {}
    for p in sorted(raw_files, key=lambda x: (EXT_PRIORITY.get(x.suffix.lower(), 99), str(x))):
        key = (p.parent.name, p.stem)
        if key not in by_key:
            by_key[key] = p

    def sort_key(p: Path):
        tag = p.parent.name
        is_priority = 0 if ("10.21" in tag or "revision" in p.stem.lower()) else 1
        return (is_priority, tag, p.name)

    return sorted(by_key.values(), key=sort_key)


def main():
    parser = argparse.ArgumentParser(description="Transcribe AMSC5720 lecture audio/video with Materials Science hints.")
    parser.add_argument("--audio-dir", type=Path, required=True, help="Path to AMSC5720 Recording/ directory")
    parser.add_argument("--extra-media", type=Path, nargs="*", default=[], help="Extra audio/video files")
    parser.add_argument("--out-dir", type=Path, default=Path("corpus/raw/recordings_whisper"), help="Output Markdown directory")
    parser.add_argument("--model", type=str, default="large-v3", help="faster-whisper model name")
    parser.add_argument("--device", type=str, default="auto", help="cuda, cpu, or auto")
    parser.add_argument("--batch-size", type=int, default=8, help="Batched inference batch size on CUDA")
    parser.add_argument("--hf-home", type=str, default=r"E:\.cache_amsc5720_gpu\hf", help="HF cache dir")
    parser.add_argument("--overwrite", action="store_true", help="Re-transcribe even if output .md exists")
    args = parser.parse_args()

    _bootstrap_runtime(args.hf_home if Path(args.hf_home).parent.exists() else None)

    try:
        from faster_whisper import WhisperModel
        try:
            from faster_whisper import BatchedInferencePipeline
        except ImportError:
            BatchedInferencePipeline = None
    except ImportError as exc:
        raise SystemExit("Please install faster-whisper first: pip install faster-whisper") from exc

    args.out_dir.mkdir(parents=True, exist_ok=True)
    device = args.device
    if device == "auto":
        try:
            import ctranslate2
            device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
        except Exception:
            device = "cpu"
    compute_type = "float16" if device == "cuda" else "int8"

    print(f"[INIT] Loading model={args.model} device={device} compute_type={compute_type}", flush=True)
    try:
        model = WhisperModel(args.model, device=device, compute_type=compute_type, local_files_only=True)
    except Exception:
        model = WhisperModel(args.model, device=device, compute_type=compute_type)

    batched = BatchedInferencePipeline(model=model) if (BatchedInferencePipeline and device == "cuda" and args.batch_size > 1) else None

    media_files = _collect_media(args.audio_dir, args.extra_media)
    if not media_files:
        print(f"No media files >=1KB found under {args.audio_dir}")
        return

    print(f"[QUEUE] {len(media_files)} media files queued", flush=True)
    for media in media_files:
        date_tag = "revision_12.1" if "revision" in media.stem.lower() else media.parent.name
        safe_stem = media.stem.replace(" ", "_")
        out_md = args.out_dir / f"whisper_{date_tag}_{safe_stem}.md"
        if out_md.exists() and out_md.stat().st_size > 200 and not args.overwrite:
            print(f"[EXISTS] {out_md.name}, skipping", flush=True)
            continue

        t0 = time.time()
        print(f"[DECODING+TRANSCRIBING] {date_tag}/{media.name} ...", flush=True)
        audio_arr = _decode_audio_ffmpeg(media)
        if batched is not None:
            segments, info = batched.transcribe(
                audio_arr,
                batch_size=args.batch_size,
                initial_prompt=AMSC5720_DOMAIN_PROMPT,
                vad_filter=True,
            )
        else:
            segments, info = model.transcribe(
                audio_arr,
                beam_size=5,
                initial_prompt=AMSC5720_DOMAIN_PROMPT,
                vad_filter=True,
            )

        lines = [
            "---",
            f'source_file: "{date_tag}/{media.name}"',
            f'date_tag: "{date_tag}"',
            'category: "whisper_verbatim_transcript"',
            f'detected_language: "{info.language}"',
            f"duration_sec: {round(info.duration, 1)}",
            "---",
            f"# Verbatim Whisper Transcript ({date_tag}) — {media.stem}",
            "",
        ]
        for seg in segments:
            mm, ss = divmod(int(seg.start), 60)
            hh, mm = divmod(mm, 60)
            txt = seg.text.strip()
            if txt:
                lines.append(f"[{hh:02d}:{mm:02d}:{ss:02d}] {txt}")
        out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[DONE] Saved {out_md.name} ({round(time.time() - t0, 1)}s, lang={info.language}, dur={round(info.duration,1)}s)", flush=True)


if __name__ == "__main__":
    main()
