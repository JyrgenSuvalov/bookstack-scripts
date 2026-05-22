#!/usr/bin/env python3
"""Dump a BookStack book as markdown files, one per page.

Usage: dump-book.py <book_id> [output_dir]
Layout:
  <out>/<book-slug>/<NN>-<page-slug>.md                  (pages directly in book)
  <out>/<book-slug>/<NN>-<chapter-slug>/<MM>-<page-slug>.md
Each file has YAML frontmatter with page_id and name.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path


def load_env(path):
    env = {}
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k] = v
    return env


def api_get(env, path):
    req = urllib.request.Request(
        env["BS_URL"] + path,
        headers={"Authorization": f"Token {env['BS_TOKEN_ID']}:{env['BS_TOKEN_SECRET']}"},
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def write_page(env, page_id, dest):
    page = api_get(env, f"/api/pages/{page_id}")
    md = page.get("markdown") or ""
    if not md:
        # Page was created in WYSIWYG mode — only HTML exists.
        print(f"  WARN page {page_id} has no markdown (WYSIWYG-only); skipping", file=sys.stderr)
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    frontmatter = (
        "---\n"
        f"page_id: {page['id']}\n"
        f"name: {json.dumps(page['name'])}\n"
        "---\n\n"
    )
    dest.write_text(frontmatter + md)
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    book_id = int(sys.argv[1])
    out_root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("dump")
    env_path = Path(__file__).parent / ".env"
    env = load_env(env_path)

    book = api_get(env, f"/api/books/{book_id}")
    book_dir = out_root / book["slug"]
    book_dir.mkdir(parents=True, exist_ok=True)
    print(f"Book: {book['name']} (id={book['id']}) -> {book_dir}")

    written = skipped = 0
    for i, item in enumerate(book.get("contents", []), 1):
        prefix = f"{i:02d}"
        if item["type"] == "page":
            dest = book_dir / f"{prefix}-{item['slug']}.md"
            print(f"  page {item['id']}: {item['name']}")
            if write_page(env, item["id"], dest):
                written += 1
            else:
                skipped += 1
        elif item["type"] == "chapter":
            ch_dir = book_dir / f"{prefix}-{item['slug']}"
            print(f"  chapter {item['id']}: {item['name']}")
            for j, page in enumerate(item.get("pages", []), 1):
                dest = ch_dir / f"{j:02d}-{page['slug']}.md"
                print(f"    page {page['id']}: {page['name']}")
                if write_page(env, page["id"], dest):
                    written += 1
                else:
                    skipped += 1

    print(f"\nDone. {written} pages written, {skipped} skipped.")


if __name__ == "__main__":
    main()
