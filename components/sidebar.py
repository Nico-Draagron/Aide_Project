import streamlit as st

def sidebar_metrics():
    st.sidebar.header("Métricas")
    st.sidebar.metric("Usuários", 120)
    st.sidebar.metric("Consultas", 350)
# ... mais métricas ...
