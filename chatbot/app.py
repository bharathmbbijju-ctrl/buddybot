import streamlit as st
from google import genai

st.title("🤖 BuddyBot AI")

key = st.sidebar.text_input("Gemini API key", type="password")
if not key:
    st.info("👈 Paste your API key in the sidebar to start")
    st.stop()

if "bot" not in st.session_state:
    st.session_state.client = genai.Client(api_key=key)
    st.session_state.bot = st.session_state.client.chats.create(model="gemini-3.5-flash-lite")
    st.session_state.history = []

for role, text in st.session_state.history:
    st.chat_message(role).write(text)

message = st.chat_input("Ask me anything...")
if message:
    st.chat_message("user").write(message)
    try:
        with st.spinner("Thinking..."):
            answer = st.session_state.bot.send_message(message).text
        st.chat_message("assistant").write(answer)
        st.session_state.history += [("user", message), ("assistant", answer)]
    except Exception:
        st.warning("The AI couldn't reply. Please try again in a minute.")
