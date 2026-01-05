"""
Profile main_int.py with cProfile and save reports.

Outputs (under output/):
  - profile.prof       Raw cProfile stats
  - profile_top.txt    Top functions by cumulative time

Usage examples (PowerShell):
  # Fast run (reduced iterations, skip IO) to locate hotspots quickly
  $env:EC_ITERATIONS = 5; $env:EC_SKIP_IO = '1'; python scripts/profile_main_int.py

  # Full run with periodic Excel writing every 10 iterations
  $env:EC_ITERATIONS = 30; $env:EC_WRITE_EVERY = 10; python scripts/profile_main_int.py
"""
from __future__ import annotations

import cProfile
import pstats
from pathlib import Path
import runpy
import os


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'output'
OUTPUT.mkdir(parents=True, exist_ok=True)


def main():
    profile_path = OUTPUT / 'profile.prof'

    # Ensure defaults if user didn't set them
    os.environ.setdefault('EC_ITERATIONS', '10')  # keep short by default for profiling
    os.environ.setdefault('EC_SKIP_IO', '1')      # skip heavy I/O during profiling

    print(f"Profiling main_int.py with EC_ITERATIONS={os.environ['EC_ITERATIONS']} "
          f"EC_SKIP_IO={os.environ['EC_SKIP_IO']} EC_WRITE_EVERY={os.environ.get('EC_WRITE_EVERY','0')}")

    pr = cProfile.Profile()
    pr.enable()
    try:
        runpy.run_path(str(ROOT / 'main_int.py'), run_name='__main__')
    finally:
        pr.disable()
        pr.dump_stats(str(profile_path))

    # Write top stats
    stats = pstats.Stats(str(profile_path))
    stats.strip_dirs().sort_stats(pstats.SortKey.CUMULATIVE)
    top_txt = OUTPUT / 'profile_top.txt'
    with top_txt.open('w', encoding='utf-8') as f:
        stats.stream = f
        stats.print_stats(50)

    print(f"Saved profile to {profile_path}")
    print(f"Saved top functions to {top_txt}")
    print("Tip: Use snakeviz or gprof2dot for deeper visualization if desired.")


if __name__ == '__main__':
    main()
