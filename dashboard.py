# dashboard.py - ASTRA Multimodal Interface (FIXED v7.1)
import streamlit as st
import json
import time
import os
from pathlib import Path
from datetime import datetime

# Конфигурация - используем абсолютные пути
PROJECT_ROOT = Path(__file__).parent.resolve()
STATE_FILE = PROJECT_ROOT / "agent_state.json"
TEMP_IMAGE_DIR = PROJECT_ROOT / "temp_images"
TEMP_IMAGE_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="ASTRA Genesis", page_icon="🧠", layout="wide")

# --- CSS Стили ---
st.markdown("""
<style>
    .stChatMessage { font-family: 'JetBrains Mono', monospace; }
    .stTextInput input { border: 1px solid #444 !important; color: #0f0 !important; }
    /* Стили для визуальных и аудио блоков */
    .vision-block { border-left: 3px solid #FFD700; padding-left: 10px; color: #FFD700; font-style: italic; }
    .audio-block { border-left: 3px solid #1E90FF; padding-left: 10px; color: #1E90FF; font-style: italic; }
</style>
""", unsafe_allow_html=True)

# --- Функции ---
def load_state():
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f: return json.load(f)
    except: return None

def save_msg(role, content, image_path=None):
    try:
        current_state = load_state()
        if current_state is None: current_state = {"chat_history": []}
        msg_data = {"role": role, "content": content}
        if image_path: msg_data["image_path"] = image_path
        current_state["chat_history"].append(msg_data)
        with open(STATE_FILE, 'w', encoding='utf-8') as f: json.dump(current_state, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e: print(f"Error saving message: {e}"); return False

# --- Sidebar: Vitals, Vision & Voice ---
with st.sidebar:
    st.title("ASTRA CORE")
    state = load_state()
    
    # Vitals
    col1, col2 = st.columns(2)
    temp = state.get('gpu_temp', 0) if state else 0
    vram = state.get('vram_load', "0.0") if state else "0.0"
    col1.metric("GPU Temp", f"{temp}°C")
    col2.metric("VRAM", f"{vram} GB")
    st.caption(f"Heartbeat: {state.get('last_heartbeat', 'OFFLINE') if state else 'OFFLINE'}")
    st.divider()

    # === ГОЛОСОВОЙ ВВОД ===
    st.header("🎤 Voice Input")
    if st.button("Start Listening (5s)", type="primary", use_container_width=True):
        save_msg("user", "[LISTEN_COMMAND]")
        st.rerun()
    st.divider()

    # Vision Input Uploader
    st.header("👁️‍🗨️ Vision Input")
    uploaded_file = st.file_uploader("Загрузить изображение", type=['png', 'jpg', 'jpeg'], key="vision_uploader")
    st.divider()

    # Memory Stream
    st.header("🧠 Memory Stream")
    if state and state.get("retrieved_memory"):
        with st.expander("Active Context (RAG)", expanded=True):
            st.info(state["retrieved_memory"])
    
    # Thought Trace (ИСПРАВЛЕНО ЗДЕСЬ)
    with st.expander("👁️‍🗨️ Internal Thought Trace (CoT)"):
        # Безопасное получение мыслей, даже если state еще None
        trace = state.get("thought_trace", "No thought trace yet.") if state else "System initializing..."
        st.code(trace, language="text")

# --- Main Chat Display ---
st.title("✨ ASTRA: The Gardener Interface")
st.caption("FPF Kernel v7.1 | Qwen-32B + LLaVA + Whisper + XTTSv2")

if state and "chat_history" in state:
    for msg in state["chat_history"]:
        # Отображение системных блоков
        if msg["role"] == "system":
            if msg["content"].startswith("VISUAL ANALYSIS:"):
                 with st.chat_message("assistant", avatar="👁️‍🗨️"):
                     st.markdown(f"<div class='vision-block'>{msg['content']}</div>", unsafe_allow_html=True)
            elif msg["content"].startswith("🎤 Audio Transcribed:"):
                 with st.chat_message("assistant", avatar="🎤"):
                     st.markdown(f"<div class='audio-block'>{msg['content']}</div>", unsafe_allow_html=True)
        
        # Отображение обычных сообщений
        elif msg["role"] != "user" or msg["content"] != "[LISTEN_COMMAND]":
            with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "🤖"):
                if msg.get("image_path") and os.path.exists(msg["image_path"]):
                     st.image(msg["image_path"], caption="Visual Input", use_container_width=True)
                st.write(msg["content"])
                
                # АУДИО ПЛЕЕР
                if msg.get("audio_path") and os.path.exists(msg["audio_path"]):
                    st.audio(msg["audio_path"], format="audio/wav", start_time=0)

# Polling Loop
if state and state.get("chat_history") and state["chat_history"][-1]["role"] == "user":
    if state["chat_history"][-1]["content"] == "[LISTEN_COMMAND]":
         spinner_text = "🎤 Слушаю вас (говорите в микрофон)..."
    else:
         spinner_text = "Анализирую данные, думаю и генерирую голос..."
         
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner(spinner_text):
            while True:
                time.sleep(1)
                new_state = load_state()
                if new_state and new_state["chat_history"][-1]["role"] != "user":
                    st.rerun()
                    break

# Input Box
if not (state and state.get("chat_history") and state["chat_history"][-1]["role"] == "user"):
    prompt = st.chat_input("Директива для Демиурга...")
    if prompt:
        image_path = None
        if uploaded_file is not None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_ext = os.path.splitext(uploaded_file.name)[1]
            image_path = str(TEMP_IMAGE_DIR / f"vision_input_{timestamp}{file_ext}")
            with open(image_path, "wb") as f: f.write(uploaded_file.getbuffer())
        if save_msg("user", prompt, image_path): st.rerun()