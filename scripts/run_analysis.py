#!/usr/bin/env python3
"""Run explicit stages. Final evaluation requires a committed frozen specification."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from incrementality.data import audit_and_split
from incrementality.workflow import evaluate, fit_development, freeze


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', choices=['audit','develop','freeze','evaluate','report'])
    args = p.parse_args()
    cfg = json.loads((ROOT/'config/analysis.json').read_text())
    if args.stage == 'audit':
        audit, split = audit_and_split(ROOT,cfg)
        print(json.dumps({'rows':audit['n_rows'],'counts':split['counts']},indent=2))
    elif args.stage == 'develop':
        print(json.dumps(fit_development(ROOT,cfg),indent=2))
    elif args.stage == 'freeze':
        lock = freeze(ROOT)
        print(f"Frozen {len(lock['files'])} files and fitted models. Commit and tag evaluation-locked next.")
    elif args.stage == 'evaluate':
        print(json.dumps(evaluate(ROOT,cfg),indent=2))
    else:
        from incrementality.presentation import render
        render(ROOT,cfg)
        print('Generated five figures, README, and Japanese report from saved tables.')


if __name__ == '__main__':
    main()
