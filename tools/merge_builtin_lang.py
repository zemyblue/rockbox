#!/usr/bin/env python3
"""Make a translation the built-in language (HAVE_BUILTIN_LANGUAGE_ONLY).

    merge_builtin_lang.py LANGDIR BUILTINDIR [FONTNAME]

LANGDIR holds genlang's English lang.h and lang_core.c, BUILTINDIR the
translation's, both generated against english.lang (same IDs). Writes
LANGDIR/lang_core.c with the translation's strings plus the English ones as
language_strings_english, and adds to LANGDIR/lang.h the declaration,
LANG_HAVE_ENGLISH_TABLE and, given FONTNAME, LANG_BUILTIN_FONTNAME.
See apps/lang/lang.make.
"""
import re
import sys
from pathlib import Path

TABLE = re.compile(
    r"unsigned char \* const language_strings\[LANG_LAST_INDEX_IN_ARRAY\] = \{\n"
    r"(.*?)\n\};\n", re.S)


ENUM_ROW = re.compile(r"^    (LANG_\w+|VOICE_\w+), /\* (\d+) \*/$", re.M)


def enum_ids(path):
    """The core string IDs (decimal-numbered rows), in index order."""
    rows = [(int(n), name) for name, n in
            ENUM_ROW.findall(path.read_text(encoding="utf-8"))]
    if [n for n, _ in rows] != list(range(len(rows))):
        die(f"{path}: unexpected enum layout")
    return [name for _, name in rows]


def die(msg):
    sys.exit(f"merge_builtin_lang.py: {msg}")


def main():
    if len(sys.argv) not in (3, 4):
        die("usage: LANGDIR BUILTINDIR [FONTNAME]")
    langdir, builtin = Path(sys.argv[1]), Path(sys.argv[2])
    font = sys.argv[3] if len(sys.argv) == 4 else ""

    # genlang writes PREFIX_enum.h beside PREFIX, numbering the IDs in its
    # input's order: put the translation's strings in english.lang's order
    en_ids = enum_ids(langdir.parent / f"{langdir.name}_enum.h")
    tr_ids = enum_ids(builtin.parent / f"{builtin.name}_enum.h")
    if sorted(en_ids) != sorted(tr_ids):
        die("the translation's string IDs differ from english.lang's")

    en_core = (langdir / "lang_core.c").read_text(encoding="utf-8")
    tr_core = (builtin / "lang_core.c").read_text(encoding="utf-8")
    m, t = TABLE.search(en_core), TABLE.search(tr_core)
    if not m or not t:
        die("no built-in string table in genlang's lang_core.c")
    tr_rows = t.group(1).split("\n")
    if len(tr_rows) != len(tr_ids) or len(m.group(1).split("\n")) != len(en_ids):
        die("a string table's length differs from its enum")
    by_name = dict(zip(tr_ids, tr_rows))
    ordered = "\n".join(by_name[name] for name in en_ids)
    tr_core = tr_core[:t.start(1)] + ordered + tr_core[t.end(1):]

    english = ("/* English strings, for the lookups by English name */\n"
               "unsigned char * const language_strings_english"
               "[LANG_LAST_INDEX_IN_ARRAY] = {\n" + m.group(1) + "\n};\n")
    # inside the HAVE_BUILTIN_LANGUAGE_ONLY branch, after the translation's table
    tr_core = TABLE.sub(lambda t: t.group(0) + english, tr_core, count=1)
    (langdir / "lang_core.c").write_text(tr_core, encoding="utf-8")

    extra = ["", "/* added by tools/merge_builtin_lang.py */",
             "#ifdef HAVE_BUILTIN_LANGUAGE_ONLY",
             "#define LANG_HAVE_ENGLISH_TABLE",
             "extern unsigned char * const language_strings_english[];",
             "#endif"]
    if font:
        if not re.fullmatch(r"[A-Za-z0-9._-]+", font):
            die(f"bad font name '{font}'")
        extra.append(f'#define LANG_BUILTIN_FONTNAME "{font}"')
    h = langdir / "lang.h"
    h.write_text(h.read_text(encoding="utf-8") + "\n".join(extra) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
