"""
network.py — the Boolean network engine.

Update rule (threshold / majority-vote, the standard for signed Boolean nets):

    for each non-clamped node:
        score = (sum of active activators) - (sum of active inhibitors)
        score > 0  -> ON
        score < 0  -> OFF
        score == 0 -> hold previous state

Complex-formation edges count as activating (in this network, complex nodes
carry their own incoming edges, so a partner->complex edge is a positive
contribution). Source nodes with no incoming edges hold whatever value the
caller sets. Knockouts clamp to 0; forced nodes clamp to 1.

This mirrors the logic implemented in web/simulator.html so the browser tool
and the Python tool agree.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional


# sign string -> integer weight
_SIGN_WEIGHT = {"activate": 1, "inhibit": -1, "complex": 1}


@dataclass
class SimulationResult:
    """Outcome of a single simulation run."""
    state: dict[str, int]
    attractor: str               # 'fixed point' | 'cycle (period N)' | 'no convergence' | 'fixed (async)'
    steps: int
    nodes_meta: dict[str, dict] = field(default_factory=dict, repr=False)

    def phenotypes(self) -> dict[str, int]:
        """Final state of phenotype / biological-process nodes only."""
        return {
            nid: self.state[nid]
            for nid, meta in self.nodes_meta.items()
            if meta.get("isPhenotype")
        }

    def active(self) -> list[str]:
        """All nodes that are ON in the final state."""
        return [nid for nid, v in self.state.items() if v == 1]


class BooleanNetwork:
    def __init__(self, nodes: list[dict], edges: list[dict]):
        self.nodes = nodes
        self.edges = edges
        self.node_ids = [n["id"] for n in nodes]
        self.meta = {n["id"]: n for n in nodes}

        # incoming edges: target -> [(source, weight), ...]
        self.incoming: dict[str, list[tuple[str, int]]] = {
            nid: [] for nid in self.node_ids
        }
        for e in edges:
            w = _SIGN_WEIGHT[e["sign"]]
            self.incoming[e["target"]].append((e["source"], w))

        self.no_incoming = {
            nid for nid in self.node_ids if not self.incoming[nid]
        }

    # ------------------------------------------------------------------ #
    # construction
    # ------------------------------------------------------------------ #
    @classmethod
    def from_json(cls, path: str | Path) -> "BooleanNetwork":
        with open(path) as f:
            data = json.load(f)
        return cls(data["nodes"], data["edges"])

    # ------------------------------------------------------------------ #
    # simulation
    # ------------------------------------------------------------------ #
    def simulate(
        self,
        inputs: Optional[dict[str, int]] = None,
        knockouts: Optional[Iterable[str]] = None,
        forced: Optional[Iterable[str]] = None,
        async_update: bool = False,
        max_steps: int = 200,
        seed: Optional[int] = None,
    ) -> SimulationResult:
        inputs = inputs or {}
        knockouts = set(knockouts or [])
        forced = set(forced or [])
        self._validate(inputs, knockouts, forced)

        if async_update:
            return self._simulate_async(inputs, knockouts, forced, max_steps, seed)
        return self._simulate_sync(inputs, knockouts, forced, max_steps)

    def _validate(self, inputs, knockouts, forced):
        unknown = (
            set(inputs) | set(knockouts) | set(forced)
        ) - set(self.node_ids)
        if unknown:
            raise KeyError(f"unknown node(s): {sorted(unknown)}")

    def _init_state(self, inputs, knockouts, forced) -> dict[str, int]:
        state = {nid: 0 for nid in self.node_ids}
        for nid, v in inputs.items():
            state[nid] = int(v)
        for nid in knockouts:
            state[nid] = 0
        for nid in forced:
            state[nid] = 1
        return state

    def _simulate_sync(self, inputs, knockouts, forced, max_steps) -> SimulationResult:
        state = self._init_state(inputs, knockouts, forced)
        history = [self._key(state)]
        attractor, steps = "no convergence", max_steps

        for step in range(max_steps):
            new = {}
            for nid in self.node_ids:
                if nid in knockouts:
                    new[nid] = 0
                    continue
                if nid in forced:
                    new[nid] = 1
                    continue
                ins = self.incoming[nid]
                if not ins:
                    new[nid] = state[nid]
                    continue
                score = sum(w * state[s] for s, w in ins)
                new[nid] = 1 if score > 0 else (0 if score < 0 else state[nid])
            state = new
            key = self._key(state)
            if key in history:
                period = len(history) - history.index(key)
                attractor = "fixed point" if period == 1 else f"cycle (period {period})"
                steps = step + 1
                break
            history.append(key)

        return SimulationResult(state, attractor, steps, self.meta)

    def _simulate_async(self, inputs, knockouts, forced, max_steps, seed) -> SimulationResult:
        rng = random.Random(seed)
        state = self._init_state(inputs, knockouts, forced)
        updatable = [
            nid for nid in self.node_ids
            if nid not in knockouts and nid not in forced and nid not in self.no_incoming
        ]
        attractor, steps = "unstable/cycle", max_steps * 10
        stable = 0
        for step in range(max_steps * 10):
            nid = rng.choice(updatable)
            ins = self.incoming[nid]
            score = sum(w * state[s] for s, w in ins)
            new_val = 1 if score > 0 else (0 if score < 0 else state[nid])
            if new_val != state[nid]:
                state[nid] = new_val
                stable = 0
            else:
                stable += 1
                if stable > len(updatable) * 5:
                    attractor, steps = "fixed (async)", step
                    break
        return SimulationResult(state, attractor, steps, self.meta)

    # ------------------------------------------------------------------ #
    # convenience analyses
    # ------------------------------------------------------------------ #
    def knockout_effect(
        self,
        target_node: str,
        inputs: Optional[dict[str, int]] = None,
        **kw,
    ) -> dict[str, tuple[int, int]]:
        """
        Compare phenotype readouts with vs without knocking out `target_node`.
        Returns {phenotype: (baseline_state, knockout_state)} for changed nodes.
        """
        base = self.simulate(inputs=inputs, **kw)
        ko = self.simulate(inputs=inputs, knockouts={target_node}, **kw)
        bp, kp = base.phenotypes(), ko.phenotypes()
        return {p: (bp[p], kp[p]) for p in bp if bp[p] != kp[p]}

    @staticmethod
    def _key(state: dict[str, int]) -> str:
        return "".join(str(state[k]) for k in state)
