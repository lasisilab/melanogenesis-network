# Model card

**Model name:** pigsim — Boolean signalling model of UV-mediated skin pigmentation
**Version:** 0.1.0
**Underlying network:** Raghunath et al. (2015), 265 nodes / 429 directed typed edges

## Intended use

- Exploring signal propagation and cross-talk in the curated UV-pigmentation
  signalling network.
- Teaching Boolean network dynamics on a real, biologically annotated graph.
- Generating hypotheses about which perturbations *might* affect which readouts,
  to be checked against richer models and experiment.
- Serving as the signalling-layer scaffold for a planned multi-layer
  genotype→phenotype framework.

## Out-of-scope / not validated for

- Quantitative prediction of pigmentation phenotype from genotype.
- Predicting the direction or magnitude of GWAS variant effects.
- Clinical or forensic inference of any kind.
- Any claim that a node's Boolean effect reflects its true biological
  importance (see `FINDINGS.md`).

## Key assumptions

| Assumption | Consequence |
|------------|-------------|
| ON/OFF binary node states | No dose-response, no rate limitation |
| Threshold update (activators − inhibitors) | Ties hold previous state |
| Complex-formation edges treated as activating | May overstate complex outputs |
| Synchronous update by default | Deterministic; can mask oscillations (use async to check) |
| Source nodes set by user | Network has no intrinsic baseline / resting state |
| Edge set frozen at 2015 curation | Post-2015 trafficking/regulatory biology absent |

## Inputs

- `inputs`: dict of node → 0/1 initial values (typically receptors / UV).
- `knockouts`: nodes clamped to 0.
- `forced`: nodes clamped to 1.
- `async_update`: stochastic single-node update (with optional `seed`).

## Outputs

- Final node states (attractor).
- Attractor classification: fixed point, cycle (period N), or no convergence.
- Phenotype readout: states of biological-process nodes.

## Provenance

See `data/raw/README.md`. The processed `network.json` is fully regenerable
from the two Raghunath supplementary spreadsheets via
`scripts/build_network.py`, which asserts the published 265/429 counts.
