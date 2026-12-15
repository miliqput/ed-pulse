import streamlit as st
import streamlit.components.v1 as components
import json
import re
from collections import Counter
from pythainlp.tokenize import word_tokenize, sent_tokenize
from pythainlp.tag import pos_tag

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
    background: rgba(255, 255, 255, 0.88);
    backdrop-filter: blur(12px);
    border: 1px solid #E9D5FF;
    border-radius: 18px;
    padding: 1.25rem;
    box-shadow: 0 6px 20px rgba(168, 85, 247, 0.08);
    margin-bottom: 1rem;
}

.summary-box {
    background: #FAF5FF;
    border-left: 5px solid #9333EA;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-top: 0.5rem;
}

.word-chip {
    display: inline-block;
    background: #F3E8FF;
    color: #6B21A8;
    border: 1px solid #D8B4FE;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.88rem;
    font-weight: 500;
    margin: 3px;
}

.kw-chip {
    display: inline-block;
    background: #EDE9FE;
    color: #5B21B6;
    border: 1px solid #C4B5FD;
    padding: 4px 12px;
    border-radius: 8px;
    font-size: 0.9rem;
    font-weight: 600;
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

STOPWORDS = {
    "ที่", "ซึ่ง", "อัน", "และ", "หรือ", "แต่", "ก็", "จะ", "ได้", "ให้", "ว่า",
    "เป็น", "คือ", "มี", "ใน", "ของ", "กับ", "จาก", "ถึง", "อยู่", "แล้ว", "นะ",
    "ครับ", "ค่ะ", "คะ", "จ้า", "เลย", "มาก", "นี้", "นั้น", "โน้น", "การ", "ความ",
    "อย่าง", "แบบ", "ไป", "มา", "ขึ้น", "ลง", "เข้า", "ออก", "กัน", "เอง", "ด้วย"
}

# ==========================================
# 4. ฟังก์ชันสกัดใจความสำคัญและคำศัพท์เพื่อศึกษาต่อ
# ==========================================
def summarize_for_study(text: str, max_points: int = 4):
    if not text or not text.strip():
        return [], []

    clean_text = re.sub(r'\s+', ' ', text).strip()
    words = word_tokenize(clean_text, engine="newmm", keep_whitespace=False)

    # 1. สกัดคำศัพท์สำคัญ (Keywords) จากคำนามและคำกริยา
    tagged = pos_tag(words, engine="perceptron", corpus="orchid")
    content_words = [
        w for w, pos in tagged
        if len(w) >= 2 and w not in STOPWORDS and re.match(r'^[\u0E00-\u0E7Fa-zA-Z]+$', w)
        and (pos.startswith("N") or pos.startswith("V"))
    ]
    word_freq = Counter(content_words)
    top_keywords = [w for w, _ in word_freq.most_common(8)]

    # 2. แบ่งประโยคและให้คะแนนความสำคัญ (Extractive Summarization)
    raw_sentences = sent_tokenize(clean_text)
    if len(raw_sentences) <= 1:
        # กรณีคลิปไม่มีเครื่องหมายวรรคตอนแบ่งประโยค ให้แบ่งตามกลุ่มคำ (Chunking)
        chunks = []
        current = []
        for w in words:
            current.append(w)
            if len(current) >= 14 and w in {"ครับ", "ค่ะ", "แล้ว", "นะ", "ด้วย", "กัน", "เลย", "ได้"}:
                chunks.append("".join(current).strip())
                current = []
        if current:
            chunks.append("".join(current).strip())
        raw_sentences = [c for c in chunks if len(c) > 8]

    scored_sentences = []
    for idx, sent in enumerate(raw_sentences):
        s_words = word_tokenize(sent, engine="newmm", keep_whitespace=False)
        if len(s_words) < 3:
            continue
        score = sum(word_freq.get(w, 0) for w in s_words) / (len(s_words) ** 0.7)
        # เพิ่มน้ำหนักให้ประโยคเปิดประเด็นและประโยคสรุปท้าย
        if idx == 0 or idx == len(raw_sentences) - 1:
            score *= 1.15
        scored_sentences.append((idx, sent.strip(), score))

    # คัดเลือกประโยคที่คะแนนสูงสุดและเรียงตามลำดับเวลาในคลิป
    top_scored = sorted(scored_sentences, key=lambda x: x[2], reverse=True)[:max_points]
    ordered_points = [item[1] for item in sorted(top_scored, key=lambda x: x[0])]

    if not ordered_points and clean_text:
        ordered_points = [clean_text]

    return ordered_points, top_keywords

# ==========================================
# 5. ฟังก์ชันตัดคำและแปลงเป็นลำดับท่าภาษามือ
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
# 6. โมดูลถอดเสียง (Faster-Whisper) & YouTube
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
# 7. ตัวแสดงผลอวตาร 3D Three.js (พื้นหลังเข้ม เห็นมือชัด + จังหวะล่ามจริง)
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
            background: radial-gradient(circle at 50% 42%, #2B2654 0%, #17142E 100%);
            font-family: 'Prompt', sans-serif;
        }}
        #canvas-container {{
            width: 100vw;
            height: 520px;
            position: relative;
        }}
        #subtitle-box {{
            position: absolute;
            bottom: 16px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(23, 20, 46, 0.88);
            border: 2px solid #A855F7;
            padding: 10px 26px;
            border-radius: 999px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
            text-align: center;
            min-width: 240px;
            z-index: 10;
        }}
        #current-word {{
            font-size: 22px;
            font-weight: 700;
            color: #F3E8FF;
            margin: 0;
        }}
        #gesture-tag {{
            font-size: 12px;
            color: #C084FC;
            margin: 2px 0 0 0;
        }}
        #controls {{
            position: absolute;
            top: 14px;
            right: 14px;
            display: flex;
            gap: 8px;
            z-index: 10;
        }}
        .ctrl-btn {{
            background: rgba(255, 255, 255, 0.14);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(216, 180, 254, 0.45);
            color: #F3E8FF;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: 0.2s;
        }}
        .ctrl-btn:hover {{
            background: #9333EA;
            color: white;
        }}
    </style>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    </head>
    <body>
    <div id="canvas-container">
        <div id="controls">
            <button class="ctrl-btn" onclick="replaySequence()">🔄 เล่นซ้ำ</button>
            <button class="ctrl-btn" onclick="resetCamera()">🎥 มุมตรง</button>
        </div>
        <div id="subtitle-box">
            <p id="current-word">พร้อมแปลภาษามือ 💜</p>
            <p id="gesture-tag">ลากเมาส์เพื่อหมุนดูรอบตัว 360°</p>
        </div>
    </div>

    <script>
        const sequence = {seq_json};
        const stepDuration = {speed_sec};

        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();

        const camera = new THREE.PerspectiveCamera(42, container.clientWidth / container.clientHeight, 0.1, 100);
        camera.position.set(0, 1.48, 3.65);
        camera.lookAt(0, 1.38, 0);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.setPixelRatio(window.devicePixelRatio);
        container.appendChild(renderer.domElement);

        const hemiLight = new THREE.HemisphereLight(0xffffff, 0x3b2d6b, 0.9);
        scene.add(hemiLight);

        const frontLight = new THREE.DirectionalLight(0xffffff, 0.95);
        frontLight.position.set(1.5, 3.5, 4.5);
        scene.add(frontLight);

        const rimLight = new THREE.DirectionalLight(0xc084fc, 0.65);
        rimLight.position.set(-2.5, 2.0, -2.0);
        scene.add(rimLight);

        const skinMat = new THREE.MeshStandardMaterial({{ color: 0xFFE5D4, roughness: 0.45 }});
        const shirtMat = new THREE.MeshStandardMaterial({{ color: 0xA855F7, roughness: 0.45 }});
        const shirtTrimMat = new THREE.MeshStandardMaterial({{ color: 0x7E22CE, roughness: 0.4 }});
        const hairMat = new THREE.MeshStandardMaterial({{ color: 0x3B235A, roughness: 0.6 }});
        const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x1E1035, roughness: 0.2 }});
        const blushMat = new THREE.MeshStandardMaterial({{ color: 0xF472B6, roughness: 0.5 }});
        const fingerEdgeMat = new THREE.LineBasicMaterial({{ color: 0xD8B4FE, transparent: true, opacity: 0.55 }});

        const avatar = new THREE.Group();
        scene.add(avatar);

        const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.46, 1.15, 32), shirtMat);
        torso.position.y = 0.95;
        avatar.add(torso);

        const badge = new THREE.Mesh(new THREE.CircleGeometry(0.07, 24), new THREE.MeshBasicMaterial({{ color: 0xF5D0FE }}));
        badge.position.set(0.18, 1.25, 0.43);
        avatar.add(badge);

        const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 0.22, 24), skinMat);
        neck.position.y = 1.60;
        avatar.add(neck);

        const headGroup = new THREE.Group();
        headGroup.position.set(0, 1.95, 0);
        avatar.add(headGroup);

        const head = new THREE.Mesh(new THREE.SphereGeometry(0.36, 32, 32), skinMat);
        headGroup.add(head);

        const hairBack = new THREE.Mesh(new THREE.SphereGeometry(0.38, 32, 32, 0, Math.PI * 2, 0, Math.PI * 0.62), hairMat);
        hairBack.rotation.x = -0.15;
        headGroup.add(hairBack);

        const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.036, 16, 16), eyeMat);
        leftEye.position.set(-0.12, 0.03, 0.34);
        headGroup.add(leftEye);

        const rightEye = new THREE.Mesh(new THREE.SphereGeometry(0.036, 16, 16), eyeMat);
        rightEye.position.set(0.12, 0.03, 0.34);
        headGroup.add(rightEye);

        const leftBrow = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.016, 0.02), hairMat);
        leftBrow.position.set(-0.12, 0.11, 0.345);
        headGroup.add(leftBrow);

        const rightBrow = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.016, 0.02), hairMat);
        rightBrow.position.set(0.12, 0.11, 0.345);
        headGroup.add(rightBrow);

        const leftBlush = new THREE.Mesh(new THREE.SphereGeometry(0.04, 16, 16), blushMat);
        leftBlush.scale.set(1.2, 0.6, 0.3);
        leftBlush.position.set(-0.18, -0.04, 0.32);
        headGroup.add(leftBlush);

        const rightBlush = new THREE.Mesh(new THREE.SphereGeometry(0.04, 16, 16), blushMat);
        rightBlush.scale.set(1.2, 0.6, 0.3);
        rightBlush.position.set(0.18, -0.04, 0.32);
        headGroup.add(rightBlush);

        const smileCurve = new THREE.TorusGeometry(0.06, 0.014, 12, 24, Math.PI);
        const mouth = new THREE.Mesh(smileCurve, new THREE.MeshStandardMaterial({{ color: 0xEC4899 }}));
        mouth.rotation.z = Math.PI;
        mouth.position.set(0, -0.08, 0.345);
        headGroup.add(mouth);

        function createArm(isLeft) {{
            const side = isLeft ? -1 : 1;
            const shoulderPivot = new THREE.Group();
            shoulderPivot.position.set(side * 0.50, 1.42, 0);
            avatar.add(shoulderPivot);

            const shoulderBall = new THREE.Mesh(new THREE.SphereGeometry(0.11, 20, 20), shirtMat);
            shoulderPivot.add(shoulderBall);

            const upperArm = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.075, 0.42, 20), shirtMat);
            upperArm.position.y = -0.21;
            shoulderPivot.add(upperArm);

            const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.04, 20), shirtTrimMat);
            cuff.position.y = -0.41;
            shoulderPivot.add(cuff);

            const elbowPivot = new THREE.Group();
            elbowPivot.position.set(0, -0.44, 0);
            shoulderPivot.add(elbowPivot);

            const elbowBall = new THREE.Mesh(new THREE.SphereGeometry(0.072, 16, 16), skinMat);
            elbowPivot.add(elbowBall);

            const forearm = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.056, 0.40, 20), skinMat);
            forearm.position.y = -0.20;
            elbowPivot.add(forearm);

            const wristPivot = new THREE.Group();
            wristPivot.position.set(0, -0.42, 0);
            elbowPivot.add(wristPivot);

            const palmGeo = new THREE.BoxGeometry(0.15, 0.17, 0.052);
            const palm = new THREE.Mesh(palmGeo, skinMat);
            palm.position.y = -0.085;
            palm.add(new THREE.LineSegments(new THREE.EdgesGeometry(palmGeo), fingerEdgeMat));
            wristPivot.add(palm);

            const fingers = [];
            const fingerOffsets = [-0.054, -0.018, 0.018, 0.054];
            const fingerLengths = [0.115, 0.135, 0.125, 0.10];

            for (let i = 0; i < 4; i++) {{
                const fPivot = new THREE.Group();
                fPivot.position.set(fingerOffsets[i], -0.17, 0);
                const fGeo = new THREE.BoxGeometry(0.028, fingerLengths[i], 0.028);
                const fMesh = new THREE.Mesh(fGeo, skinMat);
                fMesh.position.y = -fingerLengths[i] / 2;
                fMesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(fGeo), fingerEdgeMat));
                fPivot.add(fMesh);
                wristPivot.add(fPivot);
                fingers.push(fPivot);
            }}

            const thumbPivot = new THREE.Group();
            thumbPivot.position.set(-side * 0.082, -0.09, 0.018);
            const tGeo = new THREE.BoxGeometry(0.032, 0.095, 0.032);
            const thumbMesh = new THREE.Mesh(tGeo, skinMat);
            thumbMesh.position.y = -0.045;
            thumbMesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(tGeo), fingerEdgeMat));
            thumbPivot.add(thumbMesh);
            thumbPivot.rotation.z = -side * 0.48;
            wristPivot.add(thumbPivot);

            return {{ shoulder: shoulderPivot, elbow: elbowPivot, wrist: wristPivot, fingers, thumb: thumbPivot }};
        }}

        const rightArm = createArm(false);
        const leftArm = createArm(true);

        const POSES = {{
            IDLE: {{
                rShoulder: [0.05, 0, -0.12], rElbow: [-0.22, 0, 0], rWrist: [0, 0, 0], rFingers: [0.15, 0.15, 0.15, 0.15],
                lShoulder: [0.05, 0, 0.12],  lElbow: [-0.22, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0, 0, 0]
            }},
            HELLO: {{
                rShoulder: [-0.35, 0.15, -2.35], rElbow: [-0.85, 0, 0], rWrist: [0, 0.3, 0.25], rFingers: [0, 0, 0, 0],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0, 0.08, -0.06]
            }},
            THANK_YOU: {{
                rShoulder: [-0.75, 0.35, -0.35], rElbow: [-1.45, 0.2, 0], rWrist: [-0.25, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.14, 0, 0]
            }},
            SORRY: {{
                rShoulder: [-0.55, 0.55, -0.25], rElbow: [-1.65, 0, 0], rWrist: [0, 0, 0], rFingers: [1.3, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.12, 0, 0.05]
            }},
            LOVE: {{
                rShoulder: [-0.65, 0.65, -0.2], rElbow: [-1.75, 0, 0], rWrist: [0, 0.3, 0], rFingers: [0.9, 0.9, 0.9, 0.9],
                lShoulder: [-0.65, -0.65, 0.2], lElbow: [-1.75, 0, 0], lWrist: [0, -0.3, 0], lFingers: [0.9, 0.9, 0.9, 0.9],
                head: [0.05, 0, -0.06]
            }},
            LIKE: {{
                rShoulder: [-0.5, 0.35, -0.25], rElbow: [-1.45, 0, 0], rWrist: [0, 0, 0], rFingers: [0.2, 1.2, 1.2, 0.2],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [-0.04, 0, 0.04]
            }},
            HAPPY: {{
                rShoulder: [-0.55, 0.3, -0.4], rElbow: [-1.35, 0, 0], rWrist: [-0.3, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.55, -0.3, 0.4], lElbow: [-1.35, 0, 0], lWrist: [-0.3, 0, 0], lFingers: [0, 0, 0, 0],
                head: [-0.08, 0, 0]
            }},
            SAD: {{
                rShoulder: [-0.45, 0.25, -0.2], rElbow: [-1.6, 0, 0], rWrist: [0.2, 0, 0], rFingers: [0.1, 0.1, 0.1, 0.1],
                lShoulder: [-0.45, -0.25, 0.2], lElbow: [-1.6, 0, 0], lWrist: [0.2, 0, 0], lFingers: [0.1, 0.1, 0.1, 0.1],
                head: [0.18, 0, 0]
            }},
            I_ME: {{
                rShoulder: [-0.45, 0.55, -0.15], rElbow: [-1.85, 0, 0], rWrist: [0, 0.5, 0], rFingers: [0, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.04, 0, 0]
            }},
            YOU: {{
                rShoulder: [-0.85, 0.1, -0.15], rElbow: [-0.55, 0, 0], rWrist: [0, 0, 0], rFingers: [0, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0, 0, 0]
            }},
            EAT: {{
                rShoulder: [-0.75, 0.35, -0.25], rElbow: [-1.85, 0, 0], rWrist: [-0.2, 0.4, 0], rFingers: [0.7, 0.7, 0.7, 0.7],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.06, 0, 0]
            }},
            DRINK: {{
                rShoulder: [-0.75, 0.3, -0.35], rElbow: [-1.8, 0, 0], rWrist: [0, 0, -0.3], rFingers: [0.95, 0.95, 0.95, 0.95],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [-0.12, 0, 0]
            }},
            STUDY: {{
                rShoulder: [-0.6, 0.3, -0.2], rElbow: [-1.25, 0.3, 0], rWrist: [-0.2, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.6, -0.3, 0.2], lElbow: [-1.25, -0.3, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.15, 0, 0]
            }},
            SCHOOL: {{
                rShoulder: [-0.55, 0.45, -0.2], rElbow: [-1.35, 0.4, 0], rWrist: [0, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.55, -0.45, 0.2], lElbow: [-1.35, -0.4, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.04, 0, 0]
            }},
            TEACHER: {{
                rShoulder: [-0.6, 0.25, -0.55], rElbow: [-1.65, 0, 0], rWrist: [0, 0.3, 0], rFingers: [0.5, 0.5, 0.5, 0.5],
                lShoulder: [-0.6, -0.25, 0.55], lElbow: [-1.65, 0, 0], lWrist: [0, -0.3, 0], lFingers: [0.5, 0.5, 0.5, 0.5],
                head: [0, 0, 0]
            }},
            STUDENT: {{
                rShoulder: [-0.55, 0.3, -0.3], rElbow: [-1.3, 0.2, 0], rWrist: [-0.2, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.55, -0.3, 0.3], lElbow: [-1.3, -0.2, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.08, 0, 0]
            }},
            FRIEND: {{
                rShoulder: [-0.55, 0.45, -0.2], rElbow: [-1.4, 0.3, 0], rWrist: [0, 0, 0], rFingers: [0.8, 1.3, 1.3, 1.3],
                lShoulder: [-0.55, -0.45, 0.2], lElbow: [-1.4, -0.3, 0], lWrist: [0, 0, 0], lFingers: [0.8, 1.3, 1.3, 1.3],
                head: [0, 0, 0.05]
            }},
            UNDERSTAND: {{
                rShoulder: [-0.65, 0.2, -0.55], rElbow: [-1.75, 0, 0], rWrist: [0, 0, 0], rFingers: [0, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [-0.08, 0, 0]
            }},
            CONFUSED: {{
                rShoulder: [-0.6, 0.25, -0.45], rElbow: [-1.6, 0, 0], rWrist: [0.2, 0, 0], rFingers: [0.7, 0.7, 0.7, 0.7],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.05, 0.15, 0.12]
            }},
            QUESTION: {{
                rShoulder: [-0.7, 0.2, -0.4], rElbow: [-1.2, 0, 0], rWrist: [-0.2, 0, 0], rFingers: [0.5, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.06, -0.1, 0.1]
            }},
            HELP: {{
                rShoulder: [-0.6, 0.35, -0.2], rElbow: [-1.25, 0.2, 0], rWrist: [0, 0, 0], rFingers: [1.1, 1.1, 1.1, 1.1],
                lShoulder: [-0.55, -0.35, 0.2], lElbow: [-1.2, -0.4, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.05, 0, 0]
            }},
            YES: {{
                rShoulder: [-0.6, 0.2, -0.35], rElbow: [-1.35, 0, 0], rWrist: [0.3, 0, 0], rFingers: [1.3, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.15, 0, 0]
            }},
            NO: {{
                rShoulder: [-0.65, 0.2, -0.4], rElbow: [-1.3, 0, 0], rWrist: [0, 0.4, 0], rFingers: [0, 0, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0, 0.18, 0]
            }},
            GOOD: {{
                rShoulder: [-0.6, 0.25, -0.35], rElbow: [-1.35, 0, 0], rWrist: [0, 0.4, 0], rFingers: [1.3, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [-0.05, 0, 0]
            }},
            HOME: {{
                rShoulder: [-0.7, 0.35, -0.4], rElbow: [-1.6, 0.3, 0], rWrist: [0, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.7, -0.35, 0.4], lElbow: [-1.6, -0.3, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0, 0, 0]
            }},
            GO: {{
                rShoulder: [-0.85, 0.1, -0.25], rElbow: [-0.55, 0, 0], rWrist: [-0.3, 0, 0], rFingers: [0, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0, -0.08, 0]
            }},
            COME: {{
                rShoulder: [-0.75, 0.15, -0.3], rElbow: [-1.25, 0, 0], rWrist: [0.4, 0, 0], rFingers: [0.5, 1.3, 1.3, 1.3],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.05, 0, 0]
            }},
            FINGERSPELL: {{
                rShoulder: [-0.58, 0.18, -0.48], rElbow: [-1.42, 0.1, 0], rWrist: [0, 0, 0], rFingers: [0.3, 0.8, 0.3, 0.9],
                lShoulder: [0.05, 0, 0.12], lElbow: [-0.2, 0, 0], lWrist: [0, 0, 0], lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.03, -0.05, 0]
            }}
        }};

        function getFingerspellPose(ch) {{
            const code = ch ? ch.charCodeAt(0) : 0;
            const f1 = (code % 2 === 0) ? 0.0 : 1.25;
            const f2 = ((code >> 1) % 2 === 0) ? 0.0 : 1.25;
            const f3 = ((code >> 2) % 2 === 0) ? 0.0 : 1.25;
            const f4 = ((code >> 3) % 2 === 0) ? 0.0 : 1.25;
            return {{
                rShoulder: [-0.58, 0.18, -0.48],
                rElbow: [-1.42, 0.1, 0],
                rWrist: [0, ((code % 5) - 2) * 0.08, 0],
                rFingers: [f1, f2, f3, f4],
                lShoulder: [0.05, 0, 0.12],
                lElbow: [-0.2, 0, 0],
                lWrist: [0, 0, 0],
                lFingers: [0.15, 0.15, 0.15, 0.15],
                head: [0.02, -0.04, 0]
            }};
        }}

        let currentIndex = 0;
        let stepTimer = 0;
        let targetPose = POSES.IDLE;
        let isPlaying = sequence.length > 0;

        const wordEl = document.getElementById('current-word');
        const tagEl = document.getElementById('gesture-tag');

        function updateStepUI() {{
            if (!sequence || sequence.length === 0) {{
                targetPose = POSES.IDLE;
                wordEl.innerText = "พร้อมแปลภาษามือ 💜";
                tagEl.innerText = "พิมพ์ข้อความหรืออัปโหลดเสียง/วิดีโอด้านซ้าย";
                return;
            }}
            if (currentIndex >= sequence.length) {{
                isPlaying = false;
                targetPose = POSES.IDLE;
                wordEl.innerText = "✅ แปลครบทุกคำแล้ว";
                tagEl.innerText = "กด '🔄 เล่นซ้ำ' เพื่อดูอีกครั้ง";
                return;
            }}
            const item = sequence[currentIndex];
            wordEl.innerText = item.word;
            if (item.mode === "SPELL") {{
                tagEl.innerText = `สะกดนิ้วภาษามือ (ตัวอักษร: ${{item.char}})`;
                targetPose = getFingerspellPose(item.char);
            }} else {{
                tagEl.innerText = `ท่าภาษามือหลัก (${{currentIndex + 1}}/${{sequence.length}})`;
                targetPose = POSES[item.gesture] || POSES.IDLE;
            }}
        }}

        function replaySequence() {{
            if (sequence.length > 0) {{
                currentIndex = 0;
                stepTimer = 0;
                isPlaying = true;
                updateStepUI();
            }}
        }}

        let isDragging = false;
        let prevX = 0;
        let rotY = 0;

        container.addEventListener('mousedown', (e) => {{ isDragging = true; prevX = e.clientX; }});
        window.addEventListener('mouseup', () => {{ isDragging = false; }});
        window.addEventListener('mousemove', (e) => {{
            if (!isDragging) return;
            rotY += (e.clientX - prevX) * 0.01;
            prevX = e.clientX;
        }});

        function resetCamera() {{
            rotY = 0;
        }}

        function lerp(a, b, t) {{ return a + (b - a) * t; }}
        function lerpVec3(obj, arr, t) {{
            obj.x = lerp(obj.x, arr[0], t);
            obj.y = lerp(obj.y, arr[1], t);
            obj.z = lerp(obj.z, arr[2], t);
        }}

        updateStepUI();
        const clock = new THREE.Clock();

        function animate() {{
            requestAnimationFrame(animate);
            const dt = clock.getDelta();
            const elapsed = clock.getElapsedTime();

            if (isPlaying && sequence.length > 0) {{
                stepTimer += dt;
                if (stepTimer >= stepDuration) {{
                    stepTimer = 0;
                    currentIndex++;
                    updateStepUI();
                }}
            }}

            const smooth = Math.min(1, dt * 11.0);
            lerpVec3(rightArm.shoulder.rotation, targetPose.rShoulder, smooth);
            lerpVec3(rightArm.elbow.rotation, targetPose.rElbow, smooth);
            lerpVec3(rightArm.wrist.rotation, targetPose.rWrist, smooth);
            for (let i = 0; i < 4; i++) {{
                rightArm.fingers[i].rotation.x = lerp(rightArm.fingers[i].rotation.x, targetPose.rFingers[i], smooth);
            }}

            lerpVec3(leftArm.shoulder.rotation, targetPose.lShoulder, smooth);
            lerpVec3(leftArm.elbow.rotation, targetPose.lElbow, smooth);
            lerpVec3(leftArm.wrist.rotation, targetPose.lWrist, smooth);
            for (let i = 0; i < 4; i++) {{
                leftArm.fingers[i].rotation.x = lerp(leftArm.fingers[i].rotation.x, targetPose.lFingers[i], smooth);
            }}

            lerpVec3(headGroup.rotation, targetPose.head, smooth);

            if (isPlaying && sequence[currentIndex]) {{
                const g = sequence[currentIndex].gesture;
                if (g === "HELLO") {{
                    rightArm.wrist.rotation.z += Math.sin(elapsed * 14) * 0.045;
                }} else if (g === "SORRY" || g === "LOVE") {{
                    rightArm.shoulder.rotation.z += Math.sin(elapsed * 9) * 0.025;
                }} else if (g === "YES") {{
                    rightArm.wrist.rotation.x += Math.sin(elapsed * 13) * 0.05;
                }}
            }}

            torso.position.y = 0.95 + Math.sin(elapsed * 2.2) * 0.008;
            avatar.rotation.y = lerp(avatar.rotation.y, rotY, smooth);

            renderer.render(scene, camera);
        }}

        animate();

        window.addEventListener('resize', () => {{
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        }});
    </script>
    </body>
    </html>
    """
    components.html(html_code, height=530)

# ==========================================
# 8. ส่วนแสดงผลหลัก (Main UI)
# ==========================================
st.markdown("""
<div class="hero-header">
    <h1>💜 ED-PULSE | ล่ามภาษามือไทยอัจฉริยะ</h1>
    <p>แปลเสียงพูด คลิปวิดีโอ YouTube และข้อความภาษาไทย เป็นท่าภาษามือ 3D พร้อมสรุปใจความสำคัญเพื่อศึกษาต่อ</p>
</div>
""", unsafe_allow_html=True)

default_sample = "สวัสดี วันนี้ เรา จะ มา เรียน รู้ เรื่อง การ สื่อสาร ภาษามือ ไทย เพื่อ ช่วย ให้ เพื่อน ผู้ บกพร่อง ทางการ ได้ยิน เข้าใจ บทเรียน ได้ ง่าย ขึ้น ขอบคุณ"

if "source_text" not in st.session_state:
    st.session_state.source_text = default_sample
if "sign_sequence" not in st.session_state:
    st.session_state.sign_sequence = text_to_sign_sequence(default_sample)

col_input, col_avatar = st.columns([1.05, 1.15], gap="large")

with col_input:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    tab_text, tab_media, tab_yt = st.tabs([
        "💬 พิมพ์ข้อความ",
        "🎙️ ไฟล์เสียง / วิดีโอ",
        "📺 ลิงก์ YouTube"
    ])

    with tab_text:
        user_text = st.text_area(
            "พิมพ์ประโยคหรือเนื้อหาบทเรียนภาษาไทย:",
            value=st.session_state.source_text,
            height=105,
            placeholder="เช่น สวัสดี วันนี้ เรียน เข้าใจ ไหม ขอบคุณ"
        )
        if st.button("💜 แปลภาษามือ & สรุปใจความสำคัญ", use_container_width=True):
            st.session_state.source_text = user_text
            st.session_state.sign_sequence = text_to_sign_sequence(user_text)

    with tab_media:
        uploaded_file = st.file_uploader(
            "อัปโหลดไฟล์เสียงหรือวิดีโอการสอน (MP3, WAV, M4A, MP4)",
            type=["mp3", "wav", "m4a", "mp4", "mov"]
        )
        if uploaded_file is not None:
            if st.button("🎧 ถอดเสียง แปลภาษามือ และสรุปบทเรียน", use_container_width=True):
                with st.spinner("กำลังถอดเสียงภาษาไทยด้วย Faster-Whisper..."):
                    temp_path = f"/tmp/{uploaded_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    extracted = transcribe_media_file(temp_path)
                    st.session_state.source_text = extracted
                    st.session_state.sign_sequence = text_to_sign_sequence(extracted)
                    st.success("ถอดเสียงและสรุปใจความสำคัญเรียบร้อยแล้ว!")

    with tab_yt:
        yt_url = st.text_input("วางลิงก์วิดีโอ YouTube:", placeholder="https://www.youtube.com/watch?v=...")
        if st.button("▶️ ดึงคำบรรยาย แปลภาษามือ และสรุปบทเรียน", use_container_width=True):
            vid_id = extract_youtube_id(yt_url)
            if not vid_id:
                st.error("ลิงก์ YouTube ไม่ถูกต้อง กรุณาตรวจสอบอีกครั้ง")
            else:
                with st.spinner("กำลังดึงคำบรรยายจาก YouTube..."):
                    try:
                        yt_text = get_youtube_transcript_text(vid_id)
                        st.session_state.source_text = yt_text
                        st.session_state.sign_sequence = text_to_sign_sequence(yt_text[:250])
                        st.success("ดึงคำบรรยายและสรุปใจความสำคัญสำเร็จ!")
                    except Exception as e:
                        st.warning(f"วิดีโอนี้ไม่มีคำบรรยายอัตโนมัติ ({e})")

    st.markdown('</div>', unsafe_allow_html=True)

    # กล่องสรุปใจความสำคัญเพื่อศึกษาต่อ (Study Notes & Key Takeaways)
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📝 สรุปใจความสำคัญเพื่อศึกษาต่อ")
    key_points, keywords = summarize_for_study(st.session_state.source_text)

    if key_points:
        points_md = "\n".join([f"- **{idx}.** {pt}" for idx, pt in enumerate(key_points, 1)])
        st.markdown(f'<div class="summary-box">{points_md}</div>', unsafe_allow_html=True)

    if keywords:
        st.markdown("**🔑 คำศัพท์สำคัญประจำบทเรียน:**")
        kw_html = "".join([f'<span class="kw-chip">#{kw}</span>' for kw in keywords])
        st.markdown(kw_html, unsafe_allow_html=True)

    # ปุ่มดาวน์โหลดบันทึกสรุปสำหรับอ่านทบทวน
    study_note_txt = (
        "=== บันทึกสรุปใจความสำคัญเพื่อศึกษาต่อ (ED-PULSE) ===\n\n"
        "ประเด็นสำคัญ:\n" + "\n".join([f"{i}. {p}" for i, p in enumerate(key_points, 1)]) +
        "\n\nคำศัพท์สำคัญ: " + ", ".join(keywords) +
        "\n\nข้อความต้นฉบับเต็ม:\n" + st.session_state.source_text
    )
    st.download_button(
        label="📥 ดาวน์โหลดสรุปบทเรียน (.txt) ไว้อ่านทบทวน",
        data=study_note_txt,
        file_name="ED_PULSE_Study_Summary.txt",
        mime="text/plain",
        use_container_width=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col_avatar:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    render_3d_avatar(st.session_state.sign_sequence, speed_sec=1.0)
    speed_sec = st.slider(
        "⚡ ปรับความเร็วท่าภาษามือ (วินาที / คำ):",
        min_value=0.6,
        max_value=2.5,
        value=1.0,
        step=0.1,
        help="ค่า 1.0 วินาที คือจังหวะการสนทนาของล่ามภาษามือจริง"
    )
    st.markdown('</div>', unsafe_allow_html=True)
