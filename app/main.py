"""
AIDE - Assistente Inteligente para Dados do Setor Elétrico
Aplicação principal Streamlit
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Configurações da página (deve ser a primeira chamada Streamlit)
st.set_page_config(
    page_title="AIDE - Assistente ONS",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/seu-usuario/aide",
        "Report a bug": "https://github.com/seu-usuario/aide/issues",
        "About": "AIDE - Assistente Inteligente para Dados do Setor Elétrico",
    },
)

# Imports locais (após set_page_config)
from app.config import settings
from components.chat import render_chat_interface
from components.metrics import render_metrics_dashboard
from components.sidebar import render_sidebar
from components.visualizations import render_visualizations
from services.ai_service import get_ai_service, process_query_sync
from services.data_service import DataService
from services.ons_service import ONSService
from utils.helpers import format_currency, format_number, format_percentage
from utils.logger import get_logger

# Inicializar logger
logger = get_logger(__name__)


# CSS customizado
def load_custom_css():
    """Carrega CSS customizado"""
    st.markdown(
        """
    <style>
    /* Tema principal */
    .main {
        padding-top: 0rem;
    }
    
    /* Chat container */
    .chat-container {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    
    /* Mensagens */
    .user-message {
        background-color: #007bff;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        max-width: 70%;
        margin-left: auto;
    }
    
    .assistant-message {
        background-color: #e9ecef;
        color: #333;
        padding: 0.5rem 1rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        max-width: 70%;
    }
    
    /* Métricas */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
    }
    
    /* Botões */
    .stButton > button {
        background-color: #28a745;
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        transition: all 0.3s;
    }
    
    .stButton > button:hover {
        background-color: #218838;
        transform: translateY(-2px);
    }
    
    /* Sidebar */
    .css-1d391kg {
        background-color: #f8f9fa;
    }
    
    /* Títulos */
    h1 {
        color: #2c3e50;
        border-bottom: 3px solid #3498db;
        padding-bottom: 10px;
    }
    
    h2 {
        color: #34495e;
        margin-top: 2rem;
    }
    
    /* Info boxes */
    .info-box {
        background-color: #d1ecf1;
        border-left: 4px solid #0c5460;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    
    /* Success boxes */
    .success-box {
        background-color: #d4edda;
        border-left: 4px solid #155724;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    
    /* Warning boxes */
    .warning-box {
        background-color: #fff3cd;
        border-left: 4px solid #856404;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    
    /* Animações */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .fade-in {
        animation: fadeIn 0.5s ease-in;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )


def initialize_session_state():
    """Inicializa variáveis de sessão"""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
        logger.info(f"New session started: {st.session_state.session_id}")

    if "messages" not in st.session_state:
        st.session_state.messages = []
        # Mensagem de boas-vindas
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": """👋 Olá! Eu sou o AIDE, seu assistente inteligente para dados do setor elétrico brasileiro.
            
Posso ajudá-lo a:
- 📊 Analisar dados de consumo e geração de energia
- 🗺️ Comparar informações entre regiões
- 📈 Identificar tendências e padrões
- 💡 Gerar insights sobre o mercado elétrico

**Como posso ajudá-lo hoje?**

Exemplos de perguntas:
- "Qual foi o consumo de energia no Sudeste nos últimos 3 meses?"
- "Compare a geração solar e eólica no Nordeste"
- "Mostre a evolução do PLD nas últimas semanas"
- "Como estão os níveis dos reservatórios?"
            """,
            }
        )

    if "current_data" not in st.session_state:
        st.session_state.current_data = None

    if "current_chart" not in st.session_state:
        st.session_state.current_chart = None

    if "query_history" not in st.session_state:
        st.session_state.query_history = []

    if "ai_service" not in st.session_state:
        st.session_state.ai_service = get_ai_service()

    if "data_service" not in st.session_state:
        st.session_state.data_service = DataService()

    if "ons_service" not in st.session_state:
        st.session_state.ons_service = ONSService()


def render_header():
    """Renderiza cabeçalho da aplicação"""
    col1, col2, col3 = st.columns([1, 3, 1])

    with col1:
        st.image("assets/images/logo.png", width=100, use_container_width=False)

    with col2:
        st.markdown(
            """
        # ⚡ AIDE - Assistente Inteligente para Dados do Setor Elétrico
        *Democratizando o acesso aos dados do Operador Nacional do Sistema Elétrico*
        """
        )

    with col3:
        # Status da conexão
        if st.session_state.ai_service:
            st.success("🟢 Online")
        else:
            st.error("🔴 Offline")

        # Botão de configurações
        if st.button("⚙️ Configurações"):
            st.session_state.show_settings = not st.session_state.get(
                "show_settings", False
            )


def process_user_query(query: str):
    """Processa query do usuário"""
    try:
        # Adicionar mensagem do usuário
        st.session_state.messages.append({"role": "user", "content": query})

        # Adicionar à história
        st.session_state.query_history.append(
            {"timestamp": datetime.now(), "query": query}
        )

        # Mostrar loading
        with st.spinner("🤔 Analisando sua pergunta..."):
            # Obter contexto
            context = {
                "available_datasets": [
                    "carga-energia",
                    "geracao-fonte",
                    "intercambio",
                    "pld",
                    "reservatorios",
                ],
                "date_range": "últimos 12 meses",
                "session_id": st.session_state.session_id,
            }

            # Processar com IA
            response = process_query_sync(query, context)

            if response.success:
                # Adicionar resposta da IA
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": response.content or "Processando dados...",
                    }
                )

                # Se houver SQL, executar
                if response.sql_query:
                    with st.spinner("📊 Buscando dados..."):
                        data = st.session_state.data_service.execute_query(
                            response.sql_query
                        )
                        st.session_state.current_data = data

                # Se houver configuração de gráfico, salvar
                if response.chart_config:
                    st.session_state.current_chart = response.chart_config

                # Adicionar insights
                if response.insights:
                    insights_text = "\n\n**💡 Insights:**\n" + "\n".join(
                        [f"• {insight}" for insight in response.insights]
                    )
                    st.session_state.messages[-1]["content"] += insights_text

                # Log sucesso
                logger.info(
                    f"Query processed successfully",
                    session_id=st.session_state.session_id,
                    provider=response.provider,
                    tokens=response.tokens_used,
                )
            else:
                # Erro no processamento
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"❌ Desculpe, ocorreu um erro ao processar sua pergunta: {response.error}\n\nPor favor, tente reformular ou seja mais específico.",
                    }
                )

                logger.error(
                    f"Query processing failed",
                    session_id=st.session_state.session_id,
                    error=response.error,
                )

    except Exception as e:
        logger.error(f"Unexpected error processing query", error=str(e))
        st.session_state.messages.append(
            {"role": "assistant", "content": f"❌ Erro inesperado: {str(e)}"}
        )


def render_chat_area():
    """Renderiza área de chat"""
    # Container para mensagens
    chat_container = st.container()

    with chat_container:
        # Mostrar histórico de mensagens
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    # Input do usuário
    if prompt := st.chat_input("Digite sua pergunta sobre dados do setor elétrico..."):
        process_user_query(prompt)
        st.rerun()


def render_data_visualization():
    """Renderiza visualizações de dados"""
    if st.session_state.current_data is not None and st.session_state.current_chart:
        st.markdown("### 📊 Visualização dos Dados")

        chart_config = st.session_state.current_chart
        data = st.session_state.current_data

        # Criar DataFrame se necessário
        if isinstance(data, list) and data:
            df = pd.DataFrame(data)
        elif isinstance(data, pd.DataFrame):
            df = data
        else:
            st.warning("Formato de dados não reconhecido para visualização")
            return

        # Renderizar baseado no tipo de gráfico
        chart_type = chart_config.get("type", "table")

        try:
            if chart_type == "timeseries":
                fig = px.line(
                    df,
                    x=chart_config.get("x_axis", df.columns[0]),
                    y=chart_config.get("y_axis", df.columns[1]),
                    title=chart_config.get("title", "Série Temporal"),
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "bar":
                fig = px.bar(
                    df,
                    x=chart_config.get("x_axis", df.columns[0]),
                    y=chart_config.get("y_axis", df.columns[1]),
                    title=chart_config.get("title", "Gráfico de Barras"),
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "pie":
                fig = px.pie(
                    df,
                    values=chart_config.get("values", df.columns[1]),
                    names=chart_config.get("names", df.columns[0]),
                    title=chart_config.get("title", "Gráfico de Pizza"),
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "scatter":
                fig = px.scatter(
                    df,
                    x=chart_config.get("x_axis", df.columns[0]),
                    y=chart_config.get("y_axis", df.columns[1]),
                    title=chart_config.get("title", "Gráfico de Dispersão"),
                )
                st.plotly_chart(fig, use_container_width=True)

            elif chart_type == "heatmap":
                fig = go.Figure(
                    data=go.Heatmap(
                        z=df.values, x=df.columns, y=df.index, colorscale="Viridis"
                    )
                )
                fig.update_layout(title=chart_config.get("title", "Mapa de Calor"))
                st.plotly_chart(fig, use_container_width=True)

            else:  # table
                st.dataframe(df, use_container_width=True)

            # Opções de export
            col1, col2, col3 = st.columns(3)
            with col1:
                csv = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "📥 Download CSV",
                    csv,
                    "dados_aide.csv",
                    "text/csv",
                    key="download-csv",
                )

            with col2:
                if st.button("📊 Nova Visualização"):
                    st.session_state.show_viz_options = True

            with col3:
                if st.button("🔄 Atualizar Dados"):
                    st.rerun()

        except Exception as e:
            st.error(f"Erro ao criar visualização: {str(e)}")
            st.dataframe(df, use_container_width=True)


def render_metrics_summary():
    """Renderiza resumo de métricas"""
    st.markdown("### 📈 Métricas Principais")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Consultas Hoje",
            value=len(st.session_state.query_history),
            delta="+2 vs ontem",
        )

    with col2:
        st.metric(label="Datasets Ativos", value="5", delta="100%")

    with col3:
        st.metric(label="Tempo Médio", value="2.3s", delta="-0.5s")

    with col4:
        st.metric(label="Taxa de Sucesso", value="95%", delta="+5%")


def render_sidebar():
    """Renderiza sidebar"""
    with st.sidebar:
        st.markdown("## 🎯 Menu de Navegação")

        # Tabs de navegação
        tab = st.radio(
            "Escolha uma opção:",
            ["💬 Chat", "📊 Dashboards", "📚 Datasets", "📈 Análises", "❓ Ajuda"],
            label_visibility="collapsed",
        )

        st.divider()

        if tab == "💬 Chat":
            st.markdown("### 💬 Opções do Chat")

            # Limpar conversa
            if st.button("🗑️ Limpar Conversa"):
                st.session_state.messages = []
                st.session_state.current_data = None
                st.session_state.current_chart = None
                st.rerun()

            # Histórico
            if st.session_state.query_history:
                st.markdown("### 📜 Histórico Recente")
                for i, item in enumerate(st.session_state.query_history[-5:]):
                    st.text(f"{i+1}. {item['query'][:30]}...")

        elif tab == "📊 Dashboards":
            st.markdown("### 📊 Dashboards Disponíveis")
            dashboard_type = st.selectbox(
                "Selecione:",
                [
                    "Visão Geral",
                    "Consumo Regional",
                    "Geração por Fonte",
                    "Preços PLD",
                    "Reservatórios",
                ],
            )

            if st.button("Abrir Dashboard"):
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Abrindo dashboard: {dashboard_type}",
                    }
                )
                st.rerun()

        elif tab == "📚 Datasets":
            st.markdown("### 📚 Datasets ONS")

            datasets = [
                {
                    "nome": "Carga de Energia",
                    "status": "🟢 Online",
                    "registros": "1.2M",
                },
                {
                    "nome": "Geração por Fonte",
                    "status": "🟢 Online",
                    "registros": "850K",
                },
                {
                    "nome": "Intercâmbio Regional",
                    "status": "🟢 Online",
                    "registros": "450K",
                },
                {"nome": "Preço PLD", "status": "🟢 Online", "registros": "320K"},
                {"nome": "Reservatórios", "status": "🟢 Online", "registros": "180K"},
            ]

            for ds in datasets:
                with st.expander(f"{ds['nome']} {ds['status']}"):
                    st.text(f"Registros: {ds['registros']}")
                    st.text(f"Última atualização: Hoje")
                    if st.button(f"Explorar", key=f"explore_{ds['nome']}"):
                        query = f"Mostre dados recentes de {ds['nome'].lower()}"
                        process_user_query(query)
                        st.rerun()

        elif tab == "📈 Análises":
            st.markdown("### 📈 Análises Rápidas")

            analises = [
                "Tendência de Consumo Mensal",
                "Comparação Regional",
                "Mix de Geração Atual",
                "Evolução do PLD",
                "Status dos Reservatórios",
            ]

            selected = st.selectbox("Escolha uma análise:", analises)

            if st.button("Executar Análise"):
                query_map = {
                    "Tendência de Consumo Mensal": "Mostre a tendência de consumo de energia nos últimos 12 meses",
                    "Comparação Regional": "Compare o consumo de energia entre as regiões do Brasil",
                    "Mix de Geração Atual": "Qual é o mix de geração de energia atual por fonte?",
                    "Evolução do PLD": "Como está a evolução do PLD nas últimas semanas?",
                    "Status dos Reservatórios": "Qual o status atual dos reservatórios?",
                }
                process_user_query(query_map[selected])
                st.rerun()

        else:  # Ajuda
            st.markdown("### ❓ Ajuda e Suporte")

            with st.expander("Como usar o AIDE?"):
                st.markdown(
                    """
                1. Digite sua pergunta no chat
                2. O AIDE irá analisar e buscar os dados
                3. Visualize os resultados em gráficos
                4. Exporte os dados se necessário
                """
                )

            with st.expander("Exemplos de Perguntas"):
                st.markdown(
                    """
                - Qual o consumo de energia hoje?
                - Compare geração solar vs eólica
                - Mostre o PLD da última semana
                - Como estão os reservatórios do Sudeste?
                - Qual região consome mais energia?
                """
                )

            with st.expander("Sobre o AIDE"):
                st.markdown(
                    """
                **AIDE** - Assistente Inteligente para Dados do Setor Elétrico
                
                Versão: 1.0.0
                Desenvolvido para democratizar o acesso aos dados do ONS
                
                Tecnologias:
                - IA: DeepSeek, Claude, OpenAI
                - Dados: Portal ONS
                - Interface: Streamlit
                """
                )

        # Footer do sidebar
        st.divider()
        st.caption(f"Sessão: {st.session_state.session_id[:8]}...")
        st.caption(f"© 2024 AIDE Project")


def main():
    """Função principal"""
    # Carregar CSS customizado
    load_custom_css()

    # Inicializar estado da sessão
    initialize_session_state()

    # Renderizar header
    render_header()

    # Layout principal
    col1, col2 = st.columns([2, 1])

    with col1:
        # Área de chat
        st.markdown("### 💬 Assistente")
        render_chat_area()

        # Visualizações
        if st.session_state.current_data is not None:
            render_data_visualization()

    with col2:
        # Métricas e informações
        render_metrics_summary()

        # Sugestões de perguntas
        st.markdown("### 💡 Sugestões")
        suggestions = [
            "Consumo de energia hoje",
            "Geração solar no Nordeste",
            "Comparar regiões",
            "Evolução do PLD",
            "Status dos reservatórios",
        ]

        for suggestion in suggestions:
            if st.button(suggestion, key=f"sugg_{suggestion}"):
                process_user_query(suggestion)
                st.rerun()

    # Renderizar sidebar
    render_sidebar()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        st.error(f"Erro na aplicação: {str(e)}")
        st.info("Por favor, recarregue a página ou contate o suporte.")
