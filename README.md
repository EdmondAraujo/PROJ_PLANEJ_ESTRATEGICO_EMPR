# ⛽ Sistema de Planejamento Estratégico de Longo Prazo (5 Anos) - Combustíveis BR

Sistema completo de FP&A para planejamento estratégico de 5 anos no mercado brasileiro de combustíveis, construído em **Python + Streamlit + Pandas + Plotly**.

## 🏗️ Arquitetura do Sistema

```
strategic_planning/
├── app.py                          # Entry point principal
├── requirements.txt                # Dependências
├── config/                         # Configurações e Dicionários de Dados
│   ├── __init__.py
│   ├── scenarios.py                # Matriz de Cenários Estratégicos (Master)
│   ├── chart_of_accounts.py        # Plano de Contas (DRE)
│   └── capex.py                    # CAPEX e Depreciação
├── utils/                          # Motor de Cálculos e Utilitários
│   ├── __init__.py
│   ├── conversions.py              # Conversão Moeda/Escala
│   ├── snapshot.py                 # Trava de Ciclo Anual / Snapshots
│   ├── projection.py               # Projeção Anos 2-5 (Perpetuidade)
│   └── financial_engine.py         # DRE, Balanço, Fluxo de Caixa, Validação
└── components/                     # Interface Streamlit (UI)
    ├── __init__.py
    ├── sidebar.py                  # Configurações Globais (Moeda, Escala, Trava)
    ├── profit_centers.py           # Input Descentralizado por UF
    ├── financial_statements.py     # Demonstrativos Financeiros
    ├── dashboard_eva.py            # Painel EVA
    ├── dashboard_bsc.py            # Balanced Scorecard
    ├── dashboard_fuel.py           # KPIs Combustíveis
    └── dashboard_main.py           # Dashboard Executivo Unificado
```

## 🚀 Instalação e Execução Local

### Pré-requisitos
- Python 3.10+
- pip

### Passos

```bash
# 1. Clone o repositório
git clone <repo-url>
cd strategic_planning

# 2. Crie ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# 3. Instale dependências
pip install -r requirements.txt

# 4. Execute a aplicação
streamlit run app.py
```

A aplicação abrirá em `http://localhost:8501`

## 📊 Dicionário de Dados

### 1. Matriz de Cenários Estratégicos (config/scenarios.py)

| Variável | Tipo | Anos | Descrição |
|----------|------|------|-----------|
| `market_growth` | % a.a. | 1-5 | Crescimento do mercado de combustíveis |
| `wacc` | % a.a. | 1-5 | Weighted Average Cost of Capital |
| `interest_rate` | % a.a. | 1-5 | Taxa de juros (Selic/CDI proxy) |
| `ipca_inflation` | % a.a. | 1-5 | Inflação IPCA projetada |
| `tax_rates[UF]` | % | 1-5 | Alíquota ICMS por estado (SP, RJ, MG, RS, PR, SC, BA, GO, PE, CE) |

**Valores Default (Ano 1 → Ano 5):**
- Market Growth: 3.5% → 2.5%
- WACC: 14.5% → 12.5%
- Taxa Juros: 13.75% → 9.50%
- IPCA: 4.5% → 3.0%
- ICMS SP: 18% (fixo 5 anos)

### 2. Plano de Contas (config/chart_of_accounts.py)

| Código | Conta | Tipo | Fórmula |
|--------|-------|------|---------|
| 1.0 | Receita Bruta | Receita | Σ(1.1 a 1.5) |
| 1.1-1.5 | Vendas por Produto | Receita | Input |
| 2.0 | Deduções | Dedução | Σ(2.1 a 2.4) |
| 2.1 | ICMS | Dedução | Input (variável por UF) |
| 2.2 | PIS/COFINS | Dedução | Input |
| 3.0 | Receita Líquida | Calculado | 1.0 - 2.0 |
| 4.0 | CPV | OPEX | Σ(4.1 a 4.4) |
| 5.0 | Lucro Bruto | Calculado | 3.0 - 4.0 |
| 6.0 | OPEX | OPEX | Σ(6.1 a 6.8) |
| 7.0 | EBITDA | Calculado | 5.0 - 6.0 |
| 8.0 | Depreciação | OPEX | Do módulo CAPEX |
| 9.0 | EBIT | Calculado | 7.0 - 8.0 |
| 10.0 | Resultado Financeiro | OPEX | 10.1 - 10.2 |
| 11.0 | LAIR | Calculado | 9.0 + 10.0 |
| 12.0 | IR/CSLL | OPEX | 12.1 + 12.2 |
| 13.0 | Lucro Líquido | Calculado | 11.0 - 12.0 |
| **NOPAT** | - | Calculado | EBIT × (1 - 34%) |

### 3. CAPEX e Depreciação (config/capex.py)

| Classe de Ativo | Vida Útil (anos) | Valor Residual |
|-----------------|------------------|----------------|
| Equipamentos | 10 | 10% |
| Edifícios | 25 | 5% |
| Veículos | 5 | 15% |
| Móveis | 10 | 5% |
| TI | 5 | 5% |
| Intangíveis | 10 | 0% |
| Benfeitorias | 10 | 0% |

**Método:** Linear (Straight-line)

### 4. Moedas e Escalas (utils/conversions.py)

| Moeda | Símbolo | Taxa vs BRL |
|-------|---------|-------------|
| BRL | R$ | 1.0 |
| USD | US$ | 5.2 |
| EUR | € | 5.7 |

| Escala | Fator | Label |
|--------|-------|-------|
| Unidade | 1 | "" |
| Milhares | 1.000 | " (mil)" |
| Milhões | 1.000.000 | " (mi)" |

## 🔒 Manual de Governança de Instâncias

### Trava de Ciclo Anual (Snapshot/Backup)

O sistema implementa **governança rigorosa** através do `CycleLockManager` (`utils/snapshot.py`):

#### Como Operar

1. **Travar Ciclo Anual** (Sidebar → "Trava de Ciclo Anual"):
   - Selecione o ano (1-5)
   - Clique **"Travar Ciclo"**
   - Sistema cria snapshot imutável com timestamp: `Ciclo_Anual_Ano_{N}_{YYYYMMDD_HHMMSS}`
   - Snapshot inclui: todas as premissas macro, taxas por UF, plano de contas

2. **Restaurar Snapshot** (Sidebar → "Snapshots"):
   - Selecione snapshot na lista
   - Clique **"Restaurar"**
   - Sobrescreve premissas atuais com snapshot selecionado
   - Registra no histórico de auditoria

3. **Resetar Premissas** (Sidebar → "Resetar Premissas"):
   - Retorna todos os valores aos defaults de fábrica
   - Registra ação no histórico

#### Histórico de Auditoria
Cada ação gera entrada em `lock_history`:
```json
{
  "cycle_name": "Ciclo_Anual_Ano_1_20260826_143022",
  "timestamp": "2026-08-26T14:30:22.123456",
  "action": "snapshot_created",
  "data_summary": {
    "market_growth_avg": 3.0,
    "wacc_avg": 13.5,
    "interest_rate_avg": 11.4,
    "ipca_avg": 3.64,
    "states_count": 10
  }
}
```

### Validação Contábil Estrita (Motor de Validação)

O `FinancialEngine` (`utils/financial_engine.py`) executa **validação automática** ao rodar projeção:

#### Regra de Ouro
> **Ativo Total = Passivo Total + Patrimônio Líquido** para **CADA** um dos 5 anos

#### Implementação
```python
def validate_balance_sheet(self, balance_sheet) -> List[str]:
    tolerance = 1.0  # R$ 1,00
    errors = []
    for year in 1..5:
        assets = bs["ativo_total"]
        liab_eq = bs["passivo_pl_total"]
        diff = assets - liab_eq
        if abs(diff) > tolerance:
            errors.append(f"Ano {year}: Diferença = {diff:,.2f}")
    return errors
```

#### Comportamento em Falha
- Se `validation_errors` não vazio → **`st.error` detalhado + `st.stop()`**
- Impede visualização de dashboards com dados inconsistentes
- Usuário deve corrigir premissas (CAPEX, capital de giro, dívida) e re-rodar

### Segurança e Integridade

| Medida | Implementação |
|--------|---------------|
| Imutabilidade Snapshots | `deepcopy` + dicionário separado `SCENARIO_SNAPSHOTS` |
| Auditoria Completa | `lock_history` com timestamp ISO 8601 |
| Validação Hard-stop | `st.stop()` impede continuação com balanço aberto |
| Isolamento de Sessão | `st.session_state` por usuário |
| Conversão Segura | Funções puras sem side-effects em `conversions.py` |

### Fluxo de Trabalho Recomendado

```
1. CONFIGURAR CENÁRIOS (Sidebar)
   ↓
2. INPUT CENTROS DE LUCRO (UF) → "Carregar Template" → "Projetar Anos 2-5"
   ↓
3. DEMONSTRATIVOS FINANCEIROS → Configurar CAPEX/WC/Dívida → "Rodar Projeção Completa"
   ↓ (Se validação falhar → Corrigir → Re-rodar)
4. TRAVAR CICLO ANUAL (Sidebar) → Cria snapshot de governança
   ↓
5. DASHBOARD EXECUTIVO → EVA / BSC / KPIs Combustíveis
   ↓
6. NOVO CICLO → Restaurar Snapshot anterior → Ajustar → Travar Novo Ciclo
```

## 📈 Funcionalidades por Aba

| Aba | Funcionalidade Principal |
|-----|--------------------------|
| **Matriz de Cenários** | Visualização/edição premissas macro + ICMS por UF |
| **Centros de Lucro (UF)** | Input híbrido Ano 1 (Realizado + Planejado) + Projeção 2-5 |
| **Visão Consolidada** | DRE consolidada + spreads implícitos |
| **Demonstrativos Financeiros** | DRE, Balanço, Fluxo Caixa (Indireto), KPIs + Validação |
| **Dashboard Executivo** | EVA, Balanced Scorecard, KPIs Combustíveis (Plotly) |
| **Histórico de Travas** | Auditoria completa de snapshots e restaurações |

## 🎯 KPIs Calculados Automaticamente

### EVA (Economic Value Added)
```
EVA = NOPAT - (Capital Empregado × WACC)
Capital Empregado = Ativo Total - Passivo Circulante
```

### Balanced Scorecard (4 Perspectivas)
- **Financeira:** EVA, ROIC, Margem EBITDA, Margem Líquida, FCF Conversion, Dívida/EBITDA
- **Clientes:** Market Share, Crescimento Volume, Satisfação, Receita/Cliente, Retenção, NPS
- **Processos:** Eficiência, Custo/Litro, Giro Ativo, DSO, Giro Estoque, Incidentes
- **Aprendizado:** Horas Treinamento, Satisfação Colaboradores, Inovação, Adoção Digital, Turnover, Pipeline Liderança

### KPIs Combustíveis
- Volume Empresa vs Mercado (com Market Share)
- Mix de Produtos (Gasolina, Etanol, Diesel, GNV)
- Análise Regional por UF (Heatmap, Ranking, CAGR)
- Rentabilidade por Produto (Margem, Preço vs Custo, Contribuição)

---

**Desenvolvido para FP&A Master - Mercado Brasileiro de Combustíveis** 🇧🇷