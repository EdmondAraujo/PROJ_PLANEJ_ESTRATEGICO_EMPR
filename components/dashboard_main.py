import streamlit as st
from typing import Dict, Any
from ..utils.conversions import Currency, Scale
from .dashboard_eva import render_eva_dashboard
from .dashboard_bsc import render_balanced_scorecard
from .dashboard_fuel import render_fuel_kpis_dashboard


def render_executive_dashboard(
    profit_centers: Dict[str, Any],
    statements: Any,
    scenario: Any,
    currency: Currency = Currency.BRL,
    scale: Scale = Scale.MILLIONS,
):
    st.title("🎯 Dashboard Executivo - Planejamento 5 Anos")
    st.caption("Visão Estratégica Consolidada | FP&A Master")
    
    if not statements or not statements.income_statement:
        st.warning("⚠️ Execute a projeção financeira na aba 'Demonstrativos Financeiros' para popular os dashboards.")
        st.info("1. Vá em 'Centros de Lucro (UF)' → Preencha dados → Clique 'Projetar Anos 2-5'")
        st.info("2. Vá em 'Demonstrativos Financeiros' → Configure CAPEX/Premissas → Clique 'Rodar Projeção Completa'")
        return
    
    tab1, tab2, tab3 = st.tabs([
        "📈 EVA & Geração de Valor",
        "⚖️ Balanced Scorecard",
        "⛽ KPIs Combustíveis",
    ])
    
    with tab1:
        render_eva_dashboard(statements, scenario, currency, scale)
    
    with tab2:
        render_balanced_scorecard(statements, profit_centers, scenario, currency, scale)
    
    with tab3:
        render_fuel_kpis_dashboard(profit_centers, scenario, currency, scale)