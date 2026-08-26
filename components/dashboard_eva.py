import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Any, List, Optional
from ..utils.conversions import Currency, Scale, format_value, apply_conversion


def render_eva_dashboard(
    statements: Any,
    scenario: Any,
    currency: Currency = Currency.BRL,
    scale: Scale = Scale.MILLIONS,
):
    st.header("📈 Painel EVA (Economic Value Added)")
    
    if not statements or not statements.income_statement:
        st.info("Execute a projeção financeira na aba 'Demonstrativos Financeiros' primeiro.")
        return
    
    eva_data = calculate_eva(statements, scenario)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Tendência do EVA (5 Anos)")
        fig = create_eva_chart(eva_data, currency, scale)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Resumo de Geração de Valor")
        render_eva_summary_cards(eva_data, currency, scale)
    
    st.divider()
    
    st.subheader("Detalhamento do Cálculo")
    render_eva_detail_table(eva_data, currency, scale)


def calculate_eva(statements: Any, scenario: Any) -> Dict[int, Dict[str, float]]:
    eva_results = {}
    
    for year in range(1, 6):
        is_data = statements.income_statement.get(year, {})
        bs_data = statements.balance_sheet.get(year, {})
        
        nopat = is_data.get("nopat", 0)
        total_assets = bs_data.get("ativo_total", 0)
        current_liabilities = bs_data.get("passivo_circulante", 0)
        
        employed_capital = total_assets - current_liabilities
        wacc = scenario.wacc.get(year, 0) / 100
        
        capital_charge = employed_capital * wacc
        eva = nopat - capital_charge
        
        eva_results[year] = {
            "nopat": nopat,
            "employed_capital": employed_capital,
            "wacc": wacc * 100,
            "capital_charge": capital_charge,
            "eva": eva,
            "eva_margin": (eva / is_data.get("receita_liquida", 1)) * 100 if is_data.get("receita_liquida", 0) else 0,
            "roic": (nopat / employed_capital * 100) if employed_capital else 0,
            "spread": ((nopat / employed_capital) - wacc) * 100 if employed_capital else 0,
        }
    
    return eva_results


def create_eva_chart(eva_data: Dict[int, Dict[str, float]], currency: Currency, scale: Scale) -> go.Figure:
    years = [f"Ano {y}" for y in range(1, 6)]
    
    nopat_vals = [apply_conversion(eva_data[y]["nopat"], Currency.BRL, currency, Scale.UNIT, scale) for y in range(1, 6)]
    capital_charge_vals = [apply_conversion(eva_data[y]["capital_charge"], Currency.BRL, currency, Scale.UNIT, scale) for y in range(1, 6)]
    eva_vals = [apply_conversion(eva_data[y]["eva"], Currency.BRL, currency, Scale.UNIT, scale) for y in range(1, 6)]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=years,
        y=nopat_vals,
        name="NOPAT",
        marker_color="#2E86AB",
        opacity=0.8,
    ))
    
    fig.add_trace(go.Bar(
        x=years,
        y=[-v for v in capital_charge_vals],
        name="Custo do Capital (WACC)",
        marker_color="#E74C3C",
        opacity=0.8,
    ))
    
    fig.add_trace(go.Scatter(
        x=years,
        y=eva_vals,
        name="EVA",
        mode="lines+markers",
        line=dict(color="#F39C12", width=4),
        marker=dict(size=12, color="#F39C12"),
        yaxis="y",
    ))
    
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        title="EVA = NOPAT - (Capital Empregado × WACC)",
        barmode="relative",
        yaxis_title=f"Valor ({currency.value} {Scale.MILLIONS.value if scale == Scale.MILLIONS else Scale.THOUSANDS.value if scale == Scale.THOUSANDS else ''})",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=500,
    )
    
    return fig


def render_eva_summary_cards(eva_data: Dict[int, Dict[str, float]], currency: Currency, scale: Scale):
    total_eva = sum(eva_data[y]["eva"] for y in range(1, 6))
    avg_eva = total_eva / 5
    years_positive = sum(1 for y in range(1, 6) if eva_data[y]["eva"] > 0)
    
    st.metric(
        "EVA Acumulado (5 Anos)",
        format_value(total_eva, currency, scale, 0),
        delta=f"{years_positive}/5 anos positivos"
    )
    
    st.metric(
        "EVA Médio Anual",
        format_value(avg_eva, currency, scale, 0),
    )
    
    final_year_eva = eva_data[5]["eva"]
    first_year_eva = eva_data[1]["eva"]
    trend = "📈 Crescendo" if final_year_eva > first_year_eva else "📉 Decrescendo"
    st.metric(
        "Tendência EVA",
        trend,
        delta=format_value(final_year_eva - first_year_eva, currency, scale, 0)
    )
    
    avg_roic = sum(eva_data[y]["roic"] for y in range(1, 6)) / 5
    avg_wacc = sum(eva_data[y]["wacc"] for y in range(1, 6)) / 5
    st.metric("ROIC Médio", f"{avg_roic:.1f}%", delta=f"Spread: {avg_roic - avg_wacc:.1f} pp")


def render_eva_detail_table(eva_data: Dict[int, Dict[str, float]], currency: Currency, scale: Scale):
    rows = []
    for year in range(1, 6):
        d = eva_data[year]
        rows.append({
            "Ano": f"Ano {year}",
            "NOPAT": format_value(d["nopat"], currency, scale, 0),
            "Capital Empregado": format_value(d["employed_capital"], currency, scale, 0),
            "WACC (%)": f"{d['wacc']:.1f}%",
            "Custo Capital": format_value(d["capital_charge"], currency, scale, 0),
            "EVA": format_value(d["eva"], currency, scale, 0),
            "EVA/Receita (%)": f"{d['eva_margin']:.1f}%",
            "ROIC (%)": f"{d['roic']:.1f}%",
            "Spread (pp)": f"{d['spread']:.1f}",
        })
    
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)