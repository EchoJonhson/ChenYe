import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from heapq import nlargest
from html import escape
import json
import math
import os
from pathlib import Path
import re
import sys
from time import perf_counter
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(r"E:\.cache_amsc5720_gpu") if Path("E:/").is_dir() else ROOT / ".cache_gpu"
MODEL = "BAAI/bge-m3"
TOKEN = re.compile(r"[a-z0-9α-ω]+(?:[-_][a-z0-9α-ω]+)*'*|[\u3400-\u9fff]+")
PAGE = re.compile(r"^##\s+Page\s+(\d+)\b", re.IGNORECASE)
STAMP = re.compile(r"^\[(\d{2}:\d{2}:\d{2})\]")


def tokens(text):
    for term in TOKEN.findall(unicodedata.normalize("NFKC", text).casefold().replace("’", "'").replace("″", "''").replace("′", "'").replace("−", "-")):
        if "\u3400" <= term[0] <= "\u9fff" and len(term) > 1:
            yield from (term[i:i + 2] for i in range(len(term) - 1))
            continue
        yield term
        parts = re.split("[-_]", term)
        if len(parts) > 1:
            yield from parts


@lru_cache(maxsize=16384)
def grams(term):
    padded = f"^{term}$"
    return tuple(set(padded[i:i + 3] for i in range(len(padded) - 2))) if len(term) >= 4 else ()


def markdown_chunks(path):
    text = path.read_text(encoding="utf-8-sig")
    first_line = 1
    if text.startswith("---\n") and "\n---\n" in text:
        front_matter, text = text.split("\n---\n", 1)
        first_line += front_matter.count("\n") + 2
    locator, lines, size = None, [], 0
    start = 1
    for number, line in enumerate(text.splitlines(), first_line):
        page, stamp = PAGE.match(line), STAMP.match(line)
        if lines and (page or stamp or size + len(line) > 1000):
            yield locator or f"lines {start}–{number - 1}", " ".join(lines)
            lines, size = [], 0
        if page:
            locator = f"Page {page[1]}"
            continue
        if stamp:
            locator = stamp[1]
        if line.strip():
            if not lines:
                start = number
            pieces = re.findall(r"\S.{0,999}(?=\s|$)|\S{1,1000}", line.strip())
            for piece in pieces[:-1]:
                yield locator or f"line {number}", " ".join([*lines, piece])
                lines, size = [], 0
            lines.append(pieces[-1])
            size += len(pieces[-1]) + 1
    if lines:
        yield locator or f"lines {start}–{number}", " ".join(lines)


def corpus_chunks():
    raw = ROOT / "corpus/raw"
    whisper = sorted(p for p in (raw / "recordings_whisper").glob("*.md") if not p.name.endswith(".part.md") and p.stat().st_size)
    recordings = whisper or sorted((raw / "recordings").glob("*.md"))
    for path in [*sorted((raw / "slides_en").glob("*.md")), *recordings, *sorted((raw / "homework_train").glob("*.md"))]:
        source = path.relative_to(ROOT).as_posix()
        for locator, content in markdown_chunks(path):
            yield source, locator, content
    for path in sorted((ROOT / "corpus/atoms").glob("*.tsv")):
        source = path.relative_to(ROOT).as_posix()
        with path.open(encoding="utf-8-sig") as fh:
            header = next(fh).rstrip("\n").split("\t")
            for line in fh:
                if line.strip():
                    fields = line.rstrip("\n").split("\t")
                    locator = fields[1] if header[1] == "SOURCE_SLIDE_PAGE" else fields[0]
                    yield source, locator, " | ".join(fields)


def sparse_index(documents, b):
    counts = [Counter(doc) for doc in documents]
    average = sum(map(len, documents)) / max(len(documents), 1) or 1
    postings = defaultdict(list)
    for i, (doc, terms) in enumerate(zip(documents, counts)):
        norm = 1.2 * (1 - b + b * len(doc) / average)
        for term, tf in terms.items():
            postings[term].append([i, 2.2 * tf / (tf + norm)])
    for hits in postings.values():
        idf = math.log1p((len(documents) - len(hits) + 0.5) / (len(hits) + 0.5))
        for hit in hits:
            hit[1] = round(hit[1] * idf, 6)
    return postings


def dense_model(cache_only):
    os.environ["HF_HOME"] = str(CACHE / "hf")
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "30")
    import torch
    from transformers import AutoModel, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        torch.set_num_threads(min(4, os.cpu_count() or 1))
    options = {"cache_dir": str(CACHE / "hf/hub"), "local_files_only": cache_only}
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **options)
    model = AutoModel.from_pretrained(MODEL, **options).to(device).eval()

    def encode(texts):
        inputs = tokenizer(texts, padding=True, truncation=True, max_length=512, return_tensors="pt").to(device)
        with torch.inference_mode():
            vectors = model(**inputs).last_hidden_state[:, 0].float()
            return torch.nn.functional.normalize(vectors, dim=1).cpu().numpy()

    return encode


def build(directory, use_dense):
    start = perf_counter()
    chunks = list(corpus_chunks())
    if not chunks:
        raise ValueError("No corpus chunks found")
    documents = [list(tokens(chunk[2])) for chunk in chunks]
    lexical = sparse_index(documents, b=0.75)
    subword = sparse_index([[g for term in set(doc) for g in grams(term)] for doc in documents], b=0.75)
    snapshots = CACHE / "hf/hub/models--BAAI--bge-m3/snapshots"
    cached = any(
        (p / "config.json").is_file() and (p / "tokenizer.json").is_file()
        and any((p / name).is_file() for name in ("model.safetensors", "pytorch_model.bin"))
        for p in snapshots.glob("*")
    )
    directory.mkdir(parents=True, exist_ok=True)
    if use_dense or cached:
        import numpy as np

        encode = dense_model(cache_only=not use_dense)
        vectors = np.concatenate([encode([c[2] for c in chunks[i:i + 16]]) for i in range(0, len(chunks), 16)])
        with (directory / "dense.npy.tmp").open("wb") as fh:
            np.save(fh, vectors)
        (directory / "dense.npy.tmp").replace(directory / "dense.npy")
    data = {"chunks": chunks, "lexical": lexical, "subword": subword, "dense": use_dense or cached}
    temporary = directory / "index.json.tmp"
    temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(directory / "index.json")
    print(f"INDEX_CHUNKS: {len(chunks)} DENSE: {data['dense']} BUILD_MS: {(perf_counter() - start) * 1000:.2f}")


class CorpusIndex:
    def __init__(self, directory):
        data = json.loads((directory / "index.json").read_text(encoding="utf-8"))
        self.chunks = data["chunks"]
        self.lexical = data["lexical"]
        self.subword = data["subword"]
        self.vectors = None
        if data["dense"]:
            import numpy as np

            self.vectors = np.load(directory / "dense.npy")
            self.encode = dense_model(cache_only=True)

    def query(self, query, top_k=4):
        if not isinstance(query, str) or not query.strip() or type(top_k) is not int or top_k < 1:
            raise ValueError("query must be nonempty and top_k must be a positive integer")
        terms = set(tokens(query))
        subwords = {g for term in terms for g in grams(term)}
        scores = defaultdict(float)
        for gram in sorted(subwords):
            for chunk, weight in self.subword.get(gram, ()):
                scores[chunk] += 0.4 * weight / len(subwords)
        for term in sorted(terms):
            for chunk, weight in self.lexical.get(term, ()):
                scores[chunk] += weight / len(terms)
        if self.vectors is not None:
            for chunk, weight in enumerate(self.vectors @ self.encode([query])[0]):
                scores[chunk] += 0.55 * float(weight)
        ranked = nlargest(top_k, scores, key=lambda i: (scores[i], -i))
        return "\n".join(self.evidence(i, scores[i]) for i in ranked)

    def evidence(self, i, score):
        source, locator, body = self.chunks[i]
        return (
            f'<EVIDENCE source="{escape(source)}" page_or_timestamp="{escape(locator)}" '
            f'score="{score:.6f}">{escape(body)}</EVIDENCE>'
        )


def serve(index):
    name = "query_amsc5720_corpus"
    tool = {
        "name": name,
        "description": "Retrieve cited AMSC5720 corpus evidence.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "top_k": {"type": "integer", "minimum": 1, "default": 4}},
            "required": ["query"],
        },
    }
    for line in sys.stdin:
        request_id = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
                response = {"error": {"code": -32600, "message": "Invalid request"}}
            elif "id" not in request:
                continue
            else:
                request_id = request["id"]
                method, params = request["method"], request.get("params", {})
                if method == "initialize":
                    version = params.get("protocolVersion")
                    result = {
                        "protocolVersion": version if version in {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"} else "2025-11-25",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "amsc5720-local-corpus", "version": "1.0.0"},
                    }
                elif method == "ping":
                    result = {}
                elif method == "tools/list":
                    result = {"tools": [tool]}
                elif method == "tools/call":
                    if params.get("name") != name:
                        raise ValueError("Unknown tool")
                    args = params.get("arguments", {})
                    evidence = index.query(args.get("query"), args.get("top_k", 4))
                    result = {"content": [{"type": "text", "text": evidence}]}
                else:
                    print(json.dumps({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}}), flush=True)
                    continue
                response = {"result": result}
        except json.JSONDecodeError:
            response = {"error": {"code": -32700, "message": "Parse error"}}
        except (AttributeError, ValueError) as exc:
            response = {"error": {"code": -32602, "message": str(exc)}}
        print(json.dumps({"jsonrpc": "2.0", "id": request_id, **response}), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Build or query the local AMSC5720 corpus index.")
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--build", action="store_true")
    actions.add_argument("--query")
    actions.add_argument("--serve-mcp", action="store_true")
    parser.add_argument("--index-dir", type=Path, default=CACHE / "bge_m3_index")
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--use-dense", action="store_true")
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    if args.build:
        build(args.index_dir, args.use_dense)
        return
    if not (args.index_dir / "index.json").is_file():
        parser.error(f"Missing index at {args.index_dir}; run --build first")
    index = CorpusIndex(args.index_dir)
    if args.serve_mcp:
        serve(index)
        return
    sys.stdout.reconfigure(encoding="utf-8")
    if args.benchmark:
        index.query(args.query, args.top_k)
    start = perf_counter()
    evidence = index.query(args.query, args.top_k)
    elapsed_ms = (perf_counter() - start) * 1000
    print(evidence)
    if args.benchmark:
        print(f"WARM_QUERY_MS: {elapsed_ms:.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()
