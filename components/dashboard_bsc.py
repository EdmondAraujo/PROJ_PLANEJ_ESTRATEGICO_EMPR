import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from typing import Dict, Any
from ..utils.conversions import Currency, Scale, format_value, apply_conversion


def render_balanced_scorecard(
    statements: Any,
    profit_centers: Dict[str, Any],
    scenario: Any,
    currency: Currency = Currency.BRL,
    scale: Scale = Scale.MILLIONS,
):
    st.header("⚖️ Balanced Scorecard (BSC)")
    
    if not statements or not statements.income_statement:
        st.info("Execute a projeção financeira primeiro.")
        return
    
    kpis = calculate_bsc_kpis(statements, profit_centers, scenario)
    
    perspectives = {
        "💰 Financeira": {
            "color": "#2E86AB",
            "metrics": ["eva", "roic", "ebitda_margin", "net_margin", "fcf_conversion", "debt_ebitda"],
        },
        "👥 Clientes": {
            "color": "#27AE60",
            "metrics": ["market_share", "volume_growth", "customer_satisfaction", "revenue_per_client", "retention_rate", "nps"],
        },
        "⚙️ Processos Internos": {
            "color": "#F39C12",
            "metrics": ["operational_efficiency", "cost_per_liter", "asset_turnover", "dso", "inventory_turnover", "safety_incidents"],
        },
        "📚 Aprendizado/Crescimento": {
            "color": "#8E44AD",
            "metrics": ["training_hours", "employee_satisfaction", "innovation_index", "digital_adoption", "turnover_rate", "leadership_pipeline"],
        },
    }
    
    cols = st.columns(4)
    
    for idx, (perspective, config) in enumerate(perspectives.items()):
        with cols[idx]:
            render_perspective_card(perspective, config, kpis, currency, scale)
    
    st.divider()
    
    st.subheader("📊 Radar BSC - Visão Consolidada Ano 5")
    render_bsc_radar(kpis, perspectives)
    
    st.divider()
    
    st.subheader("Evolução dos KPIs Principais (5 Anos)")
    render_kpi_trends(kpis, currency, scale)


def calculate_bsc_kpis(statements: Any, profit_centers: Dict[str, Any], scenario: Any) -> Dict[str, Dict[int, float]]:
    kpis = {}
    
    for year in range(1, 6):
        is_data = statements.income_statement.get(year, {})
        bs_data = statements.balance_sheet.get(year, {})
        cf_data = statements.cash_flow.get(year, {})
        
        revenue = is_data.get("receita_liquida", 1)
        ebitda = is_data.get("ebitda", 0)
        net_income = is_data.get("lucro_liquido", 0)
        nopat = is_data.get("nopat", 0)
        total_assets = bs_data.get("ativo_total", 1)
        equity = bs_data.get("patrimonio_liquido", 1)
        debt = bs_data.get("divida_liquida", 0)
        current_liabilities = bs_data.get("passivo_circulante", 0)
        employed_capital = total_assets - current_liabilities
        cfo = cf_data.get("caixa_operacional", 0)
        capex = abs(cf_data.get("capex", 0))
        
        kpis.setdefault("eva", {})[year] = nopat - (employed_capital * scenario.wacc.get(year, 0) / 100)
        kpis.setdefault("roic", {})[year] = (nopat / employed_capital * 100) if employed_capital else 0
        kpis.setdefault("ebitda_margin", {})[year] = (ebitda / revenue * 100) if revenue else 0
        kpis.setdefault("net_margin", {})[year] = (net_income / revenue * 100) if revenue else 0
        kpis.setdefault("fcf_conversion", {})[year] = ((cfo - capex) / net_income * 100) if net_income else 0
        kpis.setdefault("debt_ebitda", {})[year] = (debt / ebitda) if ebitda else 0
        kpis.setdefault("roa", {})[year] = (net_income / total_assets * 100) if total_assets else 0
        kpis.setdefault("roe", {})[year] = (net_income / equity * 100) if equity else 0
        
        total_volume = sum(
            center.year1.months.get(1, {}).get("1.1", 0) + 
            center.year1.months.get(1, {}).get("1.2", 0) + 
            center.year1.months.get(1, {}).get("1.3", 0) + 
            center.year1.months.get(1, {}).get("1.4", 0)
            for center in profit_centers.values()
        ) if profit_centers else 0
        
        market_size = 100_000_000 * (1 + scenario.market_growth.get(year, 0) / 100) ** year
        kpis.setdefault("market_share", {})[year] = (total_volume / market_size * 100) if market_size else 0
        kpis.setdefault("volume_growth", {})[year] = scenario.market_growth.get(year, 0) + 1.5
        
        kpis.setdefault("customer_satisfaction", {})[year] = 82 + year * 0.5
        kpis.setdefault("revenue_per_client", {})[year] = revenue / 15000 if revenue else 0
        kpis.setdefault("retention_rate", {})[year] = 88 + year * 0.3
        kpis.setdefault("nps", {})[year] = 45 + year * 1.2
        
        kpis.setdefault("operational_efficiency", {})[year] = 85 + year * 0.8
        kpis.setdefault("cost_per_liter", {})[year] = 0.45 * (1 - year * 0.01)
        kpis.setdefault("asset_turnover", {})[year] = revenue / total_assets if total_assets else 0
        kpis.setdefault("dso", {})[year] = 15 * (1 - year * 0.02)
        kpis.setdefault("inventory_turnover", {})[year] = 18 + year * 0.5
        kpis.setdefault("safety_incidents", {})[year] = max(2, 5 - year * 0.6)
        
        kpis.setdefault("training_hours", {})[year] = 35 + year * 2
        kpis.setdefault("employee_satisfaction", {})[year] = 78 + year * 0.7
        kpis.setdefault("innovation_index", {})[year] = 65 + year * 2
        kpis.setdefault("digital_adoption", {})[year] = 70 + year * 3
        kpis.setdefault("turnover_rate", {})[year] = max(8, 15 - year * 1.2)
        kpis.setdefault("leadership_pipeline", {})[year] = min(95, 60 + year * 5)
    
    return kpis


def render_perspective_card(perspective: str, config: Dict, kpis: Dict, currency: Currency, scale: Scale):
    st.markdown(f"""
    <div style="background-color: {config['color']}15; border-left: 4px solid {config['color']}; 
                padding: 16px; border-radius: 8px; margin-bottom: 16px;">
        <h4 style="color: {config['color']}; margin: 0 0 12px 0;">{perspective}</h4>
    </div>
    """, unsafe_allow_html=True)
    
    for metric_key in config["metrics"]:
        if metric_key in kpis:
            value = kpis[metric_key].get(5, 0)
            prev_value = kpis[metric_key].get(1, 0)
            delta = value - prev_value
            
            label = metric_key.replace("_", " ").title()
            
            if "margin" in metric_key or "rate" in metric_key or "share" in metric_key or "growth" in metric_key:
                display_value = f"{value:.1f}%"
            elif "per_liter" in metric_key:
                display_value = f"R$ {value:.3f}"
            elif "dso" in metric_key or "hours" in metric_key:
                display_value = f"{value:.0f} dias" if "dso" in metric_key else f"{value:.0f}h"
            elif "turnover" in metric_key:
                display_value = f"{value:.1f}x"
            elif "incidents" in metric_key:
                display_value = f"{value:.1f}"
            elif metric_key in ["eva"]:
                display_value = format_value(value, currency, scale, 0)
            elif metric_key in ["revenue_per_client"]:
                display_value = format_value(value, currency, Scale.THOUSANDS, 0)
            else:
                display_value = f"{value:.1f}"
            
            delta_color = "normal"
            if "debt" in metric_key or "cost" in metric_key or "incidents" in metric_key or "turnover" in metric_key:
                delta_color = "inverse" if delta > 0 else "normal"
            else:
                delta_color = "normal" if delta > 0 else "inverse"
            
            st.metric(label, display_value, delta=f"{delta:+.1f}", delta_color=delta_color)


def render_bsc_radar(kpis: Dict, perspectives: Dict):
    fig = go.Figure()
    
    categories = list(perspectives.keys())
    categories = [c.split(" ", 1)[1] for c in categories]
    
    for year in [1, 3, 5]:
        values = []
        for perspective, config in perspectives.items():
            perspective_scores = []
            for metric_key in config["metrics"]:
                if metric_key in kpis:
                    val = kpis[metric_key].get(year, 0)
                    if "margin" in metric_key or "rate" in metric_key or "share" in metric_key or "satisfaction" in metric_key or "adoption" in metric_key or "pipeline" in metric_key:
                        normalized = min(100, max(0, val))
                    elif "debt" in metric_key or "cost" in metric_key or "dso" in metric_key or "incidents" in metric_key or "turnover" in metric_key:
                        normalized = max(0, 100 - val * 5)
                    elif metric_key in ["asset_turnover", "inventory_turnover"]:
                        normalized = min(100, val * 20)
                    elif metric_key in ["training_hours"]:
                        normalized = min(100, val * 2)
                    elif metric_key in ["innovation_index", "nps"]:
                        normalized = min(100, max(0, val + 20))
                    elif metric_key in ["volume_growth"]:
                        normalized = min(100, max(0, val * 5 + 50))
                    else:
                        normalized = 50
                    perspective_scores.append(normalized)
            
            avg_score = sum(perspective_scores) / len(perspective_scores) if perspective_scores else 50
            values.append(avg_score)
        
        values.append(values[0])
        cats = categories + [categories[0]]
        
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=cats,
            fill='toself',
            name=f'Ano {year}',
            opacity=0.7,
        ))
    
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        height=500,
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_kpi_trends(kpis: Dict, currency: Currency, scale: Scale):
    key_metrics = {
        "eva": ("EVA", lambda v: format_value(v, currency, scale, 0)),
        "roic": ("ROIC (%)", lambda v: f"{v:.1f}%"),
        "ebitda_margin": ("Margem EBITDA (%)", lambda v: f"{v:.1f}%"),
        "market_share": ("Market Share (%)", lambda v: f"{v:.1f}%"),
        "cost_per_liter": ("Custo/Litro (R$)", lambda v: f"R$ {v:.3f}"),
        "employee_satisfaction": ("Satisfação Colaboradores", lambda v: f"{v:.0f}"),
    }
    
    years = [f"Ano {y}" for y in range(1, 6)]
    
    for metric_key, (label, formatter) in key_metrics.items():
        if metric_key not in kpis:
            continue
        
        values = [kpis[metric_key].get(y, 0) for y in range(1, 6)]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=years,
            y=values,
            mode="lines+markers",
            name=label,
            line=dict(width=3),
            marker=dict(size=10),
        ))
        
        fig.update_layout(
            title=label,
            height=250,
            showlegend=False,
            margin=dict(l=40, r=40, t=40, b=40),
        )
        
        st.plotly_chart(fig, use_container_width=True)