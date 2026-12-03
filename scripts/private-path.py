#!/usr/bin/env python3
"""Resolve a private build destination and reject source repositories."""
import sys
from game_data import private_path
try:
    if len(sys.argv) != 2:
        raise ValueError("Pass one private path")
    print(private_path(sys.argv[1]))
except (ValueError, OSError) as error:
    sys.exit(str(error))
