"""Duo Phone Tools eval. The modules inside are flat (fmt, loop, scorer, mock_exec...) as in the research code they
come from, so this folder goes on sys.path and they import each other by short name."""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
