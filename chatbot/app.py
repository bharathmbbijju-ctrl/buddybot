import base64
import io
import os
import sqlite3
import time

import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS


DB_FILE = "chat.db"  # the database is this one file


def run(sql, args=(), fetch=False):
    """Run one SQL command on the database. Creates the table if needed."""
    con = sqlite3.connect(DB_FILE)
    try:
        with con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS messages ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "username TEXT, role TEXT, text TEXT, "
                "created TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            cursor = con.execute(sql, args)
            return cursor.fetchall() if fetch else None
    finally:
        con.close()


# Mini game shown while the AI is thinking
GAME = """
<style>
body { margin: 0; font-family: sans-serif; color: #eef0ff; text-align: center; }
canvas { display: block; margin: 0 auto; width: 100%; border-radius: 16px;
         border: 1px solid #8be9ff; background: rgba(12, 10, 50, .85);
         cursor: crosshair; touch-action: manipulation; }
#hud { padding: 6px; font-size: 15px; }
</style>
<div id="hud">☄️ Click the asteroids while Cosmo thinks! Score: <b id="s">0</b></div>
<canvas id="c" height="230"></canvas>
<script>
const c = document.getElementById('c'), g = c.getContext('2d');
c.width = 640;
let score = 0, rocks = [], pops = [];
function spawn() {
  rocks.push({x: 30 + Math.random() * 580, y: -20, r: 16 + Math.random() * 14,
              v: 1 + Math.random() * 1.5 + score * 0.04});
}
c.addEventListener('pointerdown', e => {
  const b = c.getBoundingClientRect();
  const px = (e.clientX - b.left) * c.width / b.width;
  const py = (e.clientY - b.top) * c.height / b.height;
  for (let i = rocks.length - 1; i >= 0; i--) {
    const k = rocks[i];
    if (Math.hypot(px - k.x, py - k.y) < k.r + 10) {
      rocks.splice(i, 1); pops.push({x: k.x, y: k.y, t: 14});
      score++; document.getElementById('s').textContent = score; break;
    }
  }
});
setInterval(spawn, 750);
function loop() {
  g.clearRect(0, 0, c.width, c.height);
  g.textAlign = 'center'; g.textBaseline = 'middle';
  for (const k of rocks) {
    k.y += k.v; g.font = (k.r * 2) + 'px serif'; g.fillText('☄️', k.x, k.y);
  }
  rocks = rocks.filter(k => k.y < c.height + 30);
  for (const p of pops) {
    g.font = '30px serif'; g.globalAlpha = p.t / 14; g.fillText('💥', p.x, p.y); p.t--;
  }
  g.globalAlpha = 1; pops = pops.filter(p => p.t > 0);
  requestAnimationFrame(loop);
}
loop();
</script>
"""

def show_game():
    """Show the game. Newer Streamlit uses st.iframe, older uses components.html."""
    try:
        st.iframe(GAME.strip(), height=290)
    except Exception:
        import streamlit.components.v1 as components
        components.html(GAME, height=290)


st.set_page_config(page_title="Cosmo Study Buddy", page_icon="🚀")

# Space theme
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&display=swap');
.stApp {
    background-color: #050818;
    background-image:
        radial-gradient(1.5px 1.5px at 20px 30px, #fff, transparent),
        radial-gradient(1px 1px at 90px 120px, #bcd4ff, transparent),
        radial-gradient(2px 2px at 160px 60px, #ffe9a8, transparent),
        radial-gradient(ellipse at 12% 18%, rgba(106, 92, 255, .38), transparent 55%),
        radial-gradient(ellipse at 88% 78%, rgba(255, 92, 200, .24), transparent 55%);
    background-size: 200px 200px, 170px 170px, 310px 310px, 100% 100%, 100% 100%;
    background-position: 0 0, 0 0, 0 0, 0 0, 0 0;
    animation: drift 60s linear infinite;
}
@keyframes drift {
    to { background-position: 200px 400px, -170px 340px, 310px 620px, 0 0, 0 0; }
}
.stApp::before {
    content: ""; position: fixed; top: 8%; left: -10%; width: 150px; height: 2px;
    background: linear-gradient(90deg, transparent, #fff);
    pointer-events: none; z-index: 0; opacity: 0;
    animation: shoot 8s ease-in infinite;
}
@keyframes shoot {
    0% { transform: translate(0, 0) rotate(24deg); opacity: 0; }
    4% { opacity: 1; }
    18% { transform: translate(1100px, 500px) rotate(24deg); opacity: 0; }
    100% { opacity: 0; }
}
[data-testid="stHeader"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #17124a, #0b0a26);
    border-right: 1px solid rgba(139, 233, 255, .25);
}
h1 {
    font-family: 'Orbitron', sans-serif; font-weight: 900; text-align: center;
    background: linear-gradient(90deg, #8be9ff, #a78bfa, #ff7ad9, #8be9ff);
    background-size: 300% 100%;
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shine 6s linear infinite;
}
@keyframes shine { to { background-position: 300% 0; } }
.stApp p, .stApp li, .stApp label { color: #eef0ff; }
[data-testid="stCaptionContainer"] { text-align: center; }
[data-testid="stChatMessage"] {
    background: rgba(32, 26, 90, .55);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(139, 233, 255, .35);
    border-radius: 18px;
    box-shadow: 0 0 22px rgba(106, 92, 255, .35);
}
[data-testid="stChatInput"] {
    border-radius: 24px;
    box-shadow: 0 0 20px rgba(139, 233, 255, .35);
}
.stButton button {
    background: linear-gradient(90deg, #3b2bb5, #8a3fe0);
    border: 1px solid #8be9ff; border-radius: 999px; color: #fff;
    transition: .2s;
}
.stButton button:hover {
    transform: translateY(-2px) scale(1.04);
    box-shadow: 0 0 18px #8be9ff; border-color: #fff;
}
.rocket {
    position: fixed; left: 50%; bottom: -80px; font-size: 52px; z-index: 50;
    filter: drop-shadow(0 0 14px #ff9a4d);
    animation: launch 1.8s ease-in infinite;
}
@keyframes launch {
    0% { transform: translate(-50%, 0) rotate(0deg); opacity: 1; }
    100% { transform: translate(-50%, -115vh) rotate(0deg); opacity: .2; }
}
.meme {
    position: fixed; right: 30px; bottom: 100px; width: 170px; z-index: 60;
    border-radius: 16px; border: 2px solid #8be9ff;
    box-shadow: 0 0 22px rgba(139, 233, 255, .6);
    animation: wobble .6s ease-in-out infinite alternate;
}
@keyframes wobble {
    from { transform: rotate(-6deg) translateY(0); }
    to { transform: rotate(6deg) translateY(-14px); }
}
.bubble {
    position: fixed; right: 215px; bottom: 175px; z-index: 61;
    background: #ffffff; color: #10143a; font-weight: 700; font-size: 18px;
    padding: 8px 16px; border-radius: 18px;
    box-shadow: 0 0 16px rgba(139, 233, 255, .6);
    animation: pop .6s ease-in-out infinite alternate;
}
.bubble::after {
    content: ""; position: absolute; right: -10px; bottom: 10px;
    border: 8px solid transparent; border-left-color: #ffffff;
}
@keyframes pop { from { transform: scale(1); } to { transform: scale(1.08); } }
.stage { position: relative; width: 300px; height: 290px; margin: 0 auto; }
.stage img { position: absolute; left: 40px; top: 20px; width: 220px; z-index: 2; }
.ring {
    position: absolute; border-radius: 50%;
    border: 1px dashed rgba(139, 233, 255, .4);
    animation: spin 14s linear infinite;
}
.ring.r1 { width: 290px; height: 290px; left: 5px; top: 0; }
.ring.r2 { width: 220px; height: 220px; left: 40px; top: 35px;
           animation-duration: 9s; animation-direction: reverse; }
.planet { position: absolute; top: -9px; left: 50%; width: 18px; height: 18px;
          border-radius: 50%; background: radial-gradient(circle at 30% 30%, #ffb86b, #c2410c);
          box-shadow: 0 0 14px #ff9a4d; }
.r2 .planet { width: 12px; height: 12px; top: -6px;
              background: radial-gradient(circle at 30% 30%, #9ff0ff, #2563eb);
              box-shadow: 0 0 12px #5eead4; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
""", unsafe_allow_html=True)

st.title("COSMO STUDY BUDDY")
st.caption("🚀 Your AI companion among the stars · ask by text, voice or photo")

face = st.empty()


def load_meme():
    """Find your meme: any file starting with 'sheru' (gif, png, jpg, jpeg, webp)."""
    folder = os.path.dirname(os.path.abspath(__file__))
    for name in sorted(os.listdir(folder)):
        low = name.lower()
        if low.startswith("sheru") and low.endswith((".gif", ".png", ".jpg", ".jpeg", ".webp")):
            kind = low.rsplit(".", 1)[-1].replace("jpg", "jpeg")
            data = base64.b64encode(open(os.path.join(folder, name), "rb").read()).decode()
            return f'<img class="meme" src="data:image/{kind};base64,{data}">' \
                   '<div class="bubble">Hi buddy! 👋</div>'
    return ""  # no file found: the app works without the meme


MEME = load_meme()
st.sidebar.caption("✅ Meme loaded" if MEME else "❌ Meme file not found")


def typewriter(text):
    """Show the answer word by word."""
    for word in text.split(" "):
        yield word + " "
        time.sleep(0.03)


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
<rect x="172" y="164" width="20" height="42" rx="10" fill="#6a5cff"><animateTransform attributeName="transform" type="rotate" values="0 182 170;-35 182 170;0 182 170" dur="1.2s" repeatCount="indefinite"/></rect></g></svg>"""
    data = base64.b64encode(svg.encode()).decode()
    face.markdown('<div class="stage"><div class="ring r1"><span class="planet">'
                  '</span></div><div class="ring r2"><span class="planet"></span>'
                  f'</div><img src="data:image/svg+xml;base64,{data}"></div>',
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


username = st.sidebar.text_input("👤 Your name (to save your chats)").strip().lower()
if not username:
    st.sidebar.caption("No name = chats are not saved")


def new_chat(load=True):
    saved = []
    if load and username:  # bring back the last 40 saved messages
        saved = run(
            "SELECT role, text FROM (SELECT id, role, text FROM messages "
            "WHERE username = ? ORDER BY id DESC LIMIT 40) ORDER BY id",
            (username,), fetch=True)
    old = [types.Content(role="user" if r == "user" else "model",
                         parts=[types.Part(text=t)]) for r, t in saved]
    st.session_state.client = genai.Client(api_key=key)
    st.session_state.bot = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        history=old,
        config={
            "system_instruction": "You are a friendly study buddy for engineering "
            "students. Explain in simple words with one example. "
            "If asked for a quiz, ask one question at a time. "
            "Keep answers short, because they are read aloud. "
            "If you get audio, reply to what the person says."
        },
    )
    st.session_state.history = [(r, t) for r, t in saved]
    st.session_state.last_picture = None
    st.session_state.key = key
    st.session_state.user = username


# Start a chat the first time, or when the key or the name changes
if st.session_state.get("key") != key or st.session_state.get("user") != username:
    new_chat()

if st.sidebar.button("🌠 New chat"):
    new_chat(load=False)  # a fresh screen; your saved chats stay in the database

if username and st.sidebar.button("🗑️ Delete my saved chats"):
    run("DELETE FROM messages WHERE username = ?", (username,))
    new_chat(load=False)

st.sidebar.markdown("### 📜 My questions")
questions_box = st.sidebar.empty()


def show_questions():
    """List every question asked, newest first, in the left sidebar."""
    if username:
        rows = run("SELECT text FROM messages WHERE username = ? AND role = 'user' "
                   "ORDER BY id DESC LIMIT 50", (username,), fetch=True)
        asked = [r[0] for r in rows]
    else:
        asked = [t for r, t in reversed(st.session_state.history) if r == "user"]
    with questions_box.container(height=260):
        if not asked:
            st.caption("Your questions will appear here")
        for number, question in zip(range(len(asked), 0, -1), asked):
            short = question if len(question) <= 60 else question[:60] + "…"
            st.caption(f"{number}. {short}")


for role, text in st.session_state.history:
    st.chat_message(role, avatar=avatars[role]).write(text)

try:  # one bar: type, 🎙️ speak, or 📎 attach / take a photo
    entry = st.chat_input("Ask Cosmo... (🎙️ speak or 📎 add a photo)",
                          accept_file=True, file_type=["png", "jpg", "jpeg"],
                          accept_audio=True)
except TypeError:  # older Streamlit without these options
    entry = st.chat_input("Send a message to mission control...")

typed = voice = picture = None
if isinstance(entry, str):
    typed = entry
elif entry:
    typed = entry.text or None
    voice = getattr(entry, "audio", None)
    files = getattr(entry, "files", None)
    picture = files[0] if files else None

# Laptop webcam (the attach button opens the camera on a phone)
from_bar = picture is not None
if st.sidebar.toggle("📷 Laptop webcam"):
    picture = picture or st.sidebar.camera_input("Take a photo")

if not st.session_state.history:
    chips = st.empty()
    with chips.container():
        st.markdown("<p style='text-align:center'>✨ Pick a mission to begin</p>",
                    unsafe_allow_html=True)
        columns = st.columns(3)
        ideas = [("💡 Explain a topic", "Explain what an operating system is"),
                 ("🧠 Quiz me", "Quiz me on Python"),
                 ("😄 Tell a joke", "Tell me a programming joke")]
        for column, (label, idea) in zip(columns, ideas):
            if column.button(label, use_container_width=True):
                typed = idea
    if typed or voice:
        chips.empty()

content, shown = typed, typed
if voice:
    content = [types.Part.from_bytes(data=voice.getvalue(), mime_type="audio/wav")]
    shown = "🎙️ Voice message"
elif not typed and from_bar:  # only a photo was sent
    content = shown = "Please look at this picture and help me with it."

show_questions()

if content:
    # Attach a new picture to this question
    new_picture = picture and (from_bar or st.session_state.get("last_picture") != picture.getvalue())
    if new_picture:
        image = types.Part.from_bytes(data=picture.getvalue(), mime_type=picture.type)
        content = [image] + (content if isinstance(content, list) else [content])
        shown = "🖼️ " + shown
    st.chat_message("user", avatar=avatars["user"]).write(shown)
    rocket = st.empty()
    game = st.empty()
    try:
        robot("thinking")
        rocket.markdown('<div class="rocket">🚀</div>' + MEME, unsafe_allow_html=True)
        with game.container():
            show_game()
        started = time.time()
        with st.spinner("Thinking..."):
            answer = st.session_state.bot.send_message(content).text
        time.sleep(max(0, 2.5 - (time.time() - started)))  # keep the meme visible
        rocket.empty()
        game.empty()
        st.chat_message("assistant", avatar=avatars["assistant"]).write_stream(
            typewriter(answer))
        st.session_state.history += [("user", shown), ("assistant", answer)]
        if username:  # save both messages in the database
            run("INSERT INTO messages (username, role, text) VALUES (?, ?, ?)",
                (username, "user", shown))
            run("INSERT INTO messages (username, role, text) VALUES (?, ?, ?)",
                (username, "assistant", answer))
        show_questions()
        if new_picture:
            st.session_state.last_picture = picture.getvalue()
    except Exception as error:
        rocket.empty()
        game.empty()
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
