from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from copy import deepcopy

from ..config.scenarios import ScenarioMatrix, DEFAULT_SCENARIO
from ..config.chart_of_accounts import CHART_OF_ACCOUNTS, CALCULATED_ACCOUNTS, calculate_derived_accounts


@dataclass
class MonthlyData:
    months: Dict[int, Dict[str, float]] = field(default_factory=dict)
    
    def get_month(self, month: int) -> Dict[str, float]:
        return self.months.get(month, {})
    
    def set_month(self, month: int, data: Dict[str, float]):
        self.months[month] = calculate_derived_accounts(data)
    
    def get_ytd(self, up_to_month: int) -> Dict[str, float]:
        result = {}
        for m in range(1, up_to_month + 1):
            month_data = self.months.get(m, {})
            for k, v in month_data.items():
                result[k] = result.get(k, 0) + v
        return calculate_derived_accounts(result)
    
    def get_full_year(self) -> Dict[str, float]:
        return self.get_ytd(12)
    
    def to_dataframe(self):
        import pandas as pd
        rows = []
        for month in range(1, 13):
            row = {"Mês": month}
            row.update(self.months.get(month, {}))
            rows.append(row)
        return pd.DataFrame(rows)


@dataclass
class ProfitCenterData:
    state: str
    year1: MonthlyData = field(default_factory=MonthlyData)
    projections: Dict[int, Dict[str, float]] = field(default_factory=dict)
    
    def get_year1_closing(self) -> Dict[str, float]:
        return self.year1.get_full_year()


class ProjectionEngine:
    def __init__(self, scenario: ScenarioMatrix = None):
        self.scenario = scenario or DEFAULT_SCENARIO
    
    def project_years_2_to_5(
        self, 
        year1_closing: Dict[str, float],
        state: str,
        custom_growth_rates: Dict[int, float] = None,
        custom_inflation_rates: Dict[int, float] = None,
    ) -> Dict[int, Dict[str, float]]:
        
        projections = {}
        base_year = deepcopy(year1_closing)
        
        for year in range(2, 6):
            market_growth = custom_growth_rates.get(year, self.scenario.market_growth.get(year, 0)) / 100
            ipca = custom_inflation_rates.get(year, self.scenario.ipca_inflation.get(year, 0)) / 100
            tax_rate = self.scenario.get_state_tax_rate(state, year) / 100
            
            projected = {}
            
            for code, account in CHART_OF_ACCOUNTS.items():
                base_value = base_year.get(code, 0)
                
                if code in CALCULATED_ACCOUNTS:
                    continue
                
                if account.account_type.value == "Receita":
                    projected[code] = base_value * (1 + market_growth)
                elif account.account_type.value == "Dedução":
                    if "ICMS" in account.name:
                        projected[code] = base_value * (1 + market_growth) * (1 + tax_rate) / (1 + self.scenario.get_state_tax_rate(state, 1) / 100)
                    else:
                        projected[code] = base_value * (1 + market_growth)
                elif account.account_type.value == "OPEX":
                    if "Pessoal" in account.name:
                        projected[code] = base_value * (1 + ipca * 0.8)
                    elif "Logística" in account.name or "Frete" in account.name:
                        projected[code] = base_value * (1 + ipca * 1.1)
                    elif "Energia" in account.name:
                        projected[code] = base_value * (1 + ipca * 1.2)
                    else:
                        projected[code] = base_value * (1 + ipca)
                else:
                    projected[code] = base_value * (1 + ipca)
            
            projected = calculate_derived_accounts(projected)
            projections[year] = projected
            base_year = projected
        
        return projections
    
    def project_with_custom_assumptions(
        self,
        year1_closing: Dict[str, float],
        state: str,
        assumptions: Dict[int, Dict[str, float]]
    ) -> Dict[int, Dict[str, float]]:
        
        projections = {}
        base_year = deepcopy(year1_closing)
        
        for year in range(2, 6):
            year_assumptions = assumptions.get(year, {})
            market_growth = year_assumptions.get("market_growth", self.scenario.market_growth.get(year, 0)) / 100
            ipca = year_assumptions.get("ipca", self.scenario.ipca_inflation.get(year, 0)) / 100
            tax_rate = year_assumptions.get("tax_rate", self.scenario.get_state_tax_rate(state, year)) / 100
            
            projected = {}
            
            for code, account in CHART_OF_ACCOUNTS.items():
                base_value = base_year.get(code, 0)
                
                if code in CALCULATED_ACCOUNTS:
                    continue
                
                override_value = year_assumptions.get(f"override_{code}")
                if override_value is not None:
                    projected[code] = override_value
                    continue
                
                if account.account_type.value == "Receita":
                    projected[code] = base_value * (1 + market_growth)
                elif account.account_type.value == "Dedução":
                    if "ICMS" in account.name:
                        prev_tax = year_assumptions.get("tax_rate", self.scenario.get_state_tax_rate(state, year - 1)) / 100
                        projected[code] = base_value * (1 + market_growth) * (1 + tax_rate) / (1 + prev_tax)
                    else:
                        projected[code] = base_value * (1 + market_growth)
                elif account.account_type.value == "OPEX":
                    elasticity = year_assumptions.get(f"elasticity_{code}", 1.0)
                    projected[code] = base_value * (1 + ipca * elasticity)
                else:
                    projected[code] = base_value * (1 + ipca)
            
            projected = calculate_derived_accounts(projected)
            projections[year] = projected
            base_year = projected
        
        return projections


def consolidate_profit_centers(centers: Dict[str, ProfitCenterData]) -> Dict[int, Dict[str, float]]:
    consolidated = {}
    
    for year in range(1, 6):
        year_data = {}
        for state, center in centers.items():
            if year == 1:
                data = center.get_year1_closing()
            else:
                data = center.projections.get(year, {})
            
            for k, v in data.items():
                year_data[k] = year_data.get(k, 0) + v
        
        consolidated[year] = calculate_derived_accounts(year_data)
    
    return consolidated