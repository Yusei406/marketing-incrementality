#!/usr/bin/env python3
"""Recompute stage-one effects from pinned data and render the current documents."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from incrementality.stage_one.analysis import compute
from incrementality.stage_one.presentation import render

if __name__=='__main__':
    render(ROOT,*compute(ROOT))
    print('Stage one complete: recomputed effects, multiplicity checks, three figures, and current documents.')
