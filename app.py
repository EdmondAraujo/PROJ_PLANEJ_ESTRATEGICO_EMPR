import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from components.sidebar import render_sidebar, apply_global_conversion
from components.profit_centers import render_profit_center_input
from components.financial_statements import render_financial_statements
from components.dashboard_main import render_executive_dashboard
from config.scenarios import DEFAULT_SCENARIO, ScenarioMatrix
from utils.conversions import Currency, Scale, format_value
from utils.projection import ProfitCenterData


def init_session_state():
    if "profit_centers" not in st.session_state:
        st.session_state.profit_centers = {}
        for state in DEFAULT_SCENARIO.tax_rates.keys():
            st.session_state.profit_centers[state] = ProfitCenterData(state=state)


def main():
    init_session_state()
    
    globals_config = render_sidebar()
    
    currency: Currency = globals_config["currency"]
    scale: Scale = globals_config["scale"]
    scenario_data = globals_config["scenario"]
    
    converted_data = apply_global_conversion(scenario_data, currency, scale)
    
    st.title("⛽ Planejamento Estratégico de Longo Prazo (5 Anos)")
    st.caption("Mercado Brasileiro de Combustíveis | FP&A Master Dashboard")
    
    st.divider()
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Matriz de Cenários", 
        "📍 Centros de Lucro (UF)", 
        "📈 Visão Consolidada", 
        "📊 Demonstrativos Financeiros",
        "🎯 Dashboard Executivo",
        "🔒 Histórico de Travas"
    ])
    
    with tab1:
        render_scenario_matrix(converted_data, currency, scale)
    
    with tab2:
        st.session_state.profit_centers = render_profit_center_input(st.session_state.profit_centers)
    
    with tab3:
        render_consolidated_view(converted_data, currency, scale)
    
    with tab4:
        render_financial_statements(st.session_state.profit_centers, DEFAULT_SCENARIO)
    
    with tab5:
        statements = st.session_state.get("financial_statements")
        render_executive_dashboard(
            st.session_state.profit_centers, 
            statements, 
            DEFAULT_SCENARIO, 
            currency, 
            scale
        )
    
    with tab6:
        render_lock_history()


def render_scenario_matrix(data: dict, currency: Currency, scale: Scale):
    st.subheader("Matriz de Cenários Estratégicos (Editável na Sidebar)")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Crescimento Mercado & WACC")
        df_growth_wacc = pd.DataFrame({
            "Ano": list(range(1, 6)),
            "Crescimento Mercado (%)": [data["market_growth"].get(y, 0) for y in range(1, 6)],
            "WACC (%)": [data["wacc"].get(y, 0) for y in range(1, 6)],
        })
        st.dataframe(df_growth_wacc, use_container_width=True, hide_index=True)
        
        st.markdown("### Taxa de Juros & IPCA")
        df_rates = pd.DataFrame({
            "Ano": list(range(1, 6)),
            "Taxa Juros (%)": [data["interest_rate"].get(y, 0) for y in range(1, 6)],
            "IPCA (%)": [data["ipca_inflation"].get(y, 0) for y in range(1, 6)],
        })
        st.dataframe(df_rates, use_container_width=True, hide_index=True)
    
    with col2:
        st.markdown("### Alíquotas ICMS por UF (%)")
        tax_df = pd.DataFrame(data["tax_rates"]).T
        tax_df.index.name = "UF"
        tax_df.columns = [f"Ano {c}" for c in tax_df.columns]
        st.dataframe(tax_df, use_container_width=True)
    
    st.divider()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        avg_growth = sum(data["market_growth"].values()) / 5
        st.metric("Crescimento Médio", f"{avg_growth:.1f}%")
    with col2:
        avg_wacc = sum(data["wacc"].values()) / 5
        st.metric("WACC Médio", f"{avg_wacc:.1f}%")
    with col3:
        avg_ipca = sum(data["ipca_inflation"].values()) / 5
        st.metric("IPCA Médio", f"{avg_ipca:.1f}%")


def render_consolidated_view(data: dict, currency: Currency, scale: Scale):
    st.subheader("Visão Consolidada dos Premissas")
    
    years = list(range(1, 6))
    
    consolidated = pd.DataFrame({
        "Ano": [f"Ano {y}" for y in years],
        "Crescimento Mercado (%)": [data["market_growth"].get(y, 0) for y in years],
        "WACC (%)": [data["wacc"].get(y, 0) for y in years],
        "Taxa Juros (%)": [data["interest_rate"].get(y, 0) for y in years],
        "IPCA (%)": [data["ipca_inflation"].get(y, 0) for y in years],
    })
    
    tax_avg = {}
    for y in years:
        rates = [data["tax_rates"][uf].get(y, 0) for uf in data["tax_rates"]]
        tax_avg[y] = sum(rates) / len(rates) if rates else 0
    
    consolidated["ICMS Médio (%)"] = [tax_avg[y] for y in years]
    
    st.dataframe(consolidated, use_container_width=True, hide_index=True)
    
    st.markdown("### Spreads Implícitos")
    spreads = pd.DataFrame({
        "Ano": [f"Ano {y}" for y in years],
        "Spread WACC vs Juros (bps)": [
            (data["wacc"].get(y, 0) - data["interest_rate"].get(y, 0)) * 100 for y in years
        ],
        "Spread Real WACC vs IPCA (bps)": [
            (data["wacc"].get(y, 0) - data["ipca_inflation"].get(y, 0)) * 100 for y in years
        ],
        "Prêmio Risco País Implícito (bps)": [
            (data["wacc"].get(y, 0) - data["interest_rate"].get(y, 0) + 200) * 100 for y in years
        ],
    })
    st.dataframe(spreads, use_container_width=True, hide_index=True)


def render_lock_history():
    from utils.snapshot import CYCLE_LOCK_MANAGER
    
    st.subheader("Histórico de Travas de Ciclo")
    
    history = CYCLE_LOCK_MANAGER.get_lock_history()
    
    if not history:
        st.info("Nenhum ciclo travado ainda. Use a sidebar para travar ciclos anuais.")
        return
    
    df_history = pd.DataFrame(history)
    st.dataframe(df_history, use_container_width=True, hide_index=True)
    
    st.divider()
    
    st.subheader("Snapshots Disponíveis")
    snapshots = CYCLE_LOCK_MANAGER.list_snapshots()
    for snap in snapshots:
        with st.expander(f"📸 {snap}"):
            snapshot_data = CYCLE_LOCK_MANAGER.snapshots[snap].to_dict()
            st.json(snapshot_data)


if __name__ == "__main__":
    main()