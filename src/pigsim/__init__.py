"""
pigsim — a sign-aware Boolean simulator for the Raghunath et al. (2015)
UV-mediated skin-pigmentation signalling network.

Public API:
    from pigsim import BooleanNetwork
    net = BooleanNetwork.from_json("data/processed/network.json")
    result = net.simulate(inputs={"UVB": 1}, knockouts={"TYR_melan"})
    print(result.phenotypes())
"""
from .network import BooleanNetwork, SimulationResult

__all__ = ["BooleanNetwork", "SimulationResult"]
__version__ = "0.1.0"
