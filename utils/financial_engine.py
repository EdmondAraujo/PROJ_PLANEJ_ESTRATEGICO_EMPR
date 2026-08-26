from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from copy import deepcopy
import pandas as pd

from ..config.scenarios import ScenarioMatrix, DEFAULT_SCENARIO
from ..config.chart_of_accounts import CHART_OF_ACCOUNTS, calculate_derived_accounts
from ..config.capex import CapexPlan, Asset, AssetClass, DEFAULT_USEFUL_LIVES, DEFAULT_RESIDUAL_VALUES
from .projection import ProfitCenterData, consolidate_profit_centers


@dataclass
class WorkingCapitalAssumptions:
    days_receivables: float = 15.0
    days_inventory: float = 20.0
    days_payables: float = 30.0
    days_payroll: float = 5.0
    days_taxes: float = 10.0
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "days_receivables": self.days_receivables,
            "days_inventory": self.days_inventory,
            "days_payables": self.days_payables,
            "days_payroll": self.days_payroll,
            "days_taxes": self.days_taxes,
        }


@dataclass
class DebtAssumptions:
    interest_rate: float = 0.13
    principal_payment_pct: float = 0.20
    new_debt_ratio: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "interest_rate": self.interest_rate,
            "principal_payment_pct": self.principal_payment_pct,
            "new_debt_ratio": self.new_debt_ratio,
        }


@dataclass
class FinancialStatements:
    income_statement: Dict[int, Dict[str, float]] = field(default_factory=dict)
    balance_sheet: Dict[int, Dict[str, float]] = field(default_factory=dict)
    cash_flow: Dict[int, Dict[str, float]] = field(default_factory=dict)
    validation_errors: List[str] = field(default_factory=list)
    
    def is_valid(self) -> bool:
        return len(self.validation_errors) == 0


class FinancialEngine:
    def __init__(
        self,
        scenario: ScenarioMatrix = None,
        wc_assumptions: WorkingCapitalAssumptions = None,
        debt_assumptions: DebtAssumptions = None,
    ):
        self.scenario = scenario or DEFAULT_SCENARIO
        self.wc_assumptions = wc_assumptions or WorkingCapitalAssumptions()
        self.debt_assumptions = debt_assumptions or DebtAssumptions()
    
    def build_income_statement(
        self, 
        profit_centers: Dict[str, ProfitCenterData],
        capex_plan: CapexPlan,
    ) -> Dict[int, Dict[str, float]]:
        
        consolidated = consolidate_profit_centers(profit_centers)
        is_data = {}
        
        for year in range(1, 6):
            data = consolidated.get(year, {})
            depreciation = capex_plan.get_yearly_depreciation(year)
            
            is_data[year] = {
                "receita_bruta": data.get("1.0", 0),
                "deducoes": data.get("2.0", 0),
                "receita_liquida": data.get("3.0", 0),
                "cpv": data.get("4.0", 0),
                "lucro_bruto": data.get("5.0", 0),
                "opex": data.get("6.0", 0),
                "ebitda": data.get("7.0", 0),
                "depreciacao": depreciation,
                "ebit": data.get("7.0", 0) - depreciation,
                "resultado_financeiro": data.get("10.0", 0),
                "lair": data.get("7.0", 0) - depreciation + data.get("10.0", 0),
                "ir_csll": data.get("12.0", 0),
                "lucro_liquido": data.get("13.0", 0) - depreciation + data.get("10.0", 0),
            }
            
            ebit = is_data[year]["ebit"]
            tax_rate = 0.34
            is_data[year]["nopat"] = ebit * (1 - tax_rate)
        
        return is_data
    
    def build_balance_sheet(
        self,
        profit_centers: Dict[str, ProfitCenterData],
        capex_plan: CapexPlan,
        income_statement: Dict[int, Dict[str, float]],
        initial_balance: Dict[str, float] = None,
    ) -> Dict[int, Dict[str, float]]:
        
        if initial_balance is None:
            initial_balance = self._get_default_initial_balance()
        
        bs_data = {}
        prev_bs = initial_balance.copy()
        
        for year in range(1, 6):
            is_data = income_statement.get(year, {})
            consolidated = consolidate_profit_centers(profit_centers)
            year_data = consolidated.get(year, {})
            
            revenue = is_data.get("receita_liquida", 0)
            cogs = is_data.get("cpv", 0)
            opex = is_data.get("opex", 0) - is_data.get("depreciacao", 0)
            
            receivables = (revenue / 365) * self.wc_assumptions.days_receivables
            inventory = (cogs / 365) * self.wc_assumptions.days_inventory
            payables = ((cogs + opex) / 365) * self.wc_assumptions.days_payables
            
            capex_year = capex_plan.get_yearly_capex(year)
            depreciation = capex_plan.get_yearly_depreciation(year)
            
            gross_ppe = prev_bs.get("ativo_imobilizado_bruto", 0) + capex_year
            accumulated_dep = prev_bs.get("depreciacao_acumulada", 0) + depreciation
            net_ppe = gross_ppe - accumulated_dep
            
            interest_expense = prev_bs.get("divida_liquida", 0) * self.debt_assumptions.interest_rate
            principal_payment = prev_bs.get("divida_liquida", 0) * self.debt_assumptions.principal_payment_pct
            new_debt = max(0, capex_year - is_data.get("lucro_liquido", 0)) * self.debt_assumptions.new_debt_ratio
            
            cash = max(0, prev_bs.get("caixa", 0) + is_data.get("lucro_liquido", 0) + depreciation - capex_year - principal_payment + new_debt)
            
            dividends = is_data.get("lucro_liquido", 0) * 0.25
            retained_earnings = prev_bs.get("lucros_acumulados", 0) + is_data.get("lucro_liquido", 0) - dividends
            
            debt = prev_bs.get("divida_liquida", 0) - principal_payment + new_debt
            
            current_assets = cash + receivables + inventory
            current_liabilities = payables
            
            total_assets = current_assets + net_ppe
            total_liabilities = current_liabilities + debt
            equity = prev_bs.get("capital_social", 0) + retained_earnings
            total_liabilities_equity = total_liabilities + equity
            
            bs_data[year] = {
                "caixa": cash,
                "contas_receber": receivables,
                "estoques": inventory,
                "ativo_circulante": current_assets,
                "ativo_imobilizado_bruto": gross_ppe,
                "depreciacao_acumulada": accumulated_dep,
                "ativo_imobilizado_liquido": net_ppe,
                "ativo_total": total_assets,
                
                "fornecedores": payables,
                "passivo_circulante": current_liabilities,
                "divida_liquida": debt,
                "passivo_nao_circulante": debt,
                "passivo_total": total_liabilities,
                
                "capital_social": prev_bs.get("capital_social", 0),
                "lucros_acumulados": retained_earnings,
                "patrimonio_liquido": equity,
                "passivo_pl_total": total_liabilities_equity,
                
                "dividendos": dividends,
            }
            
            prev_bs = bs_data[year].copy()
        
        return bs_data
    
    def build_cash_flow(
        self,
        income_statement: Dict[int, Dict[str, float]],
        balance_sheet: Dict[int, Dict[str, float]],
    ) -> Dict[int, Dict[str, float]]:
        
        cf_data = {}
        
        for year in range(1, 6):
            is_data = income_statement.get(year, {})
            bs_curr = balance_sheet.get(year, {})
            bs_prev = balance_sheet.get(year - 1, {}) if year > 1 else self._get_default_initial_balance()
            
            lucro_liquido = is_data.get("lucro_liquido", 0)
            depreciacao = is_data.get("depreciacao", 0)
            
            delta_receivables = bs_curr.get("contas_receber", 0) - bs_prev.get("contas_receber", 0)
            delta_inventory = bs_curr.get("estoques", 0) - bs_prev.get("estoques", 0)
            delta_payables = bs_curr.get("fornecedores", 0) - bs_prev.get("fornecedores", 0)
            
            cfo = lucro_liquido + depreciacao - delta_receivables - delta_inventory + delta_payables
            
            capex = bs_curr.get("ativo_imobilizado_bruto", 0) - bs_prev.get("ativo_imobilizado_bruto", 0)
            cfi = -capex
            
            delta_debt = bs_curr.get("divida_liquida", 0) - bs_prev.get("divida_liquida", 0)
            dividends = bs_curr.get("dividendos", 0)
            cff = delta_debt - dividends
            
            net_cash_flow = cfo + cfi + cff
            cash_end = bs_curr.get("caixa", 0)
            cash_begin = bs_prev.get("caixa", 0)
            
            cf_data[year] = {
                "lucro_liquido": lucro_liquido,
                "depreciacao_amortizacao": depreciacao,
                "variacao_contas_receber": -delta_receivables,
                "variacao_estoques": -delta_inventory,
                "variacao_fornecedores": delta_payables,
                "caixa_operacional": cfo,
                "capex": cfi,
                "caixa_investimento": cfi,
                "variacao_divida": delta_debt,
                "dividendos_pagos": -dividends,
                "caixa_financiamento": cff,
                "variacao_caixa": net_cash_flow,
                "caixa_inicial": cash_begin,
                "caixa_final": cash_end,
            }
        
        return cf_data
    
    def validate_balance_sheet(self, balance_sheet: Dict[int, Dict[str, float]]) -> List[str]:
        errors = []
        tolerance = 1.0
        
        for year in range(1, 6):
            bs = balance_sheet.get(year, {})
            assets = bs.get("ativo_total", 0)
            liabilities_equity = bs.get("passivo_pl_total", 0)
            diff = assets - liabilities_equity
            
            if abs(diff) > tolerance:
                errors.append(
                    f"Ano {year}: Balanço não fecha! "
                    f"Ativo Total = {assets:,.2f} | Passivo + PL = {liabilities_equity:,.2f} | "
                    f"Diferença = {diff:,.2f}"
                )
        
        return errors
    
    def run_full_projection(
        self,
        profit_centers: Dict[str, ProfitCenterData],
        capex_plan: CapexPlan,
        initial_balance: Dict[str, float] = None,
    ) -> FinancialStatements:
        
        statements = FinancialStatements()
        
        statements.income_statement = self.build_income_statement(profit_centers, capex_plan)
        statements.balance_sheet = self.build_balance_sheet(
            profit_centers, capex_plan, statements.income_statement, initial_balance
        )
        statements.cash_flow = self.build_cash_flow(
            statements.income_statement, statements.balance_sheet
        )
        
        statements.validation_errors = self.validate_balance_sheet(statements.balance_sheet)
        
        return statements
    
    def _get_default_initial_balance(self) -> Dict[str, float]:
        return {
            "caixa": 10_000_000,
            "contas_receber": 5_000_000,
            "estoques": 8_000_000,
            "ativo_imobilizado_bruto": 50_000_000,
            "depreciacao_acumulada": 20_000_000,
            "capital_social": 30_000_000,
            "lucros_acumulados": 15_000_000,
            "fornecedores": 6_000_000,
            "divida_liquida": 12_000_000,
        }


def create_default_capex_plan() -> CapexPlan:
    plan = CapexPlan()
    
    plan.add_asset(Asset(
        code="CAPEX_001",
        name="Expansão Postos SP",
        asset_class=AssetClass.BUILDINGS,
        acquisition_year=1,
        acquisition_cost=15_000_000,
        useful_life_years=DEFAULT_USEFUL_LIVES[AssetClass.BUILDINGS],
        residual_value_pct=DEFAULT_RESIDUAL_VALUES[AssetClass.BUILDINGS],
    ))
    
    plan.add_asset(Asset(
        code="CAPEX_002",
        name="Novos Tanques RJ",
        asset_class=AssetClass.EQUIPMENT,
        acquisition_year=1,
        acquisition_cost=8_000_000,
        useful_life_years=DEFAULT_USEFUL_LIVES[AssetClass.EQUIPMENT],
        residual_value_pct=DEFAULT_RESIDUAL_VALUES[AssetClass.EQUIPMENT],
    ))
    
    plan.add_asset(Asset(
        code="CAPEX_003",
        name="Frota Própria MG",
        asset_class=AssetClass.VEHICLES,
        acquisition_year=2,
        acquisition_cost=5_000_000,
        useful_life_years=DEFAULT_USEFUL_LIVES[AssetClass.VEHICLES],
        residual_value_pct=DEFAULT_RESIDUAL_VALUES[AssetClass.VEHICLES],
    ))
    
    plan.add_asset(Asset(
        code="CAPEX_004",
        name="Sistema ERP",
        asset_class=AssetClass.IT,
        acquisition_year=2,
        acquisition_cost=3_000_000,
        useful_life_years=DEFAULT_USEFUL_LIVES[AssetClass.IT],
        residual_value_pct=DEFAULT_RESIDUAL_VALUES[AssetClass.IT],
    ))
    
    plan.add_asset(Asset(
        code="CAPEX_005",
        name="Expansão Rede RS",
        asset_class=AssetClass.BUILDINGS,
        acquisition_year=3,
        acquisition_cost=12_000_000,
        useful_life_years=DEFAULT_USEFUL_LIVES[AssetClass.BUILDINGS],
        residual_value_pct=DEFAULT_RESIDUAL_VALUES[AssetClass.BUILDINGS],
    ))
    
    return plan