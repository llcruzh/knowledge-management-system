from __future__ import annotations
import argparse
import sys

from .db import init_db
from .services import (
    create_note, get_note, list_notes, update_note, delete_note, get_note_tags
)
from .search import search_notes

def _print_note(note, tags: list[str] | None = None) -> None:
    tags = tags or []
    print(f"[{note.id}] {note.title}")
    if note.content:
        print(f"  content: {note.content}")
    print(f"  tags: {', '.join(tags) if tags else '(none)'}")
    print(f"  created: {note.created_at} | updated: {note.updated_at}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="knowledge", description="Knowledge Management System (CLI)")
    p.add_argument("--db", default=None, help="Path to SQLite db file (default: ./knowledge.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Initialize database schema")

    add = sub.add_parser("add", help="Create a note")
    add.add_argument("--title", required=True)
    add.add_argument("--content", default="")
    add.add_argument("--tag", action="append", default=[])

    ls = sub.add_parser("list", help="List notes (optionally by tag)")
    ls.add_argument("--tag", default=None)
    ls.add_argument("--limit", default=50, type=int)
    ls.add_argument("--offset", default=0, type=int)

    show = sub.add_parser("show", help="Show a note by id")
    show.add_argument("id", type=int)

    upd = sub.add_parser("update", help="Update note fields and/or tags")
    upd.add_argument("id", type=int)
    upd.add_argument("--title", default=None)
    upd.add_argument("--content", default=None)
    upd.add_argument("--add-tag", action="append", default=[])
    upd.add_argument("--remove-tag", action="append", default=[])

    find = sub.add_parser("search", help="Search notes by keyword")
    find.add_argument("query")
    find.add_argument("--limit", default=50, type=int)
    find.add_argument("--offset", default=0, type=int)

    delete = sub.add_parser("delete", help="Delete a note")
    delete.add_argument("id", type=int)

    return p

def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    args = build_parser().parse_args(argv)

    try:
        if args.cmd == "init":
            init_db(args.db)
            print("✅ Database initialized.")
            return 0

        init_db(args.db)

        if args.cmd == "add":
            note = create_note(args.title, args.content, tags=args.tag, db_path=args.db)
            print("✅ Created:")
            _print_note(note, get_note_tags(note.id, args.db))
            return 0

        if args.cmd == "list":
            notes = list_notes(tag=args.tag, limit=args.limit, offset=args.offset, db_path=args.db)
            if not notes:
                print("(no notes found)")
                return 0
            for n in notes:
                tags = get_note_tags(n.id, args.db)
                print(f"[{n.id}] {n.title} | tags:{','.join(tags) if tags else '-'}")
            return 0

        if args.cmd == "show":
            note = get_note(args.id, args.db)
            if not note:
                print("Not found.")
                return 1
            _print_note(note, get_note_tags(note.id, args.db))
            return 0

        if args.cmd == "update":
            note = update_note(
                args.id,
                title=args.title,
                content=args.content,
                add_tags=args.add_tag,
                remove_tags=args.remove_tag,
                db_path=args.db,
            )
            print("✅ Updated:")
            _print_note(note, get_note_tags(note.id, args.db))
            return 0

        if args.cmd == "search":
            notes = search_notes(args.query, limit=args.limit, offset=args.offset, db_path=args.db)
            if not notes:
                print("(no matches)")
                return 0
            for n in notes:
                tags = get_note_tags(n.id, args.db)
                print(f"[{n.id}] {n.title} | tags:{','.join(tags) if tags else '-'}")
            return 0

        if args.cmd == "delete":
            delete_note(args.id, args.db)
            print("🗑️ Deleted.")
            return 0

        return 0

    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
