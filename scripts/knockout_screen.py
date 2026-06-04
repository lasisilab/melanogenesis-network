#!/usr/bin/env python3
"""
knockout_screen.py — systematic single-knockout screen.

For each node the original paper flagged as "essential" (Table 4), knock it out
under a UVB stimulus and report which phenotype readouts change. This quantifies
the gap between the paper's shortest-path notion of essentiality and what
actually happens under Boolean propagation — the central methodological point
discussed in docs/FINDINGS.md.

Run:
    PYTHONPATH=src python scripts/knockout_screen.py
"""
from __future__ import annotations

from pathlib import Path

from pigsim import BooleanNetwork

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "data" / "processed" / "network.json"


def main():
    net = BooleanNetwork.from_json(NET)
    essential = sorted(
        (n for n in net.nodes if n["essential"]),
        key=lambda n: -n["essentialRank"],
    )

    print(f"{'Node':<18}{'paper rank':>11}{'phenotypes changed':>22}")
    print("-" * 51)
    for n in essential:
        eff = net.knockout_effect(n["id"], inputs={"UVB": 1})
        changed = ", ".join(sorted(eff)) if eff else "(none)"
        print(f"{n['id']:<18}{n['essentialRank']:>11}{len(eff):>10}   {changed}")

    print(
        "\nInterpretation: a high paper rank (many shortest paths disrupted) "
        "frequently corresponds to few or no phenotype changes under Boolean "
        "dynamics, because redundant parallel paths keep downstream nodes "
        "active. See docs/FINDINGS.md."
    )


if __name__ == "__main__":
    main()
