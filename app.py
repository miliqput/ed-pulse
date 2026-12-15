import streamlit as st
import streamlit.components.v1 as components
import json
import re
from pythainlp.tokenize import word_tokenize

# ==========================================
# 1. ตั้งค่าหน้าเว็บ (Page Config)
# ==========================================
st.set_page_config(
    page_title="ED-PULSE | สื่อกลางภาษามือไทยอัจฉริยะ",
    page_icon="💜",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# 2. ธีมสีม่วงพาสเทล (Pastel Purple UI)
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Prompt', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #F6F0FF 0%, #EDE2FF 50%, #F9F5FF 100%);
    color: #2D1B4E;
}

.hero-header {
    background: linear-gradient(120deg, #8B5CF6, #A855F7, #C084FC);
    padding: 1.5rem 2rem;
    border-radius: 20px;
    color: white;
    box-shadow: 0 10px 25px rgba(139, 92, 246, 0.25);
    margin-bottom: 1.5rem;
}

.hero-header h1 {
    margin: 0;
    font-size: 2rem;
    font-weight: 700;
}

.hero-header p {
    margin: 0.3rem 0 0 0;
    font-size: 1rem;
    opacity: 0.95;
}

.glass-card {
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(12px);
    border: 1px solid #E9D5FF;
    border-radius: 18px;
    padding: 1.2rem;
    box-shadow: 0 6px 20px rgba(168, 85, 247, 0.08);
    margin-bottom: 1rem;
}

.word-chip {
    display: inline-block;
    background: #F3E8FF;
    color: #6B21A8;
    border: 1px solid #D8B4FE;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.9rem;
    font-weight: 500;
    margin: 3px;
}

.stButton > button {
    background: linear-gradient(90deg, #9333EA, #A855F7);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 0.55rem 1.2rem;
    font-weight: 600;
    transition: all 0.2s ease;
    box-shadow: 0 4px 12px rgba(147, 51, 234, 0.25);
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(147, 51, 234, 0.35);
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. พจนานุกรมท่าภาษามือไทย (THAI SIGN GLOSS)
# ==========================================
SIGN_DICTIONARY = {
    "สวัสดี": "HELLO",
    "หวัดดี": "HELLO",
    "ขอบคุณ": "THANK_YOU",
    "ขอบใจ": "THANK_YOU",
    "ขอโทษ": "SORRY",
    "ขออภัย": "SORRY",
    "รัก": "LOVE",
    "ชอบ": "LIKE",
    "ดีใจ": "HAPPY",
    "มีความสุข": "HAPPY",
    "ยินดี": "HAPPY",
    "เศร้า": "SAD",
    "เสียใจ": "SAD",
    "ฉัน": "I_ME",
    "ผม": "I_ME",
    "หนู": "I_ME",
    "เรา": "I_ME",
    "คุณ": "YOU",
    "เธอ": "YOU",
    "นาย": "YOU",
    "กิน": "EAT",
    "ทาน": "EAT",
    "หิว": "EAT",
    "ดื่ม": "DRINK",
    "น้ำ": "DRINK",
    "กาแฟ": "DRINK",
    "เรียน": "STUDY",
    "ศึกษา": "STUDY",
    "โรงเรียน": "SCHOOL",
    "มหาวิทยาลัย": "SCHOOL",
    "ครู": "TEACHER",
    "อาจารย์": "TEACHER",
    "นักเรียน": "STUDENT",
    "นักศึกษา": "STUDENT",
    "เพื่อน": "FRIEND",
    "เข้าใจ": "UNDERSTAND",
    "ไม่เข้าใจ": "CONFUSED",
    "งง": "CONFUSED",
    "ถาม": "QUESTION",
    "อะไร": "QUESTION",
    "ช่วย": "HELP",
    "ช่วยเหลือ": "HELP",
    "ใช่": "YES",
    "ครับ": "YES",
    "ค่ะ": "YES",
    "โอเค": "YES",
    "ไม่": "NO",
    "ไม่ใช่": "NO",
    "เก่ง": "GOOD",
    "ดี": "GOOD",
    "เยี่ยม": "GOOD",
    "อร่อย": "GOOD",
    "บ้าน": "HOME",
    "กลับบ้าน": "HOME",
    "ไป": "GO",
    "มา": "COME"
}

# ==========================================
# 4. ฟังก์ชันตัดคำและแปลงเป็นลำดับท่าภาษามือ
# ==========================================
def text_to_sign_sequence(text: str):
    if not text or not text.strip():
        return []
    
    clean_text = re.sub(r'[^\u0E00-\u0E7Fa-zA-Z0-9\s]', '', text).strip()
    tokens = word_tokenize(clean_text, engine="newmm", keep_whitespace=False)
    
    sequence = []
    for token in tokens:
        if token in SIGN_DICTIONARY:
            sequence.append({
                "word": token,
                "gesture": SIGN_DICTIONARY[token],
                "mode": "SIGN"
            })
        else:
            # สะกดนิ้วทีละตัวอักษรสำหรับคำที่ไม่มีในคลังท่าหลัก
            chars = [c for c in token if c.strip()]
            for ch in chars:
                sequence.append({
                    "word": f"{token} ({ch})",
                    "gesture": "FINGERSPELL",
                    "char": ch,
                    "mode": "SPELL"
                })
    return sequence

# ==========================================
# 5. โมดูลถอดเสียง (Faster-Whisper) & YouTube
# ==========================================
@st.cache_resource
def load_whisper_model():
    from faster_whisper import WhisperModel
    return WhisperModel("base", device="cpu", compute_type="int8")

def transcribe_media_file(file_path: str) -> str:
    model = load_whisper_model()
    segments, _ = model.transcribe(file_path, language="th", beam_size=5)
    return " ".join([seg.text.strip() for seg in segments])

def extract_youtube_id(url: str):
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})'
    ]
    for p in patterns:
        match = re.search(p, url)
        if match:
            return match.group(1)
    return None

def get_youtube_transcript_text(video_id: str) -> str:
    from youtube_transcript_api import YouTubeTranscriptApi
    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
    try:
        transcript = transcript_list.find_transcript(['th', 'en'])
    except Exception:
        transcript = next(iter(transcript_list))
    fetched = transcript.fetch()
    return " ".join([item['text'] for item in fetched])

# ==========================================
# 6. ตัวแสดงผลอวตาร 3D Three.js (พื้นหลังเข้ม เห็นมือชัด + จังหวะล่ามจริง)
# ==========================================
def render_3d_avatar(sign_sequence, speed_sec=1.0):
    seq_json = json.dumps(sign_sequence, ensure_ascii=False)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        body {{
            margin: 0;
            overflow: hidden;
            /* พื้นหลังสีน้ำเงินอมม่วงเข้ม ตัดกับมือสีขาวนวลให้เห็นนิ้วมือชัดเจน */
            background: radial-gradient(circle at 50% 42%, #2B2654 0%, #17142E 100%);
            font-family: 'Prompt', sans-serif;
        }}
        #canvas-container {{
            width: 100vw;
            height: 490px;
            position: relative;
        }}
        #subtitle-box {{
            position: absolute;
            bottom: 16px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(23, 20, 46, 0.88);
            border
