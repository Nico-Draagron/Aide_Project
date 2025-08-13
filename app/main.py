import streamlit as st
from app.config import APP_CONFIG

st.set_page_config(page_title=APP_CONFIG['title'], layout="wide")
st.title(APP_CONFIG['title'])
st.write("Bem-vindo ao AIDE Project!")
# ... mais código Streamlit ...
