from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from copy import deepcopy


class AssetClass(str, Enum):
    EQUIPMENT = "Equipamentos"
    BUILDINGS = "Edifícios e Construções"
    VEHICLES = "Veículos"
    FURNITURE = "Móveis e Utensílios"
    IT = "Tecnologia da Informação"
    INTANGIBLE = "Intangíveis"
    LEASEHOLD = "Benfeitorias em Imóveis de Terceiros"
    OTHER = "Outros"


@dataclass
class Asset:
    code: str
    name: str
    asset_class: AssetClass
    acquisition_year: int
    acquisition_cost: float
    useful_life_years: int
    residual_value_pct: float = 0.0
    depreciation_method: str = "linear"
    
    @property
    def annual_depreciation(self) -> float:
        depreciable_base = self.acquisition_cost * (1 - self.residual_value_pct)
        return depreciable_base / self.useful_life_years if self.useful_life_years > 0 else 0
    
    def get_accumulated_depreciation(self, year: int) -> float:
        years_depreciated = year - self.acquisition_year + 1
        years_depreciated = max(0, min(years_depreciated, self.useful_life_years))
        return self.annual_depreciation * years_depreciated
    
    def get_net_book_value(self, year: int) -> float:
        accumulated = self.get_accumulated_depreciation(year)
        return max(self.acquisition_cost - accumulated, self.acquisition_cost * self.residual_value_pct)


@dataclass
class CapexPlan:
    assets: List[Asset] = field(default_factory=list)
    
    def add_asset(self, asset: Asset):
        self.assets.append(asset)
    
    def get_yearly_capex(self, year: int) -> float:
        return sum(a.acquisition_cost for a in self.assets if a.acquisition_year == year)
    
    def get_yearly_depreciation(self, year: int) -> float:
        return sum(a.annual_depreciation for a in self.assets if a.acquisition_year <= year)
    
    def get_net_ppe(self, year: int) -> float:
        return sum(a.get_net_book_value(year) for a in self.assets if a.acquisition_year <= year)
    
    def get_gross_ppe(self, year: int) -> float:
        return sum(a.acquisition_cost for a in self.assets if a.acquisition_year <= year)
    
    def get_accumulated_depreciation(self, year: int) -> float:
        return sum(a.get_accumulated_depreciation(year) for a in self.assets if a.acquisition_year <= year)


DEFAULT_USEFUL_LIVES = {
    AssetClass.EQUIPMENT: 10,
    AssetClass.BUILDINGS: 25,
    AssetClass.VEHICLES: 5,
    AssetClass.FURNITURE: 10,
    AssetClass.IT: 5,
    AssetClass.INTANGIBLE: 10,
    AssetClass.LEASEHOLD: 10,
    AssetClass.OTHER: 10,
}

DEFAULT_RESIDUAL_VALUES = {
    AssetClass.EQUIPMENT: 0.10,
    AssetClass.BUILDINGS: 0.05,
    AssetClass.VEHICLES: 0.15,
    AssetClass.FURNITURE: 0.05,
    AssetClass.IT: 0.05,
    AssetClass.INTANGIBLE: 0.00,
    AssetClass.LEASEHOLD: 0.00,
    AssetClass.OTHER: 0.10,
}