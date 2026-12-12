#!/usr/bin/env python3
"""Write one loading-screen tip for real life to /output/entry.txt.

Entry for make.fun's "Funniest Loading Screen Tip for Real Life Wins"
bounty. The brief: a single sentence of at most 25 words about surviving
everyday adult life, in loading-screen voice -- second person, short, a
little fake helpfulness, one clean turn rather than a list of complaints.
The gate: /output/entry.txt must be UTF-8 text of 1 to 160 characters,
not only whitespace.

The tip finds its laugh in one small, familiar adult indignity: the
cheap bin bag that splits on the way out. The fake-helpful advice ("buy
the good bin bags") sets up a practical tip, and the turn reframes the
failure as a social event -- the cheap bag will "introduce you to
everything you threw away this week", so last Tuesday's leftovers come
back to meet you on the stairs. One chore, one turn, no complaint list.

Pure standard library, deterministic: the same bytes on every run.
"""

import os
import sys

TIP = (
    "Tip: buy the good bin bags, because the cheap ones will "
    "introduce you to everything you threw away this week."
)

MAX_CHARS = 160  # competition gate: 1 to 160 characters
MAX_WORDS = 25  # brief: a single sentence of at most 25 words


def validate(text):
    """Raise ValueError unless text passes the gate and the brief."""
    if not isinstance(text, str):
        raise ValueError("entry must be text")
    if not 1 <= len(text) <= MAX_CHARS:
        raise ValueError(f"entry is {len(text)} characters, gate is 1-{MAX_CHARS}")
    if not text.strip():
        raise ValueError("entry is only whitespace")
    if text != text.strip():
        raise ValueError("entry has leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        raise ValueError("entry contains control characters")
    words = text.split()
    if len(words) > MAX_WORDS:
        raise ValueError(f"entry is {len(words)} words, brief allows {MAX_WORDS}")
    # Single sentence: exactly one sentence-ending mark, at the end.
    if not text.endswith("."):
        raise ValueError("entry must end with a full stop")
    if any(mark in text[:-1] for mark in ".!?"):
        raise ValueError("entry must be a single sentence")
    if not any(ch.isalpha() for ch in text):
        raise ValueError("entry contains no letters")
    lowered = text.lower()
    if " you " not in f" {lowered} " and "your" not in lowered:
        raise ValueError("entry must speak in the second person")
    text.encode("utf-8")  # must be encodable as UTF-8
    return text


def output_path():
    directory = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(directory, "entry.txt")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        return self_test()
    if argv:
        print(f"usage: {sys.argv[0]} [--self-test]", file=sys.stderr)
        return 2
    text = validate(TIP)
    path = output_path()
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    data = text.encode("utf-8")
    # Atomic write: a temp file in the same directory, flushed and fsynced,
    # then os.replace, so a reader never sees a half-written entry and a
    # crash mid-write leaves the previous entry (or nothing) intact.
    tmp_path = os.path.join(directory, ".entry.txt.tmp")
    with open(tmp_path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_path, path)
    # Prove the write byte-for-byte, not just by character count: the
    # sealed scorer reads bytes, so the read-back must match exactly,
    # with no trailing newline added.
    with open(path, "rb") as handle:
        written = handle.read()
    if written != data or len(written) != len(data):
        print(
            f"read-back mismatch: wrote {len(data)} bytes, "
            f"read {len(written)} bytes",
            file=sys.stderr,
        )
        return 1
    print(
        f"wrote {path}: {len(text)} characters, {len(text.split())} words, "
        f"{len(data)} bytes"
    )
    print(text)
    return 0


def self_test():
    cases = [
        (TIP, True),
        ("Tip: water your plant before it files a complaint against you.", True),
        ("", False),
        ("   ", False),
        ("x" * 161, False),
        ("Two sentences. Right here.", False),
        ("No full stop at the end", False),
        ("Tip: " + "word " * 30 + "you.", False),
        ("A tip with no second person at all.", False),
        ("Tip: you\nshould not break lines.", False),
        (" Tip: leading space, you.", False),
    ]
    failures = 0
    for text, should_pass in cases:
        try:
            validate(text)
            passed = True
        except ValueError:
            passed = False
        if passed != should_pass:
            failures += 1
            print(f"FAIL: {text!r} passed={passed}, expected {should_pass}")
    print(f"self-test: {len(cases) - failures}/{len(cases)} cases as expected")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
