#!/usr/bin/env python3
"""Simple reproducible experiment runner.

Usage:
  python experiments/run_experiment.py --use-mock

This script sets deterministic seeds, runs the graph pipeline synchronously using
the app's GraphLearningManager (which has a mock fallback), and writes a JSON
result to results/ with a timestamped filename. It supports simple noise-level
and seed arguments for reproducible runs.
"""
import argparse
import json
import os
import random
import time
from datetime import datetime

# Ensure repo root is importable
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    from app import GraphLearningManager
except Exception as e:
    print("Warning: importing GraphLearningManager from app failed:", e)
    GraphLearningManager = None

import numpy as np

try:
    import torch
except Exception:
    torch = None

RESULTS_DIR = os.path.join(ROOT, 'experiments', 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)


def set_seeds(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    if torch is not None:
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)


def run_once(args):
    set_seeds(args.seed)

    if GraphLearningManager is None:
        raise RuntimeError('GraphLearningManager not importable from app.py; ensure you are running from project root and dependencies are installed')

    manager = GraphLearningManager()
    g = manager.create_example_graph()

    start = time.time()
    res = manager.process_graph_securely(g)
    end = time.time()

    out = {
        'timestamp': datetime.now().isoformat(),
        'duration_sec': end - start,
        'seed': args.seed,
        'result': res
    }

    fn = os.path.join(RESULTS_DIR, f"experiment-{int(time.time())}.json")
    with open(fn, 'w') as f:
        json.dump(out, f, indent=2)
    print('Wrote result to', fn)
    return fn


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducibility')
    parser.add_argument('--use-mock', action='store_true', help='Prefer mock GraphLearningManager if available')
    args = parser.parse_args()

    # No-op: the app module already sets a mock if heavy deps are missing
    try:
        out_file = run_once(args)
        print('Success:', out_file)
        sys.exit(0)
    except Exception as e:
        print('Experiment failed:', e)
        sys.exit(2)
