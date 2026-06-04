#!/usr/bin/env python3
"""
build_network.py
================
Regenerate the processed Boolean-network JSON from the Raghunath et al. (2015)
supplementary spreadsheets.

Inputs (data/raw/):
  - 13104_2015_1128_MOESM1_ESM.xlsx  (Additional file 1: typed directed edges +
                                       per-edge literature references)
  - 13104_2015_1128_MOESM2_ESM.xlsx  (Additional file 2: node-level network
                                       properties / centrality metrics)

Output (data/processed/):
  - network.json   {nodes: [...], edges: [...]}

The two source files describe the SAME 265-node / 429-edge network. File 1 adds
the interaction *type* per edge (24 distinct verbs); file 2 adds node centrality
metrics. This script reconciles them and emits a single typed, annotated graph.

Run:
    python scripts/build_network.py
"""

from __future__ import annotations
import json
import sys
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "network.json"

MOESM1 = RAW / "13104_2015_1128_MOESM1_ESM.xlsx"   # typed edges + references
MOESM2 = RAW / "13104_2015_1128_MOESM2_ESM.xlsx"   # node properties

# --------------------------------------------------------------------------
# Interaction-verb -> Boolean sign mapping
# --------------------------------------------------------------------------
# Every edge in the Raghunath network carries one of 24 interaction verbs.
# For Boolean dynamics we collapse them into three classes:
#   activate : source contributes positively to target activation
#   inhibit  : source contributes negatively
#   complex  : complex formation; treated as activating (both partners needed,
#              but in this network complex nodes have their own incoming edges,
#              so a partner -> complex edge is a positive contribution)
ACTIVATING = {
    "activates", "increases expression", "induces", "increases level",
    "catalysis", "increases release", "increases", "increase expression",
    "increases stability", "regulates", "gets converted to",
    "increases expression [mrna stability]",
    "phosphorylates/activates/degrades", "involved in",
}
INHIBITING = {
    "inhibits", "inhibits expression", "decreases", "decreases expression",
    "induces complex dissociation", "dissociates to",
}
COMPLEX = {
    "forms complex", "induces complex formation", "associates", "binds",
}


def classify(verb: str) -> str:
    v = verb.strip().lower()
    if v in ACTIVATING:
        return "activate"
    if v in INHIBITING:
        return "inhibit"
    if v in COMPLEX:
        return "complex"
    return "unknown"


# --------------------------------------------------------------------------
# Node annotations from the source paper (Tables 2 & 4)
# --------------------------------------------------------------------------
# Source nodes (Table 2): receptors / environmental triggers used as pathway
# entry points in the original shortest-path analysis.
SOURCE_NODES = {
    "MET_melan", "EDNRB_melan", "EGFR_kerat", "PTGER1_melan", "PTGER2_kerat",
    "PTGER3_melan", "PTGER4_kerat", "FAS_kerat", "FZD3_melan", "CSF2RA_melan",
    "IL1R1_kerat", "IL6R_kerat", "KIT_melan", "MC1R_kerat", "MC1R_melan",
    "F2RL1_kerat", "TNFRSF1A_kerat", "NTRK1_melan", "UVA", "UVB",
}

# Essential nodes (Table 4): node -> number of source->target paths it is
# essential in, per the paper's shortest-path perturbation analysis.
ESSENTIAL_NODES = {
    "RAC1_melan": 34, "MITF_melan": 29, "NFKB1_kerat": 25, "TYR_melan": 18,
    "PLC_melan": 14, "PTGS2_kerat": 9, "CASP8_kerat": 9, "F2RL1_kerat": 8,
    "AKT1_melan": 7, "ADCY4_melan": 7, "CREB1_melan": 4, "PRKCD_kerat": 2,
    "PTGER1_melan": 1, "MC1R_melan": 1,
}

# Substrings that mark a node as a biological-process / phenotype readout.
PHENOTYPE_KEYWORDS = [
    "Eumelanin", "Pheomelanin", "Dendrite", "Melanosome", "Apoptosis",
    "proliferation", "biogenesis", "survival", "cycle_arrest", "migration",
    "aging", "inflammation", "Repair", "Damage", "Peroxidation", "Melanogenesis",
]


def compartment(name: str) -> str:
    if name.endswith("_kerat"):
        return "keratinocyte"
    if name.endswith("_melan"):
        return "melanocyte"
    if name in ("UV", "UVA", "UVB"):
        return "environment"
    return "other"


def is_phenotype(name: str) -> bool:
    return any(k.lower() in name.lower() for k in PHENOTYPE_KEYWORDS)


# --------------------------------------------------------------------------
# Load + reconcile
# --------------------------------------------------------------------------
def load_edges() -> pd.DataFrame:
    df = pd.read_excel(MOESM1, sheet_name="Network", header=1)
    df.columns = ["source", "target", "interaction", "reference"]
    df = df.dropna(subset=["source", "target", "interaction"])
    for c in ("source", "target", "interaction"):
        df[c] = df[c].astype(str).str.strip()
    df["reference"] = df["reference"].astype(str).str.strip()
    df["sign"] = df["interaction"].apply(classify)
    unknown = df[df["sign"] == "unknown"]["interaction"].unique()
    if len(unknown):
        raise ValueError(f"Unmapped interaction verbs: {sorted(unknown)}")
    return df


def load_node_metrics() -> dict:
    df = pd.read_excel(MOESM2, sheet_name="node_properties", header=1)
    cols = ["Node", "Indegree", "Outdegree", "BetweennessCentrality",
            "ClosenessCentrality", "EdgeCount"]
    df = df[cols].dropna(subset=["Node"])
    df["Node"] = df["Node"].astype(str).str.strip()
    return {row["Node"]: row.to_dict() for _, row in df.iterrows()}


def build() -> dict:
    if not MOESM1.exists() or not MOESM2.exists():
        sys.exit(f"Raw source files missing in {RAW}. See data/raw/README.md")

    edges_df = load_edges()
    metrics = load_node_metrics()

    node_ids = sorted(set(edges_df["source"]) | set(edges_df["target"]))

    # consistency check against the published network size
    assert len(node_ids) == 265, f"expected 265 nodes, got {len(node_ids)}"
    assert len(edges_df) == 429, f"expected 429 edges, got {len(edges_df)}"

    def num(m, k):
        v = m.get(k)
        return float(v) if pd.notna(v) else 0.0

    nodes = []
    for n in node_ids:
        m = metrics.get(n, {})
        nodes.append({
            "id": n,
            "label": n.replace("_kerat", "").replace("_melan", ""),
            "compartment": compartment(n),
            "indegree": int(num(m, "Indegree")),
            "outdegree": int(num(m, "Outdegree")),
            "edgeCount": int(num(m, "EdgeCount")),
            "betweenness": num(m, "BetweennessCentrality"),
            "isSource": n in SOURCE_NODES,
            "isPhenotype": is_phenotype(n),
            "essential": n in ESSENTIAL_NODES,
            "essentialRank": ESSENTIAL_NODES.get(n, 0),
        })

    edges = [{
        "source": r["source"],
        "target": r["target"],
        "interaction": r["interaction"],
        "sign": r["sign"],
        "reference": r["reference"],
    } for _, r in edges_df.iterrows()]

    return {"nodes": nodes, "edges": edges}


def main():
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))

    signs = {}
    for e in data["edges"]:
        signs[e["sign"]] = signs.get(e["sign"], 0) + 1
    print(f"Wrote {OUT}")
    print(f"  nodes: {len(data['nodes'])}")
    print(f"  edges: {len(data['edges'])}  {signs}")
    print(f"  phenotype nodes: {sum(n['isPhenotype'] for n in data['nodes'])}")
    print(f"  source nodes:    {sum(n['isSource'] for n in data['nodes'])}")
    print(f"  essential nodes: {sum(n['essential'] for n in data['nodes'])}")


if __name__ == "__main__":
    main()
