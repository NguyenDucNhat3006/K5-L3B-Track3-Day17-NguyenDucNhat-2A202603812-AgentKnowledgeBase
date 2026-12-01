"""Part 2a — Chunking.

Two strategies so you can *measure* the difference in the benchmark:

  fixed    - sliding window of N characters (the naive baseline, provided)
  heading  - one chunk per markdown section, prefixed with a breadcrumb
             "Page title > H2 > H3" so a chunk still makes sense out of context (you write it)

Every chunk is a dict:
    {"id": "graph-nexus-features-pdf-export#3", "slug": ..., "title": ..., "section": ...,
     "breadcrumb": "PDF Export > Dependencies", "text": "PDF Export > Dependencies\n\nNone. ..."}
"""
from __future__ import annotations

import re

from .crawl import load_pages

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE = re.compile(r"^```")


def fixed_chunks(page: dict, size: int = 1200, overlap: int = 200) -> list[dict]:
    """Naive baseline: cut the page body every `size` characters with `overlap`."""
    body = page["markdown"]
    out, start, i = [], 0, 0
    while start < len(body):
        text = body[start:start + size]
        out.append(_chunk(page, i, page["title"], text))
        i += 1
        start += size - overlap
    return out


def heading_chunks(page: dict, max_chars: int = 2000) -> list[dict]:
    """One chunk per section, text prefixed with its breadcrumb.

    Rules:
      * A heading line (`## Foo`) starts a new section. Lines inside ``` code fences are
        never headings (code comments often start with '#').
      * The breadcrumb is the page title followed by the *current* H2/H3/... path, e.g.
        "Combos > Arrangements > Lens". The H1 is the page title, do not repeat it.
      * Skip sections whose body (without the breadcrumb) is empty.
      * If a section is longer than `max_chars`, split it on blank lines into pieces of at
        most ~max_chars, each piece keeping the same breadcrumb.
      * Chunk text = breadcrumb + "\\n\\n" + body. Use _chunk() to build the dict.
    """
    # Part 2 — TODO: walk the lines, track the heading path, flush a chunk per section
    chunks = []
    path = []
    blocks = []
    lines = []
    in_code = False

    def finish_block():
        block = "\n".join(lines).strip("\n")
        if block.strip():
            blocks.append(block)
        lines.clear()

    def finish_section():
        finish_block()
        breadcrumb = " > ".join([page["title"], *(title for _, title in path)])
        piece = ""
        for block in blocks:
            combined = f"{piece}\n\n{block}" if piece else block
            if piece and len(combined) > max_chars:
                chunks.append(_chunk(page, len(chunks), breadcrumb, f"{breadcrumb}\n\n{piece}"))
                piece = block
            else:
                piece = combined
        if piece:
            chunks.append(_chunk(page, len(chunks), breadcrumb, f"{breadcrumb}\n\n{piece}"))
        blocks.clear()

    for line in page["markdown"].splitlines():
        if _FENCE.match(line.lstrip()):
            if not in_code:
                finish_block()
            lines.append(line)
            if in_code:
                finish_block()
            in_code = not in_code
            continue
        heading = None if in_code else _HEADING.match(line)
        if heading:
            finish_section()
            level = len(heading[1])
            while path and path[-1][0] >= level:
                path.pop()
            if level > 1:
                path.append((level, heading[2].strip()))
        elif not in_code and not line.strip():
            finish_block()
        else:
            lines.append(line)
    finish_section()
    return chunks
    # raise NotImplementedError("TODO(Part 2): walk the lines, track the heading path, flush a chunk per section")


def _chunk(page: dict, i: int, breadcrumb: str, text: str) -> dict:
    return {"id": f"{page['slug']}#{i}", "slug": page["slug"], "title": page["title"],
            "section": page.get("section", ""), "breadcrumb": breadcrumb, "text": text}


def build_chunks(strategy: str = "heading", pages: list[dict] | None = None) -> list[dict]:
    pages = pages if pages is not None else load_pages()
    fn = heading_chunks if strategy == "heading" else fixed_chunks
    return [c for p in pages for c in fn(p)]


if __name__ == "__main__":
    for strategy in ("fixed", "heading"):
        chunks = build_chunks(strategy)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{strategy:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars, max {sizes[-1]}")
    sample = [c for c in build_chunks("heading") if c["slug"].endswith("pdf-export")][:3]
    for c in sample:
        print("\n---", c["id"], "|", c["breadcrumb"], "\n", c["text"][:300])
