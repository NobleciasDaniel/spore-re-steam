#!/usr/bin/env python3
import sys
from game_data import main
sys.argv.insert(1, "inspect")
sys.exit(main())
