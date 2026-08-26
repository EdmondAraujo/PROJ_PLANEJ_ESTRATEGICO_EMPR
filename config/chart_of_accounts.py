from typing import Dict, List, Any
from dataclasses import dataclass, field
from enum import Enum


class AccountType(str, Enum):
    REVENUE = "Receita"
    DEDUCTION = "Dedução"
    OPEX = "OPEX"


@dataclass
class Account:
    code: str
    name: str
    account_type: AccountType
    parent_code: str = ""
    is_editable: bool = True
    description: str = ""


CHART_OF_ACCOUNTS: Dict[str, Account] = {
    "1.0": Account("1.0", "RECEITA BRUTA", AccountType.REVENUE, description="Receita total antes de deduções"),
    "1.1": Account("1.1", "Vendas Gasolina", AccountType.REVENUE, "1.0"),
    "1.2": Account("1.2", "Vendas Etanol", AccountType.REVENUE, "1.0"),
    "1.3": Account("1.3", "Vendas Diesel", AccountType.REVENUE, "1.0"),
    "1.4": Account("1.4", "Vendas GNV", AccountType.REVENUE, "1.0"),
    "1.5": Account("1.5", "Outras Receitas", AccountType.REVENUE, "1.0"),
    
    "2.0": Account("2.0", "DEDUÇÕES DA RECEITA", AccountType.DEDUCTION, description="Impostos e devoluções"),
    "2.1": Account("2.1", "ICMS", AccountType.DEDUCTION, "2.0"),
    "2.2": Account("2.2", "PIS/COFINS", AccountType.DEDUCTION, "2.0"),
    "2.3": Account("2.3", "Devoluções", AccountType.DEDUCTION, "2.0"),
    "2.4": Account("2.4", "Descontos Comerciais", AccountType.DEDUCTION, "2.0"),
    
    "3.0": Account("3.0", "RECEITA LÍQUIDA", AccountType.REVENUE, description="Calculado: 1.0 - 2.0"),
    
    "4.0": Account("4.0", "CUSTOS DOS PRODUTOS VENDIDOS (CPV)", AccountType.OPEX, description="Custo direto dos combustíveis"),
    "4.1": Account("4.1", "Custo Gasolina", AccountType.OPEX, "4.0"),
    "4.2": Account("4.2", "Custo Etanol", AccountType.OPEX, "4.0"),
    "4.3": Account("4.3", "Custo Diesel", AccountType.OPEX, "4.0"),
    "4.4": Account("4.4", "Custo GNV", AccountType.OPEX, "4.0"),
    
    "5.0": Account("5.0", "LUCRO BRUTO", AccountType.REVENUE, description="Calculado: 3.0 - 4.0"),
    
    "6.0": Account("6.0", "DESPESAS OPERACIONAIS (OPEX)", AccountType.OPEX),
    "6.1": Account("6.1", "Pessoal", AccountType.OPEX, "6.0"),
    "6.2": Account("6.2", "Logística e Frete", AccountType.OPEX, "6.0"),
    "6.3": Account("6.3", "Manutenção", AccountType.OPEX, "6.0"),
    "6.4": Account("6.4", "Energia e Utilidades", AccountType.OPEX, "6.0"),
    "6.5": Account("6.5", "Aluguel e Condomínio", AccountType.OPEX, "6.0"),
    "6.6": Account("6.6", "Marketing e Vendas", AccountType.OPEX, "6.0"),
    "6.7": Account("6.7", "TI e Sistemas", AccountType.OPEX, "6.0"),
    "6.8": Account("6.8", "Outras Despesas", AccountType.OPEX, "6.0"),
    
    "7.0": Account("7.0", "EBITDA", AccountType.REVENUE, description="Calculado: 5.0 - 6.0"),
    
    "8.0": Account("8.0", "DEPRECIAÇÃO E AMORTIZAÇÃO", AccountType.OPEX),
    "8.1": Account("8.1", "Depreciação Equipamentos", AccountType.OPEX, "8.0"),
    "8.2": Account("8.2", "Amortização Intangíveis", AccountType.OPEX, "8.0"),
    
    "9.0": Account("9.0", "EBIT", AccountType.REVENUE, description="Calculado: 7.0 - 8.0"),
    
    "10.0": Account("10.0", "RESULTADO FINANCEIRO", AccountType.OPEX),
    "10.1": Account("10.1", "Receitas Financeiras", AccountType.REVENUE, "10.0"),
    "10.2": Account("10.2", "Despesas Financeiras", AccountType.OPEX, "10.0"),
    
    "11.0": Account("11.0", "LAIR (Lucro Antes IR)", AccountType.REVENUE, description="Calculado: 9.0 + 10.0"),
    
    "12.0": Account("12.0", "IR/CSLL", AccountType.OPEX),
    "12.1": Account("12.1", "IRPJ", AccountType.OPEX, "12.0"),
    "12.2": Account("12.2", "CSLL", AccountType.OPEX, "12.0"),
    
    "13.0": Account("13.0", "LUCRO LÍQUIDO", AccountType.REVENUE, description="Calculado: 11.0 - 12.0"),
}


CALCULATED_ACCOUNTS = {
    "3.0": lambda data: data.get("1.0", 0) - data.get("2.0", 0),
    "5.0": lambda data: data.get("3.0", 0) - data.get("4.0", 0),
    "7.0": lambda data: data.get("5.0", 0) - data.get("6.0", 0),
    "9.0": lambda data: data.get("7.0", 0) - data.get("8.0", 0),
    "11.0": lambda data: data.get("9.0", 0) + data.get("10.0", 0),
    "13.0": lambda data: data.get("11.0", 0) - data.get("12.0", 0),
}

ACCOUNT_GROUPS = {
    "Receitas": [k for k, v in CHART_OF_ACCOUNTS.items() if v.account_type == AccountType.REVENUE and k not in CALCULATED_ACCOUNTS],
    "Deduções": [k for k, v in CHART_OF_ACCOUNTS.items() if v.account_type == AccountType.DEDUCTION],
    "OPEX": [k for k, v in CHART_OF_ACCOUNTS.items() if v.account_type == AccountType.OPEX and k not in CALCULATED_ACCOUNTS],
}


def get_account_hierarchy() -> Dict[str, List[str]]:
    hierarchy = {}
    for code, account in CHART_OF_ACCOUNTS.items():
        if account.parent_code:
            if account.parent_code not in hierarchy:
                hierarchy[account.parent_code] = []
            hierarchy[account.parent_code].append(code)
    return hierarchy


def calculate_derived_accounts(data: Dict[str, float]) -> Dict[str, float]:
    result = data.copy()
    for code, formula in CALCULATED_ACCOUNTS.items():
        result[code] = formula(result)
    return result


def get_editable_accounts() -> Dict[str, Account]:
    return {k: v for k, v in CHART_OF_ACCOUNTS.items() if v.is_editable and k not in CALCULATED_ACCOUNTS}