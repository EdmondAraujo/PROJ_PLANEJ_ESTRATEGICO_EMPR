from typing import Dict, Any, Optional, List
from datetime import datetime
from copy import deepcopy
from ..config.scenarios import ScenarioMatrix, SCENARIO_SNAPSHOTS, DEFAULT_SCENARIO


class CycleLockManager:
    def __init__(self):
        self.snapshots: Dict[str, ScenarioMatrix] = {}
        self.current_cycle: Optional[int] = None
        self.lock_history: List[Dict[str, Any]] = []

    def create_snapshot(self, cycle_name: str, scenario: ScenarioMatrix = None) -> ScenarioMatrix:
        if scenario is None:
            scenario = DEFAULT_SCENARIO
        snapshot = deepcopy(scenario)
        self.snapshots[cycle_name] = snapshot
        SCENARIO_SNAPSHOTS[cycle_name] = snapshot
        
        self.lock_history.append({
            "cycle_name": cycle_name,
            "timestamp": datetime.now().isoformat(),
            "action": "snapshot_created",
            "data_summary": self._get_data_summary(snapshot),
        })
        return snapshot

    def restore_snapshot(self, cycle_name: str) -> Optional[ScenarioMatrix]:
        if cycle_name in self.snapshots:
            restored = deepcopy(self.snapshots[cycle_name])
            self.lock_history.append({
                "cycle_name": cycle_name,
                "timestamp": datetime.now().isoformat(),
                "action": "snapshot_restored",
                "data_summary": self._get_data_summary(restored),
            })
            return restored
        return None

    def list_snapshots(self) -> List[str]:
        return list(self.snapshots.keys())

    def delete_snapshot(self, cycle_name: str) -> bool:
        if cycle_name in self.snapshots:
            del self.snapshots[cycle_name]
            if cycle_name in SCENARIO_SNAPSHOTS:
                del SCENARIO_SNAPSHOTS[cycle_name]
            return True
        return False

    def get_lock_history(self) -> List[Dict[str, Any]]:
        return self.lock_history.copy()

    def _get_data_summary(self, scenario: ScenarioMatrix) -> Dict[str, Any]:
        return {
            "market_growth_avg": sum(scenario.market_growth.values()) / len(scenario.market_growth) if scenario.market_growth else 0,
            "wacc_avg": sum(scenario.wacc.values()) / len(scenario.wacc) if scenario.wacc else 0,
            "interest_rate_avg": sum(scenario.interest_rate.values()) / len(scenario.interest_rate) if scenario.interest_rate else 0,
            "ipca_avg": sum(scenario.ipca_inflation.values()) / len(scenario.ipca_inflation) if scenario.ipca_inflation else 0,
            "states_count": len(scenario.tax_rates),
        }

    def reset_assumptions(self, scenario: ScenarioMatrix = None) -> ScenarioMatrix:
        if scenario is None:
            scenario = DEFAULT_SCENARIO
        scenario._initialize_defaults()
        self.lock_history.append({
            "cycle_name": "reset",
            "timestamp": datetime.now().isoformat(),
            "action": "assumptions_reset",
            "data_summary": self._get_data_summary(scenario),
        })
        return scenario

    def lock_annual_cycle(self, year: int, scenario: ScenarioMatrix = None) -> Dict[str, Any]:
        cycle_name = f"Ciclo_Anual_Ano_{year}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        snapshot = self.create_snapshot(cycle_name, scenario)
        self.current_cycle = year
        return {
            "cycle_name": cycle_name,
            "year": year,
            "locked": True,
            "snapshot": snapshot.to_dict(),
        }


CYCLE_LOCK_MANAGER = CycleLockManager()