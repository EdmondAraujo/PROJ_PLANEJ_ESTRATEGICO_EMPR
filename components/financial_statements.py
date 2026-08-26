import streamlit as st
import pandas as pd
from typing import Dict, Any
from ..utils.financial_engine import (
    FinancialEngine, 
    FinancialStatements,
    WorkingCapitalAssumptions,
    DebtAssumptions,
    CapexPlan,
    Asset,
    AssetClass,
    create_default_capex_plan,
    DEFAULT_USEFUL_LIVES,
    DEFAULT_RESIDUAL_VALUES,
)
from ..utils.conversions import Currency, Scale, format_value, apply_conversion


def render_financial_statements(
    profit_centers: Dict[str, Any],
    scenario: Any = None,
) -> FinancialStatements:
    st.header("📊 Demonstrativos Financeiros Projetados (5 Anos)")
    
    with st.sidebar:
        st.divider()
        st.subheader("⚙️ Premissas Contábeis")
        
        with st.expander("Capital de Giro"):
            wc = WorkingCapitalAssumptions(
                days_receivables=st.number_input("Dias Recebíveis", value=15, min_value=0, max_value=90, key="wc_rec"),
                days_inventory=st.number_input("Dias Estoque", value=20, min_value=0, max_value=120, key="wc_inv"),
                days_payables=st.number_input("Dias Fornecedores", value=30, min_value=0, max_value=120, key="wc_pay"),
                days_payroll=st.number_input("Dias Folha", value=5, min_value=0, max_value=30, key="wc_payroll"),
                days_taxes=st.number_input("Dias Impostos", value=10, min_value=0, max_value=60, key="wc_tax"),
            )
        
        with st.expander("Estrutura de Capital"):
            debt = DebtAssumptions(
                interest_rate=st.number_input("Taxa Juros Dívida (%)", value=13.0, step=0.5, format="%.1f", key="debt_rate") / 100,
                principal_payment_pct=st.number_input("Amortização Anual (%)", value=20.0, step=5.0, format="%.1f", key="debt_amort") / 100,
                new_debt_ratio=st.number_input("Nova Dívida/CAPEX (%)", value=0.0, step=10.0, format="%.1f", key="debt_new") / 100,
            )
    
    st.subheader("🏗️ Plano de CAPEX")
    capex_plan = render_capex_editor()
    
    engine = FinancialEngine(
        scenario=scenario,
        wc_assumptions=wc,
        debt_assumptions=debt,
    )
    
    if st.button("🚀 Rodar Projeção Completa", type="primary", use_container_width=True):
        with st.spinner("Calculando demonstrativos..."):
            statements = engine.run_full_projection(profit_centers, capex_plan)
            st.session_state.financial_statements = statements
    
    if "financial_statements" in st.session_state:
        statements: FinancialStatements = st.session_state.financial_statements
        
        if statements.validation_errors:
            for error in statements.validation_errors:
                st.error(f"🚨 VALIDAÇÃO FALHOU: {error}")
            st.stop()
        else:
            st.success("✅ Balanço patrimonial validado - Ativo = Passivo + PL em todos os 5 anos")
        
        tab1, tab2, tab3, tab4 = st.tabs(["📈 DRE & NOPAT", "📋 Balanço Patrimonial", "💰 Fluxo de Caixa", "📊 Indicadores"])
        
        with tab1:
            render_income_statement(statements.income_statement)
        
        with tab2:
            render_balance_sheet(statements.balance_sheet)
        
        with tab3:
            render_cash_flow(statements.cash_flow, statements.balance_sheet)
        
        with tab4:
            render_kpis(statements)
    
    return st.session_state.get("financial_statements")


def render_capex_editor() -> CapexPlan:
    if "capex_plan" not in st.session_state:
        st.session_state.capex_plan = create_default_capex_plan()
    
    plan: CapexPlan = st.session_state.capex_plan
    
    df_assets = []
    for asset in plan.assets:
        df_assets.append({
            "Código": asset.code,
            "Nome": asset.name,
            "Classe": asset.asset_class.value,
            "Ano Aquisição": asset.acquisition_year,
            "Valor (R$)": asset.acquisition_cost,
            "Vida Útil (anos)": asset.useful_life_years,
            "Valor Residual (%)": asset.residual_value_pct * 100,
            "Depreciação Anual": asset.annual_depreciation,
        })
    
    if df_assets:
        df = pd.DataFrame(df_assets)
        st.dataframe(df, use_container_width=True, hide_index=True)
    
    with st.expander("➕ Adicionar Novo Ativo"):
        col1, col2, col3 = st.columns(3)
        with col1:
            new_code = st.text_input("Código", value=f"CAPEX_{len(plan.assets)+1:03d}")
            new_name = st.text_input("Nome do Ativo")
            new_class = st.selectbox("Classe", list(AssetClass), format_func=lambda x: x.value)
        with col2:
            new_year = st.number_input("Ano Aquisição", min_value=1, max_value=5, value=1)
            new_cost = st.number_input("Valor Aquisição (R$)", min_value=0.0, step=100000.0, format="%.2f")
            new_life = st.number_input("Vida Útil (anos)", min_value=1, max_value=50, value=DEFAULT_USEFUL_LIVES[new_class])
        with col3:
            new_residual = st.number_input("Valor Residual (%)", min_value=0.0, max_value=100.0, value=DEFAULT_RESIDUAL_VALUES[new_class] * 100, step=1.0)
        
        if st.button("Adicionar Ativo"):
            plan.add_asset(Asset(
                code=new_code,
                name=new_name,
                asset_class=new_class,
                acquisition_year=new_year,
                acquisition_cost=new_cost,
                useful_life_years=new_life,
                residual_value_pct=new_residual / 100,
            ))
            st.success(f"Ativo {new_name} adicionado!")
            st.rerun()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("CAPEX Ano 1", f"R$ {plan.get_yearly_capex(1):,.0f}")
        st.metric("CAPEX Ano 2", f"R$ {plan.get_yearly_capex(2):,.0f}")
        st.metric("CAPEX Ano 3", f"R$ {plan.get_yearly_capex(3):,.0f}")
    with col2:
        st.metric("CAPEX Ano 4", f"R$ {plan.get_yearly_capex(4):,.0f}")
        st.metric("CAPEX Ano 5", f"R$ {plan.get_yearly_capex(5):,.0f}")
        st.metric("Total 5 Anos", f"R$ {sum(plan.get_yearly_capex(y) for y in range(1,6)):,.0f}")
    
    return plan


def render_income_statement(is_data: Dict[int, Dict[str, float]]):
    st.subheader("DRE Projetada (Até NOPAT)")
    
    rows = []
    line_items = [
        ("receita_bruta", "Receita Bruta"),
        ("deducoes", "Deduções (Impostos/Devoluções)"),
        ("receita_liquida", "Receita Líquida"),
        ("cpv", "CPV (Custo dos Produtos Vendidos)"),
        ("lucro_bruto", "Lucro Bruto"),
        ("opex", "Despesas Operacionais (ex-Depreciação)"),
        ("ebitda", "EBITDA"),
        ("depreciacao", "Depreciação e Amortização"),
        ("ebit", "EBIT (Lucro Operacional)"),
        ("resultado_financeiro", "Resultado Financeiro Líquido"),
        ("lair", "LAIR (Lucro Antes do IR)"),
        ("ir_csll", "IR/CSLL"),
        ("lucro_liquido", "Lucro Líquido"),
        ("nopat", "NOPAT"),
    ]
    
    for code, label in line_items:
        row = {"Linha": label}
        for year in range(1, 6):
            row[f"Ano {year}"] = is_data.get(year, {}).get(code, 0)
        rows.append(row)
    
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    st.markdown("### Margens (%)")
    margin_rows = []
    for year in range(1, 6):
        data = is_data.get(year, {})
        rev = data.get("receita_liquida", 1)
        margin_rows.append({
            "Ano": f"Ano {year}",
            "Margem Bruta": data.get("lucro_bruto", 0) / rev * 100 if rev else 0,
            "Margem EBITDA": data.get("ebitda", 0) / rev * 100 if rev else 0,
            "Margem EBIT": data.get("ebit", 0) / rev * 100 if rev else 0,
            "Margem Líquida": data.get("lucro_liquido", 0) / rev * 100 if rev else 0,
            "NOPAT/Receita": data.get("nopat", 0) / rev * 100 if rev else 0,
        })
    st.dataframe(pd.DataFrame(margin_rows), use_container_width=True, hide_index=True)


def render_balance_sheet(bs_data: Dict[int, Dict[str, float]]):
    st.subheader("Balanço Patrimonial Projetado")
    
    sections = [
        ("ATIVO CIRCULANTE", ["caixa", "contas_receber", "estoques", "ativo_circulante"]),
        ("ATIVO NÃO CIRCULANTE", ["ativo_imobilizado_bruto", "depreciacao_acumulada", "ativo_imobilizado_liquido"]),
        ("ATIVO TOTAL", ["ativo_total"]),
        ("PASSIVO CIRCULANTE", ["fornecedores", "passivo_circulante"]),
        ("PASSIVO NÃO CIRCULANTE", ["divida_liquida", "passivo_nao_circulante"]),
        ("PASSIVO TOTAL", ["passivo_total"]),
        ("PATRIMÔNIO LÍQUIDO", ["capital_social", "lucros_acumulados", "patrimonio_liquido"]),
        ("TOTAL PASSIVO + PL", ["passivo_pl_total"]),
    ]
    
    rows = []
    for section, items in sections:
        rows.append({"Conta": f"=== {section} ==="})
        for item in items:
            row = {"Conta": item.replace("_", " ").title()}
            for year in range(1, 6):
                row[f"Ano {year}"] = bs_data.get(year, {}).get(item, 0)
            rows.append(row)
    
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    st.markdown("### Validação: Ativo = Passivo + PL")
    val_rows = []
    for year in range(1, 6):
        bs = bs_data.get(year, {})
        val_rows.append({
            "Ano": f"Ano {year}",
            "Ativo Total": bs.get("ativo_total", 0),
            "Passivo + PL": bs.get("passivo_pl_total", 0),
            "Diferença": bs.get("ativo_total", 0) - bs.get("passivo_pl_total", 0),
            "Status": "✅ OK" if abs(bs.get("ativo_total", 0) - bs.get("passivo_pl_total", 0)) < 1 else "❌ ERRO",
        })
    st.dataframe(pd.DataFrame(val_rows), use_container_width=True, hide_index=True)


def render_cash_flow(cf_data: Dict[int, Dict[str, float]], bs_data: Dict[int, Dict[str, float]]):
    st.subheader("Fluxo de Caixa - Método Indireto")
    
    sections = [
        ("FLUXO OPERACIONAL", [
            "lucro_liquido", "depreciacao_amortizacao", 
            "variacao_contas_receber", "variacao_estoques", "variacao_fornecedores",
            "caixa_operacional"
        ]),
        ("FLUXO DE INVESTIMENTO", ["capex", "caixa_investimento"]),
        ("FLUXO DE FINANCIAMENTO", ["variacao_divida", "dividendos_pagos", "caixa_financiamento"]),
        ("VARIAÇÃO DE CAIXA", ["variacao_caixa", "caixa_inicial", "caixa_final"]),
    ]
    
    rows = []
    for section, items in sections:
        rows.append({"Conta": f"=== {section} ==="})
        for item in items:
            row = {"Conta": item.replace("_", " ").title()}
            for year in range(1, 6):
                row[f"Ano {year}"] = cf_data.get(year, {}).get(item, 0)
            rows.append(row)
    
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    st.markdown("### Reconciliação de Caixa")
    rec_rows = []
    for year in range(1, 6):
        bs = bs_data.get(year, {})
        cf = cf_data.get(year, {})
        rec_rows.append({
            "Ano": f"Ano {year}",
            "Caixa Final (Balanço)": bs.get("caixa", 0),
            "Caixa Final (Fluxo)": cf.get("caixa_final", 0),
            "Diferença": bs.get("caixa", 0) - cf.get("caixa_final", 0),
        })
    st.dataframe(pd.DataFrame(rec_rows), use_container_width=True, hide_index=True)


def render_kpis(statements: FinancialStatements):
    st.subheader("Principais Indicadores Financeiros")
    
    kpi_rows = []
    for year in range(1, 6):
        is_data = statements.income_statement.get(year, {})
        bs_data = statements.balance_sheet.get(year, {})
        cf_data = statements.cash_flow.get(year, {})
        
        ebit = is_data.get("ebit", 0)
        nopat = is_data.get("nopat", 0)
        revenue = is_data.get("receita_liquida", 1)
        total_assets = bs_data.get("ativo_total", 1)
        equity = bs_data.get("patrimonio_liquido", 1)
        debt = bs_data.get("divida_liquida", 0)
        cfo = cf_data.get("caixa_operacional", 0)
        capex = abs(cf_data.get("capex", 0))
        fcf = cfo - capex
        
        kpi_rows.append({
            "Ano": f"Ano {year}",
            "ROIC (%)": nopat / (total_assets - bs_data.get("passivo_circulante", 0)) * 100 if (total_assets - bs_data.get("passivo_circulante", 0)) else 0,
            "ROE (%)": is_data.get("lucro_liquido", 0) / equity * 100 if equity else 0,
            "Dívida/EBITDA": debt / is_data.get("ebitda", 1) if is_data.get("ebitda", 0) else 0,
            "Dívida/PL": debt / equity if equity else 0,
            "FCF Yield (%)": fcf / total_assets * 100 if total_assets else 0,
            "Conversão FCF/Lucro": fcf / is_data.get("lucro_liquido", 1) if is_data.get("lucro_liquido", 0) else 0,
        })
    
    df = pd.DataFrame(kpi_rows)
    st.dataframe(df, use_container_width=True, hide_index=True)