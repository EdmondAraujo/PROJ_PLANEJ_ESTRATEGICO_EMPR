import streamlit as st
from ..utils.conversions import Currency, Scale, convert_dict_values
from ..config.scenarios import DEFAULT_SCENARIO, ScenarioMatrix
from ..utils.snapshot import CYCLE_LOCK_MANAGER
from typing import Dict, Any


def render_sidebar() -> Dict[str, Any]:
    with st.sidebar:
        st.header("⚙️ Configurações Globais")
        
        st.subheader("💰 Moeda e Escala")
        currency = st.selectbox(
            "Moeda",
            options=list(Currency),
            format_func=lambda x: x.value,
            index=0,
            key="global_currency",
        )
        
        scale = st.selectbox(
            "Ordem de Grandeza",
            options=list(Scale),
            format_func=lambda x: x.value,
            index=2,
            key="global_scale",
        )
        
        st.divider()
        
        st.subheader("🔒 Trava de Ciclo Anual")
        col1, col2 = st.columns(2)
        with col1:
            cycle_year = st.number_input(
                "Ano do Ciclo",
                min_value=1,
                max_value=5,
                value=1,
                key="cycle_year",
            )
        with col2:
            if st.button("Travar Ciclo", type="primary", use_container_width=True):
                result = CYCLE_LOCK_MANAGER.lock_annual_cycle(cycle_year)
                st.success(f"Ciclo {result['cycle_name']} travado!")
                st.rerun()
        
        if st.button("Resetar Premissas", type="secondary", use_container_width=True):
            CYCLE_LOCK_MANAGER.reset_assumptions()
            st.warning("Premissas resetadas para padrões!")
            st.rerun()
        
        st.divider()
        
        st.subheader("📸 Snapshots")
        snapshots = CYCLE_LOCK_MANAGER.list_snapshots()
        if snapshots:
            selected_snapshot = st.selectbox(
                "Restaurar Snapshot",
                options=["Selecione..."] + snapshots,
                key="restore_snapshot",
            )
            if selected_snapshot != "Selecione...":
                if st.button("Restaurar", use_container_width=True):
                    restored = CYCLE_LOCK_MANAGER.restore_snapshot(selected_snapshot)
                    if restored:
                        DEFAULT_SCENARIO.update_from_dict(restored.to_dict())
                        st.success(f"Snapshot {selected_snapshot} restaurado!")
                        st.rerun()
        
        st.divider()
        
        st.subheader("📊 Matriz de Cenários (Edição Rápida)")
        with st.expander("Crescimento Mercado (%)"):
            for year in range(1, 6):
                DEFAULT_SCENARIO.market_growth[year] = st.number_input(
                    f"Ano {year}",
                    value=DEFAULT_SCENARIO.market_growth.get(year, 0.0),
                    step=0.1,
                    format="%.1f",
                    key=f"mg_{year}",
                )
        
        with st.expander("WACC Anual (%)"):
            for year in range(1, 6):
                DEFAULT_SCENARIO.wacc[year] = st.number_input(
                    f"Ano {year}",
                    value=DEFAULT_SCENARIO.wacc.get(year, 0.0),
                    step=0.1,
                    format="%.1f",
                    key=f"wacc_{year}",
                )
        
        with st.expander("Taxa Juros (%)"):
            for year in range(1, 6):
                DEFAULT_SCENARIO.interest_rate[year] = st.number_input(
                    f"Ano {year}",
                    value=DEFAULT_SCENARIO.interest_rate.get(year, 0.0),
                    step=0.25,
                    format="%.2f",
                    key=f"ir_{year}",
                )
        
        with st.expander("IPCA Inflação (%)"):
            for year in range(1, 6):
                DEFAULT_SCENARIO.ipca_inflation[year] = st.number_input(
                    f"Ano {year}",
                    value=DEFAULT_SCENARIO.ipca_inflation.get(year, 0.0),
                    step=0.1,
                    format="%.1f",
                    key=f"ipca_{year}",
                )
        
        with st.expander("Alíquotas ICMS por UF (%)"):
            states = list(DEFAULT_SCENARIO.tax_rates.keys())
            selected_state = st.selectbox("Estado", states, key="tax_state")
            for year in range(1, 6):
                DEFAULT_SCENARIO.set_state_tax_rate(
                    selected_state,
                    year,
                    st.number_input(
                        f"Ano {year}",
                        value=DEFAULT_SCENARIO.get_state_tax_rate(selected_state, year),
                        step=0.1,
                        format="%.1f",
                        key=f"tax_{selected_state}_{year}",
                    ),
                )
    
    return {
        "currency": currency,
        "scale": scale,
        "scenario": DEFAULT_SCENARIO.to_dict(),
    }


def apply_global_conversion(data: Dict[str, Any], currency: Currency, scale: Scale) -> Dict[str, Any]:
    return convert_dict_values(data, Currency.BRL, currency, Scale.UNIT, scale)