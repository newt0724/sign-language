import streamlit as st
import cv2
import mediapipe as mp
import pyttsx3
import threading
import numpy as np
import time

# --- 1. DATA TREE & TRANSLATIONS ---
LOCALE_DATA = {
    "Asia": {
        "South Korea": ["Korean"],
        "India": ["Hindi", "English"],
        "Japan": ["Japanese"]
    },
    "Europe": {
        "France": ["French"],
        "Germany": ["German"]
    }
}

# Mapping English signs to native languages
TRANSLATIONS = {
    "Korean": {"HELLO": "안녕하세요", "YES": "네", "I NEED HELP": "도와주세요"},
    "Hindi": {"HELLO": "नमस्ते", "YES": "हाँ", "I NEED HELP": "मुझे मदद चाहिए"},
    "English": {"HELLO": "HELLO", "YES": "YES", "I NEED HELP": "I NEED HELP"},
    "Japanese": {"HELLO": "こんにちは", "YES": "はい", "I NEED HELP": "助けてください"}
}

# --- 2. MULTI-LANGUAGE FEMALE VOICE ENGINE ---
def speak_text(text, language="English"):
    def run_speech():
        try:
            # Get the translated word first
            translated_text = TRANSLATIONS.get(language, TRANSLATIONS["English"]).get(text, text)
            
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            
            # Target voice mapping
            lang_map = {"Korean": "korea", "Hindi": "india", "Japanese": "japan", "French": "france", "English": "united states"}
            target_key = lang_map.get(language, "united states")
            
            for v in voices:
                v_name = v.name.lower()
                if target_key in v_name:
                    if language == "Korean" and ("heami" in v_name or "female" in v_name):
                        engine.setProperty('voice', v.id)
                        break
                    elif target_key in v_name:
                        engine.setProperty('voice', v.id)
                        break
            
            engine.setProperty('rate', 140)
            engine.say(translated_text)
            engine.runAndWait()
        except: pass
    threading.Thread(target=run_speech, daemon=True).start()

# --- 3. AI MODELS ---
@st.cache_resource
def get_models():
    mp_hands = mp.solutions.hands
    return mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.8), mp.solutions.drawing_utils

hands_model, mp_draw = get_models()

# --- 4. UI SETUP ---
st.set_page_config(page_title="Kinesis Pure Global", layout="wide")
run_system = st.sidebar.checkbox("🚀 Start System", value=False)
st.title("💠 KINESIS : NATIVE TRANSLATOR")
v_place = st.empty()

# --- 5. SYSTEM EXECUTION ---
if run_system:
    cap = cv2.VideoCapture(0)
    nav_active = False
    step = 0 
    selections = ["", "", "English"]
    last_action_time = 0

    while run_system:
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands_model.process(rgb)
        
        trigger_pos = (int(w*0.1), int(h*0.2))
        cv2.circle(frame, trigger_pos, 35, (0, 242, 254), 2)
        cv2.putText(frame, "MENU", (trigger_pos[0]-25, trigger_pos[1]+5), 1, 0.8, (255, 255, 255), 1)

        display_text = "SCANNING"
        now = time.time()

        if results.multi_hand_landmarks:
            lms = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, lms, mp.solutions.hands.HAND_CONNECTIONS)
            ix, iy = int(lms.landmark[8].x * w), int(lms.landmark[8].y * h)
            cv2.circle(frame, (ix, iy), 15, (0, 242, 254), -1)

            fingers_folded = all(lms.landmark[t].y > lms.landmark[t-2].y for t in [8, 12, 16, 20])
            thumb_up = lms.landmark[4].y < lms.landmark[2].y and lms.landmark[4].y < lms.landmark[5].y
            hello_up = all(lms.landmark[t].y < lms.landmark[t-2].y for t in [8, 12, 16, 20])

            dist = np.sqrt((ix-trigger_pos[0])**2 + (iy-trigger_pos[1])**2)
            if dist < 40 and (now - last_action_time > 2.0):
                nav_active = not nav_active
                step = 0
                last_action_time = now
                speak_text("HELLO", selections[2]) # Trigger greeting in native lang

            if not nav_active:
                if fingers_folded and not thumb_up: display_text = "I NEED HELP"
                elif thumb_up and fingers_folded: display_text = "YES"
                elif hello_up: display_text = "HELLO"
                
                if display_text != "SCANNING" and (now - last_action_time > 1.5):
                    speak_text(display_text, selections[2])
                    last_action_time = now
            else:
                if step == 0: options = list(LOCALE_DATA.keys())
                elif step == 1: options = list(LOCALE_DATA[selections[0]].keys())
                else: options = LOCALE_DATA[selections[0]][selections[1]]

                cv2.rectangle(frame, (w-320, 50), (w-20, h-50), (20, 20, 20), -1)
                cv2.rectangle(frame, (w-320, 50), (w-20, h-50), (0, 242, 254), 2)
                
                current_hover = -1
                for i, opt in enumerate(options):
                    bx1, by1 = w-300, 130 + (i*60)
                    bx2, by2 = w-40, 185 + (i*60)
                    hover = (bx1 < ix < bx2) and (by1 < iy < by2)
                    color = (0, 255, 0) if hover else (255, 255, 255)
                    if hover:
                        current_hover = i
                        cv2.rectangle(frame, (bx1, by1), (bx2, by2), (0, 255, 0), 1)
                    cv2.putText(frame, opt, (bx1+10, by1+35), 1, 1.0, color, 1)

                if thumb_up and current_hover != -1 and (now - last_action_time > 1.5):
                    selections[step] = options[current_hover]
                    if step < 2:
                        step += 1
                        speak_text("YES", selections[2])
                    else:
                        nav_active = False
                        speak_text("YES", selections[2])
                    last_action_time = now

        # Use the native word for the on-screen display
        native_display = TRANSLATIONS.get(selections[2], {}).get(display_text, display_text)
        cv2.putText(frame, f"LANG: {selections[2]}", (20, 40), 1, 1.2, (255, 255, 255), 1)
        cv2.putText(frame, f"STATUS: {native_display}", (w-400, 40), 1, 1.5, (0, 255, 255), 2)
        v_place.image(frame, channels="BGR")
    cap.release()