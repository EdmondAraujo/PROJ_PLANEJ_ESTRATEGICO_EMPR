import streamlit as st
import pandas as pd
from typing import Dict, Any, List
from ..config.chart_of_accounts import (
    CHART_OF_ACCOUNTS, 
    CALCULATED_ACCOUNTS, 
    ACCOUNT_GROUPS,
    get_editable_accounts,
    calculate_derived_accounts,
)
from ..config.scenarios import DEFAULT_SCENARIO
from ..utils.projection import MonthlyData, ProfitCenterData, ProjectionEngine


def render_profit_center_input(profit_centers: Dict[str, ProfitCenterData]) -> Dict[str, ProfitCenterData]:
    st.header("📍 Input Descentralizado - Centros de Lucro por UF")
    
    states = list(DEFAULT_SCENARIO.tax_rates.keys())
    
    tab_states = st.tabs([f"📊 {s}" for s in states] + ["📈 Consolidador"])
    
    for idx, state in enumerate(states):
        with tab_states[idx]:
            render_state_input(state, profit_centers)
    
    with tab_states[-1]:
        render_consolidated_view(profit_centers)
    
    return profit_centers


def render_state_input(state: str, profit_centers: Dict[str, ProfitCenterData]):
    if state not in profit_centers:
        profit_centers[state] = ProfitCenterData(state=state)
    
    center = profit_centers[state]
    
    st.subheader(f"Centro de Lucro - {state}")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("#### Ano 1 - Lógica Híbrida (Realizado + Projeção)")
        
        realized_month = st.number_input(
            "Mês de Realizado (até qual mês tem dados reais)",
            min_value=0, max_value=12, value=6,
            key=f"realized_month_{state}",
            help="Meses 1 a N = Realizado | Meses N+1 a 12 = Planejado"
        )
        
        st.caption(f"📅 Meses 1-{realized_month}: Realizado | Meses {realized_month+1}-12: Planejado")
    
    with col2:
        if st.button(f"📥 Carregar Template {state}", key=f"load_template_{state}"):
            load_sample_data(center, state, realized_month)
            st.success("Dados de exemplo carregados!")
            st.rerun()
        
        if st.button(f"🔄 Projetar Anos 2-5", key=f"project_{state}", type="primary"):
            project_future_years(center, state)
            st.success("Projeção Anos 2-5 gerada!")
            st.rerun()
    
    st.divider()
    
    editable_accounts = get_editable_accounts()
    
    for group_name, account_codes in ACCOUNT_GROUPS.items():
        with st.expander(f"{group_name}", expanded=(group_name == "Receitas")):
            render_account_group(state, center, account_codes, realized_month)
    
    st.divider()
    
    st.markdown("#### Resumo Ano 1 (Fechamento)")
    year1_closing = center.get_year1_closing()
    display_account_summary(year1_closing)
    
    if center.projections:
        st.markdown("#### Projeções Anos 2-5")
        for year in range(2, 6):
            if year in center.projections:
                with st.expander(f"Ano {year}"):
                    display_account_summary(center.projections[year])


def render_account_group(state: str, center: ProfitCenterData, account_codes: List[str], realized_month: int):
    months_data = []
    
    for month in range(1, 13):
        month_data = center.year1.get_month(month)
        row = {"Mês": month}
        for code in account_codes:
            account = CHART_OF_ACCOUNTS[code]
            is_realized = month <= realized_month
            key = f"{state}_{code}_m{month}"
            
            if is_realized:
                row[code] = st.number_input(
                    f"{account.name} (M{month})",
                    value=month_data.get(code, 0.0),
                    step=1000.0,
                    format="%.2f",
                    key=key,
                    help=f"Realizado - {account.description}",
                )
            else:
                row[code] = st.number_input(
                    f"{account.name} (M{month})",
                    value=month_data.get(code, 0.0),
                    step=1000.0,
                    format="%.2f",
                    key=key,
                    help=f"Planejado - {account.description}",
                )
        months_data.append(row)
    
    for row in months_data:
        month = row.pop("Mês")
        center.year1.set_month(month, row)
    
    df = pd.DataFrame(months_data)
    df = df.set_index("Mês")
    st.dataframe(df, use_container_width=True)


def display_account_summary(data: Dict[str, float]):
    summary_rows = []
    for code in ["1.0", "2.0", "3.0", "4.0", "5.0", "6.0", "7.0", "8.0", "9.0", "10.0", "11.0", "12.0", "13.0"]:
        if code in data:
            account = CHART_OF_ACCOUNTS[code]
            summary_rows.append({
                "Conta": f"{code} - {account.name}",
                "Valor": data[code],
                "Tipo": "Calculado" if code in CALCULATED_ACCOUNTS else "Input"
            })
    
    df = pd.DataFrame(summary_rows)
    st.dataframe(df, use_container_width=True, hide_index=True)


def project_future_years(center: ProfitCenterData, state: str):
    engine = ProjectionEngine(DEFAULT_SCENARIO)
    year1_closing = center.get_year1_closing()
    center.projections = engine.project_years_2_to_5(year1_closing, state)


def load_sample_data(center: ProfitCenterData, state: str, realized_month: int):
    base_multiplier = {"SP": 1.0, "RJ": 0.7, "MG": 0.6, "RS": 0.5, "PR": 0.4, "SC": 0.3, "BA": 0.4, "GO": 0.3, "PE": 0.3, "CE": 0.25}.get(state, 0.3)
    
    for month in range(1, 13):
        is_realized = month <= realized_month
        factor = 1.0 if is_realized else 1.05
        
        data = {
            "1.1": 15_000_000 * base_multiplier * factor,
            "1.2": 8_000_000 * base_multiplier * factor,
            "1.3": 25_000_000 * base_multiplier * factor,
            "1.4": 2_000_000 * base_multiplier * factor,
            "1.5": 500_000 * base_multiplier * factor,
            "2.1": 0,
            "2.2": 1_800_000 * base_multiplier * factor,
            "2.3": 100_000 * base_multiplier * factor,
            "2.4": 200_000 * base_multiplier * factor,
            "4.1": 12_000_000 * base_multiplier * factor,
            "4.2": 6_500_000 * base_multiplier * factor,
            "4.3": 20_000_000 * base_multiplier * factor,
            "4.4": 1_500_000 * base_multiplier * factor,
            "6.1": 800_000 * base_multiplier * factor,
            "6.2": 1_200_000 * base_multiplier * factor,
            "6.3": 300_000 * base_multiplier * factor,
            "6.4": 200_000 * base_multiplier * factor,
            "6.5": 150_000 * base_multiplier * factor,
            "6.6": 400_000 * base_multiplier * factor,
            "6.7": 250_000 * base_multiplier * factor,
            "6.8": 150_000 * base_multiplier * factor,
            "8.1": 400_000 * base_multiplier * factor,
            "8.2": 100_000 * base_multiplier * factor,
            "10.1": 200_000 * base_multiplier * factor,
            "10.2": 600_000 * base_multiplier * factor,
            "12.1": 0,
            "12.2": 0,
        }
        
        if month > realized_month:
            data["2.1"] = data["1.0"] * 0.18 if "1.0" in data else 0
            data["12.1"] = data.get("11.0", 0) * 0.25
            data["12.2"] = data.get("11.0", 0) * 0.09
        
        center.year1.set_month(month, data)


def render_consolidated_view(profit_centers: Dict[str, ProfitCenterData]):
    from ..utils.projection import consolidate_profit_centers
    
    st.subheader("Visão Consolidada - Todos os Estados")
    
    if not profit_centers:
        st.info("Nenhum centro de lucro configurado.")
        return
    
    consolidated = consolidate_profit_centers(profit_centers)
    
    years = list(range(1, 6))
    summary_data = []
    
    for year in years:
        data = consolidated.get(year, {})
        summary_data.append({
            "Ano": f"Ano {year}",
            "Receita Bruta": data.get("1.0", 0),
            "Deduções": data.get("2.0", 0),
            "Receita Líquida": data.get("3.0", 0),
            "CPV": data.get("4.0", 0),
            "Lucro Bruto": data.get("5.0", 0),
            "OPEX": data.get("6.0", 0),
            "EBITDA": data.get("7.0", 0),
            "Depreciação": data.get("8.0", 0),
            "EBIT": data.get("9.0", 0),
            "Resultado Financeiro": data.get("10.0", 0),
            "LAIR": data.get("11.0", 0),
            "IR/CSLL": data.get("12.0", 0),
            "Lucro Líquido": data.get("13.0", 0),
        })
    
    df = pd.DataFrame(summary_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    st.divider()
    
    st.markdown("#### Margens Consolidadas (%)")
    margins = []
    for year in years:
        data = consolidated.get(year, {})
        rev = data.get("3.0", 1)
        margins.append({
            "Ano": f"Ano {year}",
            "Margem Bruta": (data.get("5.0", 0) / rev * 100) if rev else 0,
            "Margem EBITDA": (data.get("7.0", 0) / rev * 100) if rev else 0,
            "Margem EBIT": (data.get("9.0", 0) / rev * 100) if rev else 0,
            "Margem Líquida": (data.get("13.0", 0) / rev * 100) if rev else 0,
        })
    
    df_margins = pd.DataFrame(margins)
    st.dataframe(df_margins, use_container_width=True, hide_index=True)