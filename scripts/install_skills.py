#!/usr/bin/env python3
"""
Install compiled AMSC5720 v2.1-gpu AI-IR skills, atom banks, full raw transcripts/slides,
and local_corpus_mcp retriever into Antigravity (~/.gemini/config), Codex/Cross-Agent (~/.agents),
and Claude Code (~/.claude) local directories, and build the offline BM25 index.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAMES = ("chenye-perspective", "chenye-amsc5720-prof", "amsc5720-solvers")


def _sync_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def install_to_root(target_root: Path, build_index: bool = True) -> None:
    skills_dst = target_root / "skills"
    atoms_dst = target_root / "corpus" / "atoms"
    raw_dst = target_root / "corpus" / "raw"
    scripts_dst = target_root / "scripts"
    skills_dst.mkdir(parents=True, exist_ok=True)
    atoms_dst.mkdir(parents=True, exist_ok=True)
    scripts_dst.mkdir(parents=True, exist_ok=True)

    for name in SKILL_NAMES:
        dst = skills_dst / name
        _sync_tree(ROOT / "skills" / name, dst)
        print(f"[INSTALLED SKILL] {dst}")

    for tsv in sorted((ROOT / "corpus" / "atoms").glob("*.tsv")):
        shutil.copy2(tsv, atoms_dst / tsv.name)
        print(f"[INSTALLED ATOMS] {atoms_dst / tsv.name}")

    # Sync full raw corpus (15 Whisper transcripts, 14 legacy transcripts, 14 EN slides, HW, explain, exam scope)
    if (ROOT / "corpus" / "raw").is_dir():
        _sync_tree(ROOT / "corpus" / "raw", raw_dst)
        print(f"[INSTALLED RAW CORPUS] {raw_dst}")

    # Sync portable local hybrid retriever
    mcp_src = ROOT / "scripts" / "local_corpus_mcp.py"
    if mcp_src.is_file():
        mcp_dst = scripts_dst / "local_corpus_mcp.py"
        shutil.copy2(mcp_src, mcp_dst)
        print(f"[INSTALLED RETRIEVER] {mcp_dst}")
        if build_index:
            subprocess.run([sys.executable, str(mcp_dst), "--build"], check=True)

    # Verify ../../corpus/atoms/*.tsv resolves from installed skill directory
    for name in SKILL_NAMES:
        for req in ("amsc5720_knowledge_atoms.tsv", "amsc5720_visual_topologies.tsv"):
            resolved = (skills_dst / name / ".." / ".." / "corpus" / "atoms" / req).resolve()
            assert resolved.is_file(), f"Broken relative atom path: {resolved}"


def main():
    parser = argparse.ArgumentParser(description="Install ChenYe AMSC5720 skills & corpus on any machine.")
    parser.add_argument("--root", type=Path, action="append", help="Custom target root(s); defaults to ~/.gemini/config, ~/.agents, ~/.claude")
    parser.add_argument("--no-index", action="store_true", help="Skip building the local BM25 index")
    args = parser.parse_args()

    home = Path.home()
    roots = args.root or [
        home / ".gemini" / "config",
        home / ".agents",
        home / ".claude",
    ]
    installed_any = False
    for r in roots:
        if r.exists() or args.root:
            r.mkdir(parents=True, exist_ok=True)
            install_to_root(r, build_index=not args.no_index)
            installed_any = True
        else:
            print(f"[SKIP] {r} does not exist")
    if not installed_any:
        default_root = home / ".agents"
        default_root.mkdir(parents=True, exist_ok=True)
        install_to_root(default_root, build_index=not args.no_index)


if __name__ == "__main__":
    main()
