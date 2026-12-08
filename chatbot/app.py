import streamlit as st
from google import genai

st.set_page_config(page_title="Study Buddy", page_icon="📚")
st.title("📚 Study Buddy AI")
st.caption("Ask a doubt, or type: Quiz me on Python")

key = st.sidebar.text_input("Gemini API key", type="password")
if not key:
    st.info("👈 Paste your API key in the sidebar to start")
    st.stop()


def new_chat():
    st.session_state.client = genai.Client(api_key=key)
    st.session_state.bot = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        config={
            "system_instruction": "You are a friendly study buddy for engineering "
            "students. Explain in simple words with one example. "
            "If asked for a quiz, ask one question at a time."
        },
    )
    st.session_state.history = []
    st.session_state.key = key


# Start a chat the first time, or when the key changes
if st.session_state.get("key") != key:
    new_chat()

if st.sidebar.button("🗑️ New chat"):
    new_chat()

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
    except Exception as error:
        print(error)  # shows the details in the terminal or Manage app logs
        st.warning("No reply. Check your API key, or try again in a minute.")
