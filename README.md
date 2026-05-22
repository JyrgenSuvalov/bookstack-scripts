# bookstack-scripts

Tiny tools for editing BookStack pages as local markdown files.

## Setup

```bash
cp .env.example .env
# fill in BS_URL (your BookStack base URL, no trailing slash), BS_TOKEN_ID, BS_TOKEN_SECRET
```

Create the API token in BookStack: avatar → Edit Profile → API Tokens → Create Token.
The user's role needs the "Access system API" permission.

## Usage

Dump a book's pages to local `.md` files (one file per page, with `page_id` frontmatter):

```bash
python3 dump-book.py <BOOK_ID> [output_dir]   # default output_dir: dump/
```

Edit the files in your editor of choice. Don't touch the frontmatter — `page_id` is how
push knows which page to update. Renaming a page is fine: change `name:` in frontmatter.

Push edits back:

```bash
python3 push-book.py <dir> [--dry-run]
```

`push-book.py` recursively finds `*.md` under the given directory and `PUT`s each one to
`/api/pages/<page_id>` with the markdown body. It will not create or delete pages.

## Caveats

- Pages authored in WYSIWYG have no markdown source and are skipped on dump (warning printed).
  Convert them once via the BookStack UI ("Switch to markdown editor"), or pull the HTML
  and run it through pandoc.
- Renaming a page (changing `name:`) regenerates its slug — old direct URLs to the page
  will 404.
