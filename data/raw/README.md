# Raw data — provenance

These files are the supplementary data of:

> Raghunath A, Sambarey A, Sharma N, Mahadevan U, Chandra N.
> *A molecular systems approach to modelling human skin pigmentation:
> identifying underlying pathways and critical components.*
> BMC Research Notes. 2015;8:170. doi:10.1186/s13104-015-1128-6

The article is open access and the supplementary files are distributed under
the [Creative Commons Attribution 4.0 license](https://creativecommons.org/licenses/by/4.0/).
They are bundled here unmodified for reproducibility.

| File | Original name | Contents |
|------|---------------|----------|
| `13104_2015_1128_MOESM1_ESM.xlsx` | Additional file 1 | Directed interaction network: 265 nodes, 429 edges, with the **interaction type** of each edge and a **literature reference** per edge. |
| `13104_2015_1128_MOESM2_ESM.xlsx` | Additional file 2 | Node-level network properties (degree, betweenness, closeness, etc.). |

`scripts/build_network.py` reconciles these two files into
`data/processed/network.json`. The two sources describe the same network; file 1
supplies edge types and references, file 2 supplies node centrality metrics.

## Interaction-type → Boolean sign mapping

The 24 distinct interaction verbs in file 1 are collapsed into three Boolean
classes by `build_network.py`:

- **activate** (366 edges): activates, induces, increases expression/level,
  catalysis, regulates, etc.
- **inhibit** (40 edges): inhibits, decreases, induces complex dissociation,
  dissociates to.
- **complex** (23 edges): forms complex, associates, binds — treated as
  activating for Boolean purposes.

The exact mapping is defined in `scripts/build_network.py`
(`ACTIVATING`, `INHIBITING`, `COMPLEX` sets). If you disagree with any
assignment, edit those sets and rerun the build.
