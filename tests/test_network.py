"""
Tests for pigsim. Run with:  pytest -q
These lock in (a) network integrity vs the published Raghunath numbers and
(b) the documented redundancy behaviours that motivate the multi-layer
extension discussed in the README.
"""
import json
from pathlib import Path

import pytest

from pigsim import BooleanNetwork

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "data" / "processed" / "network.json"


@pytest.fixture(scope="module")
def net():
    return BooleanNetwork.from_json(NET)


def test_network_size(net):
    """Matches the published 265-node / 429-edge network."""
    assert len(net.node_ids) == 265
    assert len(net.edges) == 429


def test_edge_sign_counts(net):
    counts = {}
    for e in net.edges:
        counts[e["sign"]] = counts.get(e["sign"], 0) + 1
    assert counts == {"activate": 366, "inhibit": 40, "complex": 23}


def test_annotation_counts(net):
    assert sum(n["isSource"] for n in net.nodes) == 20
    assert sum(n["essential"] for n in net.nodes) == 14


def test_uvb_reaches_fixed_point(net):
    r = net.simulate(inputs={"UVB": 1})
    assert r.attractor == "fixed point"
    # melanin synthesis activates under UV
    assert r.state["Eumelanin_melan"] == 1


def test_unknown_node_raises(net):
    with pytest.raises(KeyError):
        net.simulate(inputs={"NOT_A_REAL_NODE": 1})


def test_tyr_knockout_redundancy(net):
    """
    Documented limitation: knocking out tyrosinase does NOT abolish eumelanin
    under Boolean dynamics, because MITF->Eumelanin provides a parallel path.
    This is a property of the source network, not a bug; the test pins it so
    regressions are visible.
    """
    eff = net.knockout_effect("TYR_melan", inputs={"UVB": 1})
    assert "Eumelanin_melan" not in eff  # eumelanin unchanged -> redundancy


def test_determinism(net):
    """Synchronous update is deterministic."""
    a = net.simulate(inputs={"UVB": 1})
    b = net.simulate(inputs={"UVB": 1})
    assert a.state == b.state
