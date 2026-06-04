# Findings & known limitations

This document records what the simulator reveals about the Raghunath et al.
(2015) network when it is run as a *dynamical* Boolean model rather than
analysed as a *static* graph. These are not bugs; they are properties of the
underlying curated network, and they are the main reason a multi-layer
successor model is worth building.

## 1. "Essential" nodes are mostly not essential under Boolean dynamics

The original paper ranked 14 nodes as essential (Table 4) by counting how many
source→target *shortest paths* each one sits on. Removing the node removes those
paths. But shortest-path disruption is not the same as functional disruption: if
a redundant longer path remains, signal still flows.

Running a single-knockout screen under a UVB stimulus
(`scripts/knockout_screen.py`) shows the disconnect:

| Node          | Paper rank (paths) | Phenotype readouts changed |
|---------------|--------------------|----------------------------|
| RAC1_melan    | 34                 | 3                          |
| MITF_melan    | 29                 | 1                          |
| NFKB1_kerat   | 25                 | 7                          |
| TYR_melan     | 18                 | 1                          |
| PLC_melan     | 14                 | 0                          |
| CASP8_kerat   | 9                  | 0                          |
| PTGS2_kerat   | 9                  | 0                          |
| ...           | ...                | mostly 0                   |

A node's shortest-path rank is a poor predictor of its dynamical effect. The
node that changes the most phenotypes (NFKB1_kerat) is not the top-ranked node.
Several top-ranked nodes change nothing.

## 2. Canonical bottlenecks do not behave like bottlenecks

Tyrosinase (`TYR_melan`) is the rate-limiting enzyme of melanogenesis; its loss
causes albinism. Yet knocking it out **does not abolish eumelanin** in the
Boolean model:

```python
net.knockout_effect("TYR_melan", inputs={"UVB": 1})
# {'Pheomelanin_melan': (1, 0)}   # eumelanin stays ON
```

The cause is structural: the network contains a direct `MITF_melan →
Eumelanin_melan` edge that bypasses TYR. The curated graph conflates
*transcriptional regulation of the melanin program* (MITF turning on the
machinery) with *enzymatic production of pigment* (TYR actually making melanin).
Boolean logic cannot distinguish "MITF licenses melanin" from "MITF produces
melanin," so the redundant edge keeps the readout ON.

## 3. Why this matters

The network was built to visualise UV-induced signalling cross-talk, and for
that purpose it is excellent. But for **genotype→phenotype prediction** — the
goal of using such a model to ask "what does perturbing gene X do to
pigmentation?" — three gaps are exposed:

1. **Missing layers.** The network is signalling-centric. The genes that
   dominate modern pigmentation GWAS (ion transporters, trafficking and
   ubiquitin machinery, melanosomal pH regulators) and the genes recovered by
   recent CRISPR screens are largely *absent*. Most of the relevant biology
   lives in layers the 1996–2014 signalling literature underweighted.
2. **No enzymatic / quantitative semantics.** Boolean ON/OFF cannot represent
   "tyrosinase is rate-limiting." A biochemistry layer (e.g. ODE kinetics for
   the melanin-synthesis core) is needed where catalysis, not regulation, is
   the operative relationship.
3. **No developmental or contextual conditioning.** The same genotype produces
   different phenotypes in melanoblasts, mature melanocytes, and UV-stressed
   adult melanocytes. A static network has no notion of context.

These three gaps define a constructive research program: a layered model
(variant → regulation → signalling → biochemistry → phenotype) with
context-specific activation. This Boolean tool is the signalling-layer
scaffold and the demonstration of why the other layers are required.
