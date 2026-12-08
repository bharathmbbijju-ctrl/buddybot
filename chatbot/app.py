import base64
import io

import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS

st.set_page_config(page_title="Cosmo Study Buddy", page_icon="🚀")

# Space theme
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700&display=swap');
.stApp {
    background-color: #070b24;
    background-image:
        radial-gradient(1.5px 1.5px at 20px 30px, #fff, transparent),
        radial-gradient(1px 1px at 90px 120px, #bcd4ff, transparent),
        radial-gradient(2px 2px at 160px 60px, #ffe9a8, transparent);
    background-size: 200px 200px, 170px 170px, 310px 310px;
    animation: drift 60s linear infinite;
}
@keyframes drift {
    to { background-position: 200px 400px, -170px 340px, 310px 620px; }
}
[data-testid="stHeader"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stSidebar"] { background: #120f33; }
h1 { font-family: 'Orbitron', sans-serif; color: #8be9ff;
     text-shadow: 0 0 18px #6a5cff; }
.stApp p, .stApp li, .stApp label { color: #eef0ff; }
[data-testid="stChatMessage"] {
    background: rgba(40, 32, 95, 0.85);
    border: 1px solid #6a5cff;
    border-radius: 16px;
}
.stButton button { background: #2b2170; border: 1px solid #8be9ff; }
</style>
""", unsafe_allow_html=True)

st.title("🚀 Cosmo Study Buddy")
st.caption("Your study companion among the stars. Try: Quiz me on Python")

face = st.empty()


def robot(mode="idle", seconds=0):
    """Draw the robot. mode: idle, thinking or talking."""
    glow = {"idle": "#8be9ff", "thinking": "#ffd866", "talking": "#7dffa8"}[mode]
    times = int(seconds / 0.4) + 1
    mouth = (f'<rect x="100" y="118" width="40" height="6" rx="3" fill="{glow}">'
             + (f'<animate attributeName="height" values="4;20;8;16;4" dur="0.4s" '
                f'repeatCount="{times}"/>' if mode == "talking" else "")
             + "</rect>")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 250">
<ellipse cx="120" cy="238" rx="60" ry="8" fill="{glow}" opacity=".3"/>
<g><animateTransform attributeName="transform" type="translate"
 values="0 0;0 -8;0 0" dur="3s" repeatCount="indefinite"/>
<path d="M120 40V18" stroke="#aab4e8" stroke-width="5"/>
<circle cx="120" cy="14" r="9" fill="{glow}"><animate attributeName="opacity"
 values="1;.2;1" dur="1s" repeatCount="indefinite"/></circle>
<rect x="38" y="70" width="18" height="46" rx="9" fill="#6a5cff"/>
<rect x="184" y="70" width="18" height="46" rx="9" fill="#6a5cff"/>
<rect x="52" y="40" width="136" height="108" rx="38" fill="#dfe4ff"/>
<rect x="68" y="58" width="104" height="76" rx="24" fill="#10143a"/>
<g fill="{glow}"><ellipse cx="97" cy="88" rx="10" ry="12"><animate attributeName="ry"
 values="12;12;1;12" keyTimes="0;.92;.96;1" dur="4s" repeatCount="indefinite"/></ellipse>
<ellipse cx="143" cy="88" rx="10" ry="12"><animate attributeName="ry"
 values="12;12;1;12" keyTimes="0;.92;.96;1" dur="4s" repeatCount="indefinite"/></ellipse></g>
{mouth}
<rect x="76" y="156" width="88" height="62" rx="24" fill="#b9c2f5"/>
<circle cx="120" cy="187" r="14" fill="#10143a"/>
<circle cx="120" cy="187" r="8" fill="{glow}"/>
<rect x="48" y="164" width="20" height="42" rx="10" fill="#6a5cff"/>
<rect x="172" y="164" width="20" height="42" rx="10" fill="#6a5cff"/></g></svg>"""
    data = base64.b64encode(svg.encode()).decode()
    face.markdown(f'<div style="text-align:center"><img width="220" '
                  f'src="data:image/svg+xml;base64,{data}"></div>',
                  unsafe_allow_html=True)


robot()
# Use the saved key on your laptop, otherwise ask for it
try:
    key = st.secrets["GEMINI_API_KEY"]
except Exception:
    key = st.sidebar.text_input("Gemini API key", type="password")
if not key:
    st.info("🛰️ Paste your API key in the sidebar to launch")
    st.stop()


avatars = {"user": "🧑‍🚀", "assistant": "🤖"}


def new_chat():
    st.session_state.client = genai.Client(api_key=key)
    st.session_state.bot = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        config={
            "system_instruction": "You are a friendly study buddy for engineering "
            "students. Explain in simple words with one example. "
            "If asked for a quiz, ask one question at a time. "
            "Keep answers short, because they are read aloud. "
            "If you get audio, reply to what the person says."
        },
    )
    st.session_state.history = []
    st.session_state.last_picture = None
    st.session_state.key = key


# Start a chat the first time, or when the key changes
if st.session_state.get("key") != key:
    new_chat()

if st.sidebar.button("🌠 New chat"):
    new_chat()

for role, text in st.session_state.history:
    st.chat_message(role, avatar=avatars[role]).write(text)

voice = st.sidebar.audio_input("🎙️ Talk to Cosmo")
typed = st.chat_input("Send a message to mission control...")

picture = st.sidebar.file_uploader("🖼️ Add an image", type=["png", "jpg", "jpeg"])
if st.sidebar.toggle("📷 Use camera"):
    picture = st.sidebar.camera_input("Take a photo") or picture
if picture:
    st.sidebar.image(picture, caption="Now type or say your question")

content, shown = typed, typed
# Send each new recording only once
if not typed and voice and st.session_state.get("last_voice") != voice.getvalue():
    st.session_state.last_voice = voice.getvalue()
    content = [types.Part.from_bytes(data=voice.getvalue(), mime_type="audio/wav")]
    shown = "🎙️ Voice message"

if content:
    # Attach a new picture to this question
    new_picture = picture and st.session_state.get("last_picture") != picture.getvalue()
    if new_picture:
        image = types.Part.from_bytes(data=picture.getvalue(), mime_type=picture.type)
        content = [image] + (content if isinstance(content, list) else [content])
        shown = "🖼️ " + shown
    st.chat_message("user", avatar=avatars["user"]).write(shown)
    try:
        robot("thinking")
        with st.spinner("Thinking..."):
            answer = st.session_state.bot.send_message(content).text
        st.chat_message("assistant", avatar=avatars["assistant"]).write(answer)
        st.session_state.history += [("user", shown), ("assistant", answer)]
        if new_picture:
            st.session_state.last_picture = picture.getvalue()
    except Exception as error:
        print(error)  # shows the details in the terminal or Manage app logs
        st.warning("No reply. Check your API key, or try again in a minute.")
        robot()
        st.stop()

    robot()
    # Speak the answer
    try:
        speech = io.BytesIO()
        clean = answer.replace("*", "").replace("#", "").replace("`", "")
        gTTS(clean).write_to_fp(speech)
        st.audio(speech.getvalue(), format="audio/mp3", autoplay=True)
        robot("talking", len(clean.split()) / 2.5)
    except Exception as error:
        print(error)
        st.warning("The voice is unavailable right now. Read the answer instead.")
