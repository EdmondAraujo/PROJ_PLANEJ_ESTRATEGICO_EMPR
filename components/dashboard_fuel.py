import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Any
from ..utils.conversions import Currency, Scale, format_value, apply_conversion


def render_fuel_kpis_dashboard(
    profit_centers: Dict[str, Any],
    scenario: Any,
    currency: Currency = Currency.BRL,
    scale: Scale = Scale.MILLIONS,
):
    st.header("⛽ Painel KPIs de Combustíveis")
    
    if not profit_centers:
        st.info("Configure os centros de lucro na aba 'Centros de Lucro (UF)' primeiro.")
        return
    
    volume_data = calculate_fuel_volumes(profit_centers, scenario)
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Volume vs Mercado", 
        "⛽ Mix de Produtos", 
        "🗺️ Por UF/Região", 
        "💰 Rentabilidade por Produto"
    ])
    
    with tab1:
        render_volume_vs_market(volume_data, scenario, currency, scale)
    
    with tab2:
        render_product_mix(volume_data, currency, scale)
    
    with tab3:
        render_regional_analysis(volume_data, currency, scale)
    
    with tab4:
        render_product_profitability(volume_data, profit_centers, currency, scale)


def calculate_fuel_volumes(profit_centers: Dict[str, Any], scenario: Any) -> Dict[str, Any]:
    products = ["1.1", "1.2", "1.3", "1.4"]
    product_names = {"1.1": "Gasolina", "1.2": "Etanol", "1.3": "Diesel", "1.4": "GNV"}
    
    volume_data = {
        "by_product": {p: {} for p in products},
        "by_state": {},
        "total_company": {},
        "market": {},
        "market_share": {},
    }
    
    for year in range(1, 6):
        market_growth = scenario.market_growth.get(year, 0) / 100
        base_market = 100_000_000 * (1 + market_growth) ** year
        
        volume_data["market"][year] = base_market
        
        company_total = 0
        for state, center in profit_centers.items():
            state_total = 0
            for prod in products:
                month_data = center.year1.get_month(1) if year == 1 else {}
                base_vol = month_data.get(prod, 0) * 12
                
                if year > 1 and center.projections.get(year):
                    base_vol = center.projections[year].get(prod, 0)
                
                if year > 1:
                    growth_factor = (1 + scenario.market_growth.get(year, 0) / 100)
                    if prod == "1.2":
                        growth_factor *= 1.03
                    elif prod == "1.3":
                        growth_factor *= 1.01
                    base_vol *= growth_factor
                
                volume_data["by_product"][prod][year] = volume_data["by_product"][prod].get(year, 0) + base_vol
                state_total += base_vol
            
            volume_data["by_state"].setdefault(state, {})[year] = state_total
            company_total += state_total
        
        volume_data["total_company"][year] = company_total
        volume_data["market_share"][year] = (company_total / base_market * 100) if base_market else 0
    
    return volume_data


def render_volume_vs_market(volume_data: Dict, scenario: Any, currency: Currency, scale: Scale):
    st.subheader("Volume da Empresa vs Mercado Total")
    
    years = [f"Ano {y}" for y in range(1, 6)]
    company_vol = [volume_data["total_company"].get(y, 0) for y in range(1, 6)]
    market_vol = [volume_data["market"].get(y, 0) for y in range(1, 6)]
    share = [volume_data["market_share"].get(y, 0) for y in range(1, 6)]
    
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    fig.add_trace(go.Bar(
        x=years,
        y=[apply_conversion(v, Currency.BRL, currency, Scale.UNIT, scale) for v in company_vol],
        name="Volume Empresa",
        marker_color="#2E86AB",
        opacity=0.8,
    ), secondary_y=False)
    
    fig.add_trace(go.Bar(
        x=years,
        y=[apply_conversion(v, Currency.BRL, currency, Scale.UNIT, scale) for v in market_vol],
        name="Mercado Total",
        marker_color="#E74C3C",
        opacity=0.3,
    ), secondary_y=False)
    
    fig.add_trace(go.Scatter(
        x=years,
        y=share,
        name="Market Share (%)",
        mode="lines+markers",
        line=dict(color="#F39C12", width=3),
        marker=dict(size=10, color="#F39C12"),
    ), secondary_y=True)
    
    fig.update_layout(
        title="Volume de Vendas: Empresa vs Mercado (m³)",
        barmode="group",
        hovermode="x unified",
        height=500,
    )
    fig.update_yaxes(title_text=f"Volume ({currency.value})", secondary_y=False)
    fig.update_yaxes(title_text="Market Share (%)", secondary_y=True, range=[0, max(share) * 1.5 if share else 10])
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("### Crescimento Ano a Ano")
    growth_rows = []
    for year in range(2, 6):
        comp_prev = volume_data["total_company"].get(year - 1, 1)
        comp_curr = volume_data["total_company"].get(year, 0)
        mkt_prev = volume_data["market"].get(year - 1, 1)
        mkt_curr = volume_data["market"].get(year, 0)
        
        growth_rows.append({
            "Período": f"{year-1} → {year}",
            "Crescimento Empresa (%)": (comp_curr / comp_prev - 1) * 100 if comp_prev else 0,
            "Crescimento Mercado (%)": (mkt_curr / mkt_prev - 1) * 100 if mkt_prev else 0,
            "Market Share (%)": volume_data["market_share"].get(year, 0),
            "Gap vs Mercado (pp)": ((comp_curr / comp_prev - 1) - (mkt_curr / mkt_prev - 1)) * 100 if comp_prev and mkt_prev else 0,
        })
    
    st.dataframe(pd.DataFrame(growth_rows), use_container_width=True, hide_index=True)


def render_product_mix(volume_data: Dict, currency: Currency, scale: Scale):
    st.subheader("Mix de Produtos (Volume m³)")
    
    products = ["1.1", "1.2", "1.3", "1.4"]
    product_names = {"1.1": "Gasolina", "1.2": "Etanol", "1.3": "Diesel", "1.4": "GNV"}
    colors = {"1.1": "#2E86AB", "1.2": "#27AE60", "1.3": "#E74C3C", "1.4": "#F39C12"}
    
    years = [f"Ano {y}" for y in range(1, 6)]
    
    fig = go.Figure()
    
    for prod in products:
        vols = [volume_data["by_product"][prod].get(y, 0) for y in range(1, 6)]
        fig.add_trace(go.Bar(
            x=years,
            y=[apply_conversion(v, Currency.BRL, currency, Scale.UNIT, scale) for v in vols],
            name=product_names[prod],
            marker_color=colors[prod],
        ))
    
    fig.update_layout(
        barmode="stack",
        title="Volume Total por Produto",
        yaxis_title=f"Volume ({currency.value})",
        height=450,
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("### Participação no Mix (%)")
    mix_rows = []
    for year in range(1, 6):
        total = sum(volume_data["by_product"][p].get(year, 0) for p in products)
        row = {"Ano": f"Ano {year}"}
        for prod in products:
            vol = volume_data["by_product"][prod].get(year, 0)
            row[product_names[prod]] = (vol / total * 100) if total else 0
        mix_rows.append(row)
    
    st.dataframe(pd.DataFrame(mix_rows), use_container_width=True, hide_index=True)
    
    st.markdown("### Evolução da Participação")
    fig2 = go.Figure()
    for prod in products:
        total_by_year = [sum(volume_data["by_product"][p].get(y, 0) for p in products) for y in range(1, 6)]
        share_by_year = [(volume_data["by_product"][prod].get(y, 0) / total_by_year[i] * 100) if total_by_year[i] else 0 
                         for i, y in enumerate(range(1, 6))]
        fig2.add_trace(go.Scatter(
            x=years,
            y=share_by_year,
            name=product_names[prod],
            mode="lines+markers",
            line=dict(color=colors[prod], width=3),
            marker=dict(size=8),
        ))
    
    fig2.update_layout(
        title="Evolução do Mix de Produtos (%)",
        yaxis_title="Participação (%)",
        height=400,
    )
    st.plotly_chart(fig2, use_container_width=True)


def render_regional_analysis(volume_data: Dict, currency: Currency, scale: Scale):
    st.subheader("Análise por UF")
    
    states = list(volume_data["by_state"].keys())
    
    years = [f"Ano {y}" for y in range(1, 6)]
    
    fig = go.Figure()
    
    for state in states:
        vols = [volume_data["by_state"][state].get(y, 0) for y in range(1, 6)]
        fig.add_trace(go.Scatter(
            x=years,
            y=[apply_conversion(v, Currency.BRL, currency, Scale.UNIT, scale) for v in vols],
            name=state,
            mode="lines+markers",
            line=dict(width=2),
            marker=dict(size=6),
        ))
    
    fig.update_layout(
        title="Volume por Estado (m³)",
        yaxis_title=f"Volume ({currency.value})",
        height=450,
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Ranking Ano 5")
        ranking = []
        for state in states:
            vol = volume_data["by_state"][state].get(5, 0)
            ranking.append({"UF": state, "Volume Ano 5": apply_conversion(vol, Currency.BRL, currency, scale, 0)})
        
        ranking_df = pd.DataFrame(ranking).sort_values("Volume Ano 5", ascending=False)
        st.dataframe(ranking_df, use_container_width=True, hide_index=True)
    
    with col2:
        st.markdown("### Heatmap Volume/UF/Ano")
        heatmap_data = []
        for state in states:
            row = {"UF": state}
            for year in range(1, 6):
                row[f"Ano {year}"] = volume_data["by_state"][state].get(year, 0)
            heatmap_data.append(row)
        
        df_hm = pd.DataFrame(heatmap_data).set_index("UF")
        df_hm_display = df_hm.applymap(lambda x: format_value(x, currency, scale, 0))
        st.dataframe(df_hm_display, use_container_width=True)
    
    st.markdown("### Crescimento por Região")
    growth_rows = []
    for state in states:
        v1 = volume_data["by_state"][state].get(1, 1)
        v5 = volume_data["by_state"][state].get(5, 0)
        cagr = (v5 / v1) ** (1/4) - 1 if v1 > 0 else 0
        growth_rows.append({
            "UF": state,
            "Volume Ano 1": apply_conversion(v1, Currency.BRL, currency, scale, 0),
            "Volume Ano 5": apply_conversion(v5, Currency.BRL, currency, scale, 0),
            "CAGR 4 Anos (%)": f"{cagr * 100:.1f}%",
        })
    
    st.dataframe(pd.DataFrame(growth_rows), use_container_width=True, hide_index=True)


def render_product_profitability(volume_data: Dict, profit_centers: Dict[str, Any], currency: Currency, scale: Scale):
    st.subheader("Rentabilidade por Produto")
    
    products = ["1.1", "1.2", "1.3", "1.4"]
    product_names = {"1.1": "Gasolina", "1.2": "Etanol", "1.3": "Diesel", "1.4": "GNV"}
    
    years = [f"Ano {y}" for y in range(1, 6)]
    
    fig = go.Figure()
    
    for prod in products:
        margins = []
        for year in range(1, 6):
            revenue = 0
            cost = 0
            for state, center in profit_centers.items():
                if year == 1:
                    rev = center.year1.get_month(1).get(prod, 0) * 12
                    cst = center.year1.get_month(1).get(f"4.{prod[-1]}", 0) * 12
                else:
                    rev = center.projections.get(year, {}).get(prod, 0)
                    cst = center.projections.get(year, {}).get(f"4.{prod[-1]}", 0)
                revenue += rev
                cost += cst
            margin = ((revenue - cost) / revenue * 100) if revenue else 0
            margins.append(margin)
        
        fig.add_trace(go.Scatter(
            x=years,
            y=margins,
            name=product_names[prod],
            mode="lines+markers",
            line=dict(width=3),
            marker=dict(size=10),
        ))
    
    fig.update_layout(
        title="Margem Bruta por Produto (%)",
        yaxis_title="Margem (%)",
        height=450,
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("### Contribuição para Margem Total (Ano 5)")
    contrib_rows = []
    for prod in products:
        revenue = 0
        cost = 0
        for state, center in profit_centers.items():
            rev = center.projections.get(5, {}).get(prod, 0)
            cst = center.projections.get(5, {}).get(f"4.{prod[-1]}", 0)
            if rev == 0 and year == 1:
                rev = center.year1.get_month(1).get(prod, 0) * 12
                cst = center.year1.get_month(1).get(f"4.{prod[-1]}", 0) * 12
            revenue += rev
            cost += cst
        
        contrib = (revenue - cost)
        total_contrib = sum(
            (center.projections.get(5, {}).get(p, 0) - center.projections.get(5, {}).get(f"4.{p[-1]}", 0))
            for center in profit_centers.values()
            for p in products
        )
        
        contrib_rows.append({
            "Produto": product_names[prod],
            "Receita": format_value(revenue, currency, scale, 0),
            "Custo": format_value(cost, currency, scale, 0),
            "Margem Bruta": format_value(contrib, currency, scale, 0),
            "Margem (%)": f"{(contrib / revenue * 100) if revenue else 0:.1f}%",
            "% Contribuição Total": f"{(contrib / total_contrib * 100) if total_contrib else 0:.1f}%",
        })
    
    st.dataframe(pd.DataFrame(contrib_rows), use_container_width=True, hide_index=True)
    
    st.markdown("### Preço Médio vs Custo por Litro (Ano 5)")
    price_rows = []
    for prod in products:
        revenue = 0
        cost = 0
        volume = 0
        for state, center in profit_centers.items():
            rev = center.projections.get(5, {}).get(prod, 0)
            cst = center.projections.get(5, {}).get(f"4.{prod[-1]}", 0)
            vol = center.projections.get(5, {}).get(prod, 0)
            revenue += rev
            cost += cst
            volume += vol
        
        price_rows.append({
            "Produto": product_names[prod],
            "Preço Médio (R$/m³)": f"{revenue / volume:.2f}" if volume else "N/A",
            "Custo Médio (R$/m³)": f"{cost / volume:.2f}" if volume else "N/A",
            "Spread (R$/m³)": f"{(revenue - cost) / volume:.2f}" if volume else "N/A",
        })
    
    st.dataframe(pd.DataFrame(price_rows), use_container_width=True, hide_index=True)