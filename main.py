#!/usr/bin/env python3
"""The Perfect Iced Matcha Latte in Grams — entry program (program/v1).

Writes one text to /output/entry.txt: a short DIY iced matcha latte
recipe in grams (ceremonial matcha, water, milk, sweetener, plus the
ice that makes it iced), with whisking and layering steps and one
temperature tip, at most 500 characters as the gate requires.

The recipe is the winner of a 6-variant blind head-to-head tournament
(see TOURNAMENT.md), revised once after the final. The ratios are the
balanced home-cafe ones: 4g ceremonial matcha whisked into 40g water
(a smooth, pourable concentrate, not a paste and not tea-thin), 160g
cold whole milk so the matcha still leads, 10g honey or syrup for
gentle sweetness, and 100g ice. Sifting plus a brisk M-motion whisk
prevents clumps; stirring the sweetener into the warm matcha makes
it dissolve evenly instead of sinking in cold milk; pouring the
matcha slowly over ice and milk gives the clean green layer. The one
tip is temperature: 75-80°C water, because hotter water turns
ceremonial matcha bitter and cooler water leaves clumps and a dull
flavour. The revision spent the spare characters on exactly those
accuracy cues (whole milk, honey-or-syrup, glossy, sweetener while
warm, clumps) and nothing else, keeping the recipe simple.

Robustness notes (second full write): the entry is validated against
every hard gate before anything is written — length, gram quantities
for all four required ingredients plus ice, whisking and layering
steps, and the temperature tip — then written atomically via a
temporary file in the destination directory (mode 0644 set before
the rename, so the file the harness reads is never briefly
unreadable or half-written) and read back afterwards to prove the
bytes on disk are exactly the intended recipe. If /output exists but
is not writable, the program falls back to ./output instead of
crashing, so a local run still produces inspectable output; in the
sandbox /output is writable and is used.
"""

import os
import re
import sys
import tempfile

MAX_CHARS = 500

# The tournament winner, after its final revision. 484 characters,
# so even with the trailing newline the file stays under the cap.
ENTRY = (
    "Perfect Iced Matcha Latte (1 glass)\n"
    "4g ceremonial matcha, 40g water at 78°C, 160g cold whole milk, "
    "10g honey or syrup, 100g ice.\n"
    "1. Sift matcha into a bowl. Add water; whisk briskly in an M "
    "motion for 20 seconds until glossy and lump-free. Stir in "
    "sweetener while warm.\n"
    "2. Fill a glass with ice, pour in milk, then slowly pour matcha "
    "over the ice so it layers on top. Stir before drinking.\n"
    "Tip: Keep water at 75–80°C: hotter makes matcha bitter, cooler "
    "leaves clumps and dull flavour."
)

# Every component the brief requires, with its gram quantity, plus
# the whisking step, the layering step and the temperature tip.
REQUIRED = (
    (r"\b4g ceremonial matcha\b", "ceremonial matcha in grams"),
    (r"\b40g water\b", "water in grams"),
    (r"\b160g cold whole milk\b", "milk in grams"),
    (r"\b10g honey or syrup\b", "sweetener in grams"),
    (r"\b100g ice\b", "ice in grams"),
    (r"\bwhisk\b", "whisking step"),
    (r"\blayers on top\b", "layering step"),
    (r"Tip: Keep water at 75–80°C", "temperature tip"),
)


def validate(text: str) -> bytes:
    """Check every hard gate and return the exact bytes to write.

    Raises ValueError with a plain reason instead of asserting, so a
    failure is readable in the grader log even under `python3 -O`.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("entry must be non-empty text, not only whitespace")
    if text.strip() != text:
        raise ValueError("entry must not have leading/trailing whitespace")
    if "\r" in text:
        raise ValueError("entry must not contain carriage returns")
    if not 1 <= len(text) <= MAX_CHARS:
        raise ValueError(f"entry is {len(text)} characters, cap is {MAX_CHARS}")
    for pattern, label in REQUIRED:
        if not re.search(pattern, text):
            raise ValueError(f"entry is missing: {label}")
    payload = (text + "\n").encode("utf-8")
    # The gate counts characters of UTF-8 text; decode the payload
    # back to prove it round-trips and stays within the cap.
    if len(payload.decode("utf-8").rstrip("\n")) > MAX_CHARS:
        raise ValueError("entry exceeds the character cap once encoded")
    return payload


def candidate_dirs() -> list[str]:
    """Directories to try, best first: the sandbox path, then local."""
    dirs = []
    if os.path.isdir("/output"):
        dirs.append("/output")
    dirs.append(os.path.join(os.getcwd(), "output"))
    return dirs


def write_atomically(out_dir: str, payload: bytes) -> str:
    """Write entry.txt in out_dir atomically with mode 0644."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        # mkstemp creates the file 0600; widen before the rename so
        # the published file is 0644 from the moment it appears.
        os.fchmod(fd, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return path


def write_entry(payload: bytes) -> str:
    """Write to /output/entry.txt, falling back to ./output locally."""
    last_error: OSError | None = None
    for out_dir in candidate_dirs():
        try:
            path = write_atomically(out_dir, payload)
        except OSError as error:  # e.g. /output present but read-only
            last_error = error
            continue
        with open(path, "rb") as handle:
            if handle.read() != payload:
                raise OSError(f"read-back mismatch at {path}")
        return path
    raise OSError(f"could not write entry.txt anywhere: {last_error}")


def main() -> int:
    payload = validate(ENTRY)
    path = write_entry(payload)
    print(ENTRY)
    print(f"[{len(ENTRY)} characters, {len(payload)} bytes -> {path}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
