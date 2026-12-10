#!/usr/bin/env python3
"""
Install compiled AMSC5720 v2.1-gpu AI-IR skills and relative atom banks
into Antigravity (~/.gemini/config), Codex/Cross-Agent (~/.agents),
and Claude Code (~/.claude) local skill directories.
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAMES = ("chenye-perspective", "chenye-amsc5720-prof", "amsc5720-solvers")


def install_to_root(target_root: Path) -> None:
    skills_dst = target_root / "skills"
    atoms_dst = target_root / "corpus" / "atoms"
    skills_dst.mkdir(parents=True, exist_ok=True)
    atoms_dst.mkdir(parents=True, exist_ok=True)

    for name in SKILL_NAMES:
        src = ROOT / "skills" / name
        dst = skills_dst / name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        print(f"[INSTALLED SKILL] {dst}")

    for tsv in sorted((ROOT / "corpus" / "atoms").glob("*.tsv")):
        shutil.copy2(tsv, atoms_dst / tsv.name)
        print(f"[INSTALLED ATOMS] {atoms_dst / tsv.name}")

    # Verify ../../corpus/atoms/*.tsv resolves from installed skill directory
    for name in SKILL_NAMES:
        for req in ("amsc5720_knowledge_atoms.tsv", "amsc5720_visual_topologies.tsv"):
            resolved = (skills_dst / name / ".." / ".." / "corpus" / "atoms" / req).resolve()
            assert resolved.is_file(), f"Broken relative atom path: {resolved}"


def main():
    home = Path.home()
    roots = [
        home / ".gemini" / "config",
        home / ".agents",
        home / ".claude",
    ]
    for r in roots:
        if r.exists():
            install_to_root(r)
        else:
            print(f"[SKIP] {r} does not exist")


if __name__ == "__main__":
    main()
