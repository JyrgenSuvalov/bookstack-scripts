#!/usr/bin/env python3
"""Push edited markdown files back to BookStack.

Usage: push-book.py <dir>
Recursively finds .md files under <dir>, reads YAML frontmatter for page_id,
and PUTs the body back to /api/pages/<page_id> with the markdown field.
Use --dry-run to preview without sending requests.
"""
import json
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


def parse_frontmatter(text):
    """Return (meta_dict, body). Very small YAML subset: key: value per line."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        # support quoted name
        if v.startswith('"') and v.endswith('"'):
            v = json.loads(v)
        meta[k.strip()] = v
    body = text[end + 5 :]
    if body.startswith("\n"):
        body = body[1:]
    return meta, body


def api_put(env, path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        env["BS_URL"] + path,
        data=data,
        method="PUT",
        headers={
            "Authorization": f"Token {env['BS_TOKEN_ID']}:{env['BS_TOKEN_SECRET']}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    if not args:
        print(__doc__, file=sys.stderr)
        sys.exit(1)
    root = Path(args[0])
    env = load_env(Path(__file__).parent / ".env")

    md_files = sorted(root.rglob("*.md"))
    print(f"Found {len(md_files)} markdown files under {root}")
    pushed = skipped = 0
    for f in md_files:
        meta, body = parse_frontmatter(f.read_text())
        pid = meta.get("page_id")
        if not pid:
            print(f"  SKIP {f} (no page_id frontmatter)")
            skipped += 1
            continue
        if dry:
            print(f"  DRY  page {pid} <- {f} ({len(body)} bytes)")
            continue
        payload = {"markdown": body}
        if "name" in meta:
            payload["name"] = meta["name"]
        try:
            api_put(env, f"/api/pages/{pid}", payload)
            print(f"  OK   page {pid} <- {f}")
            pushed += 1
        except Exception as e:
            print(f"  FAIL page {pid} <- {f}: {e}")
            skipped += 1
    print(f"\nDone. pushed={pushed} skipped={skipped} dry_run={dry}")


if __name__ == "__main__":
    main()
