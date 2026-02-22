import streamlit as st
import cv2
import mediapipe as mp
import pyttsx3
import threading
import numpy as np
import time
from streamlit_mic_recorder import speech_to_text # Fixes the Thread error

# --- 1. UNIVERSAL DATA TREE (Daily Life & Emergency) ---
LOCALE_DATA = {
    "Medical": {
        "Urgent": ["Pain", "Doctor", "Medicine"],
        "General": ["Checkup", "Pharmacy"]
    },
    "Travel": {
        "Transport": ["Train", "Bus", "Taxi"],
        "Location": ["Station", "Airport"]
    },
    "Social": {
        "Greeting": ["Hello", "Goodbye"],
        "Common": ["I am okay", "Thank you"]
    }
}

# --- 2. VOICE ENGINE ---
def speak_text(text, language="English"):
    def run_speech():
        try:
            engine = pyttsx3.init()
            # (Your previous native translation & female voice logic here)
            engine.setProperty('rate', 150)
            engine.say(text)
            engine.runAndWait()
        except: pass
    threading.Thread(target=run_speech, daemon=True).start()

# --- 3. MODELS & UI ---
@st.cache_resource
def get_models():
    mp_hands = mp.solutions.hands
    return mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.8), mp.solutions.drawing_utils

hands_model, mp_draw = get_models()

st.set_page_config(page_title="Kinesis Universal", layout="wide")
if 'menu_pos' not in st.session_state: st.session_state.menu_pos = [100, 150]
if 'last_speech' not in st.session_state: st.session_state.last_speech = "Waiting..."

st.title("💠 KINESIS : UNIVERSAL ACCESSIBILITY OS")

# --- 4. THE TWO-WAY BRIDGE (The Fix for 'ScriptRunContext') ---
col_main, col_bridge = st.columns([3, 1])

with col_bridge:
    st.subheader("🤖 AI SIGN-BACK")
    # This button handles browser permissions and text conversion safely
    text_input = speech_to_text(
        language='en', 
        start_prompt="🎤 Listen to Speaker", 
        stop_prompt="⏹️ Stop", 
        key='BRIDGE_MIC'
    )
    
    if text_input:
        st.session_state.last_speech = text_input
        if "hello" in text_input.lower():
            st.session_state.sign_trigger = "HELLO_SIGN"
            
    st.info(f"AI Heard: {st.session_state.last_speech}")

with col_main:
    run_system = st.checkbox("🚀 Start System", value=False)
    v_place = st.empty()

# --- 5. MAIN SYSTEM LOOP (Remote Menu & Gestures) ---
if run_system:
    cap = cv2.VideoCapture(0)
    nav_active, step, selections = False, 0, ["", "", "English"]
    last_action_time = 0

    while run_system:
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_model.process(rgb)

        # REMOTE HUD Logic
        mx, my = st.session_state.menu_pos
        cv2.circle(frame, (mx, my), 35, (0, 242, 254), 2)
        cv2.putText(frame, "MENU", (mx-25, my+5), 1, 0.8, (255, 255, 255), 1)

        if results.multi_hand_landmarks:
            lms = results.multi_hand_landmarks[0]
            ix, iy = int(lms.landmark[8].x * w), int(lms.landmark[8].y * h)
            tx, ty = int(lms.landmark[4].x * w), int(lms.landmark[4].y * h)
            
            # PINCH & MOVE (Remote Move)
            if np.sqrt((ix-tx)**2 + (iy-ty)**2) < 30 and np.sqrt((ix-mx)**2 + (iy-my)**2) < 60:
                st.session_state.menu_pos = [ix, iy]

            # GESTURES (Yes, Help, Love)
            thumb_up = lms.landmark[4].y < lms.landmark[2].y and lms.landmark[4].y < lms.landmark[5].y
            fingers_folded = all(lms.landmark[t].y > lms.landmark[t-2].y for t in [8, 12, 16, 20])
            
            # TOGGLE MENU
            if np.sqrt((ix-mx)**2 + (iy-my)**2) < 40 and (time.time() - last_action_time > 2.0):
                nav_active = not nav_active
                step = 0
                last_action_time = time.time()
                speak_text("Menu Toggle")

            # HUD Display (Relative to mx, my)
            if nav_active:
                options = list(LOCALE_DATA.keys()) if step == 0 else (list(LOCALE_DATA[selections[0]].keys()) if step == 1 else LOCALE_DATA[selections[0]][selections[1]])
                # ... (Display HUD logic as per previous steps)

        v_place.image(frame, channels="BGR")
    cap.release()