from typing import Dict, Any
from dataclasses import dataclass, field
from copy import deepcopy


@dataclass
class ScenarioMatrix:
    years: int = 5
    market_growth: Dict[int, float] = field(default_factory=dict)
    wacc: Dict[int, float] = field(default_factory=dict)
    interest_rate: Dict[int, float] = field(default_factory=dict)
    ipca_inflation: Dict[int, float] = field(default_factory=dict)
    tax_rates: Dict[str, Dict[int, float]] = field(default_factory=dict)

    def __post_init__(self):
        self._initialize_defaults()

    def _initialize_defaults(self):
        default_market_growth = {1: 3.5, 2: 3.2, 3: 3.0, 4: 2.8, 5: 2.5}
        default_wacc = {1: 14.5, 2: 14.0, 3: 13.5, 4: 13.0, 5: 12.5}
        default_interest = {1: 13.75, 2: 12.50, 3: 11.25, 4: 10.00, 5: 9.50}
        default_ipca = {1: 4.5, 2: 4.0, 3: 3.5, 4: 3.2, 5: 3.0}
        default_tax_rates = {
            "SP": {1: 18.0, 2: 18.0, 3: 18.0, 4: 18.0, 5: 18.0},
            "RJ": {1: 20.0, 2: 20.0, 3: 20.0, 4: 20.0, 5: 20.0},
            "MG": {1: 16.0, 2: 16.0, 3: 16.0, 4: 16.0, 5: 16.0},
            "RS": {1: 17.0, 2: 17.0, 3: 17.0, 4: 17.0, 5: 17.0},
            "PR": {1: 18.0, 2: 18.0, 3: 18.0, 4: 18.0, 5: 18.0},
            "SC": {1: 17.0, 2: 17.0, 3: 17.0, 4: 17.0, 5: 17.0},
            "BA": {1: 19.0, 2: 19.0, 3: 19.0, 4: 19.0, 5: 19.0},
            "GO": {1: 17.0, 2: 17.0, 3: 17.0, 4: 17.0, 5: 17.0},
            "PE": {1: 18.0, 2: 18.0, 3: 18.0, 4: 18.0, 5: 18.0},
            "CE": {1: 18.0, 2: 18.0, 3: 18.0, 4: 18.0, 5: 18.0},
        }

        self.market_growth = default_market_growth.copy()
        self.wacc = default_wacc.copy()
        self.interest_rate = default_interest.copy()
        self.ipca_inflation = default_ipca.copy()
        self.tax_rates = deepcopy(default_tax_rates)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "market_growth": self.market_growth,
            "wacc": self.wacc,
            "interest_rate": self.interest_rate,
            "ipca_inflation": self.ipca_inflation,
            "tax_rates": self.tax_rates,
        }

    def update_from_dict(self, data: Dict[str, Any]):
        self.market_growth = data.get("market_growth", self.market_growth)
        self.wacc = data.get("wacc", self.wacc)
        self.interest_rate = data.get("interest_rate", self.interest_rate)
        self.ipca_inflation = data.get("ipca_inflation", self.ipca_inflation)
        self.tax_rates = data.get("tax_rates", self.tax_rates)

    def get_state_tax_rate(self, state: str, year: int) -> float:
        return self.tax_rates.get(state, {}).get(year, 0.0)

    def set_state_tax_rate(self, state: str, year: int, rate: float):
        if state not in self.tax_rates:
            self.tax_rates[state] = {}
        self.tax_rates[state][year] = rate


DEFAULT_SCENARIO = ScenarioMatrix()
SCENARIO_SNAPSHOTS: Dict[str, ScenarioMatrix] = {}