import streamlit as st

def chat_interface():
    st.subheader("Chat")
    user_input = st.text_input("Digite sua mensagem:")
    if user_input:
        st.write(f"Você: {user_input}")
# ... mais lógica de chat ...
