#!/usr/bin/env python3
"""Moved to `ocs cleanroom` (plugin/libexec/ocs-cleanroom). Kept so a room started from this path still finds its guard."""
import os, sys
t = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../plugin/libexec/ocs-cleanroom")
os.execv(sys.executable, [sys.executable, "-I", t, *sys.argv[1:]])
