"""Exact-image static analysis configuration; not an enabled game/runtime profile."""
import hashlib
import os
from pathlib import Path

IMAGE = os.environ["SPORERE_ANALYSIS_EXE"]
FUNCTIONS_CSV = os.environ["SPORERE_ANALYSIS_CSV"]
EXTRA_FUNCTIONS = os.environ["SPORERE_ANALYSIS_EXTRA"]
EXPECTED_SHA256 = "99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1"
if hashlib.sha256(Path(IMAGE).read_bytes()).hexdigest() != EXPECTED_SHA256:
    raise ValueError("Analysis configuration requires the exact historical Steam GA executable")

# Independently resolved by this image's PE imports and its indirect-jump thunk.
SETJMP_TARGETS = {0x011e0cec}
SETJMP_IAT = {0x013cc440}
LONGJMP_IAT = {0x013cc430}
# No GOG helper substitutions, Steam replacements or native overrides.
INLINE_HELPERS = {}
INLINE_IMPORTS = {}
NATIVE_OVERRIDES = set()
