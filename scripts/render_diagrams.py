#!/usr/bin/env python3
"""
Render Stage 2 diagram-heavy PDF pages from AMSC5720 EN slides & Homeworks
into E:\\.cache_amsc5720_gpu\\rendered_pages at 200 DPI, plus extract
page text & vector drawing hints for multimodal / Codex topology extraction.
"""

import argparse
import json
from pathlib import Path
import pymupdf as fitz  # PyMuPDF

TARGET_PAGES = {
    r"EN\AMS5720_Topic 0_Part 1.pdf": (
        [30, 38, 39, 40] + list(range(49, 72)) + list(range(73, 79))
    ),
    r"EN\AMSC5720_Topics 0-1_Failure, Mechanical Properties of Metals.pdf": (
        list(range(4, 10)) + [18, 21, 22, 24, 25, 28, 29]
    ),
    r"EN\AMSC5720_Topic 1_Metals_Part II Phase Diagram, Processing.pdf": (
        list(range(4, 15)) + [26, 27]
    ),
    r"EN\AMSC5720_Topic 1_Ceramics_Part I.pdf": "ALL",
    r"EN\AMSC5720_Topic 1_Ceramics_Part II.pdf": "ALL",
    r"EN\AMSC5720_Topics 2-3_Nanomaterialm synthesis_Part I (1).pdf": "ALL",
    r"EN\AMSC5720_Topics 2-3_Semiconductors, Photolithography, 4D printing.pdf": "ALL",
    r"EN\AMSC5720_Topics 4 Quality Control.pdf": "ALL",
    r"Homework\AMSC5720_HW_Q1_Q9.pdf": list(range(1, 10)),
    r"Homework\Assignment 2_AMSC5720.pdf": "ALL",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--docs-dir",
        type=Path,
        default=Path(r"F:\AMS_information\AMSC5720_Advanced Materials Synthesis"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(r"E:\.cache_amsc5720_gpu\rendered_pages"),
    )
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    hints = {}
    rendered = 0
    zoom = args.dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    for rel_path, spec in TARGET_PAGES.items():
        pdf_path = args.docs_dir / rel_path
        if not pdf_path.is_file():
            print(f"[WARN] Missing PDF: {pdf_path}")
            continue
        doc = fitz.open(pdf_path)
        pages = list(range(1, len(doc) + 1)) if spec == "ALL" else [p for p in spec if 1 <= p <= len(doc)]
        slug = pdf_path.stem.replace(" ", "_").replace(",", "").replace("(", "").replace(")", "")
        for pno in pages:
            page = doc[pno - 1]
            out_png = args.out_dir / f"{slug}_p{pno:02d}.png"
            if not out_png.exists():
                pix = page.get_pixmap(matrix=mat, alpha=False)
                pix.save(str(out_png))
            rendered += 1
            drawings = page.get_drawings()
            images = page.get_images()
            hints[f"{rel_path}#p{pno}"] = {
                "png": str(out_png),
                "page_size_pt": [round(page.rect.width, 1), round(page.rect.height, 1)],
                "drawing_count": len(drawings),
                "embedded_image_count": len(images),
                "text": page.get_text("text").strip(),
            }
        print(f"[OK] {rel_path}: {len(pages)} pages (total pdf pages={len(doc)})")

    hints_path = args.out_dir / "page_text_hints.json"
    hints_path.write_text(json.dumps(hints, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Rendered {rendered} pages; saved hints to {hints_path}")


if __name__ == "__main__":
    main()
