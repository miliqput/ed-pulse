import streamlit as st
import streamlit.components.v1 as components
import json
import re
import os
import tempfile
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
    background: linear-gradient(120deg, #7C3AED, #9333EA, #A855F7);
    padding: 1.4rem 2rem;
    border-radius: 20px;
    color: white;
    box-shadow: 0 10px 25px rgba(124, 58, 237, 0.25);
    margin-bottom: 1.2rem;
}

.hero-header h1 {
    margin: 0;
    font-size: 1.9rem;
    font-weight: 700;
}

.hero-header p {
    margin: 0.3rem 0 0 0;
    font-size: 0.98rem;
    opacity: 0.95;
}

.glass-card {
    background: rgba(255, 255, 255, 0.9);
    backdrop-filter: blur(12px);
    border: 1px solid #E9D5FF;
    border-radius: 18px;
    padding: 1.2rem;
    box-shadow: 0 6px 20px rgba(168, 85, 247, 0.08);
    margin-bottom: 1rem;
}

.summary-box {
    background: #FAF5FF;
    border-left: 5px solid #9333EA;
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    margin-top: 0.4rem;
    line-height: 1.65;
}

.subtitle-scroll {
    max-height: 190px;
    overflow-y: auto;
    background: #130F26;
    color: #F3E8FF;
    padding: 0.9rem 1.1rem;
    border-radius: 12px;
    border: 1px solid #6B21A8;
    font-size: 0.95rem;
    line-height: 1.7;
}

.ts-badge {
    background: #7E22CE;
    color: #FFFFFF;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.8rem;
    font-weight: 600;
    margin-right: 6px;
}

.kw-chip {
    display: inline-block;
    background: #EDE9FE;
    color: #5B21B6;
    border: 1px solid #C4B5FD;
    padding: 4px 11px;
    border-radius: 8px;
    font-size: 0.88rem;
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
# 3. ระบบวิเคราะห์ความหมายระดับ "ประโยค/วลี" (Phrase-Level Sign Mapping)
#    ใช้ 2 มือสื่อความหมายทั้งประโยค ไม่สะกดนิ้วทีละตัวอักษร
# ==========================================
PHRASE_RULES = [
    (["สวัสดี", "หวัดดี", "ยินดีต้อนรับ", "ทักทาย"], "GREETING_2H", "ทักทาย / เปิดประเด็น"),
    (["ขอบคุณ", "ขอบใจ", "ซาบซึ้ง"], "THANK_2H", "ขอบคุณ / แสดงความยินดี"),
    (["ขอโทษ", "ขออภัย", "เสียใจ"], "SORRY_2H", "ขออภัย / เห็นใจ"),
    (["รัก", "ห่วงใย", "อบอุ่น", "หัวใจ"], "LOVE_2H", "ความรัก / ความห่วงใย"),
    (["ดีใจ", "มีความสุข", "สนุก", "ยอดเยี่ยม", "เก่ง", "สำเร็จ"], "HAPPY_2H", "ชื่นชม / เชิงบวก"),
    (["เรียน", "ศึกษา", "บทเรียน", "ความรู้", "อ่าน", "หนังสือ", "สอน", "ครู", "นักเรียน"], "STUDY_2H", "การเรียนรู้ / เนื้อหาวิชา"),
    (["เข้าใจ", "รู้เรื่อง", "ชัดเจน", "อ๋อ"], "UNDERSTAND_2H", "เข้าใจ / กระจ่าง"),
    (["ไม่เข้าใจ", "งง", "สับสน", "ยาก", "ปัญหา"], "CONFUSED_2H", "ข้อสงสัย / ความซับซ้อน"),
    (["ถาม", "อะไร", "ทำไม", "อย่างไร", "ยังไง", "ไหม", "หรือไม่"], "QUESTION_2H", "ตั้งคำถาม / ชวนคิด"),
    (["ช่วย", "ร่วมมือ", "ด้วยกัน", "สังคม", "เพื่อน", "สื่อสาร", "แบ่งปัน"], "HELP_2H", "ช่วยเหลือ / สื่อสารร่วมกัน"),
    (["ฉัน", "ผม", "หนู", "เรา", "ตัวเอง"], "SELF_2H", "กล่าวถึงตนเอง / ผู้พูด"),
    (["คุณ", "เธอ", "ทุกคน", "ผู้ชม", "ผู้เรียน"], "AUDIENCE_2H", "สื่อสารถึงผู้ฟัง"),
    (["กิน", "ทาน", "ดื่ม", "กาแฟ", "อาหาร", "อร่อย"], "EAT_DRINK_2H", "อาหาร / เครื่องดื่ม"),
    (["สรุป", "สำคัญ", "หลักการ", "ทั้งหมด", "ดังนั้น", "เพราะฉะนั้น"], "SUMMARY_2H", "สรุปใจความสำคัญ"),
    (["ใช่", "ถูกต้อง", "โอเค", "ได้", "แน่นอน"], "AGREE_2H", "ยืนยัน / ถูกต้อง"),
    (["ไม่", "ไม่ใช่", "ห้าม", "อย่า", "ปฏิเสธ"], "DISAGREE_2H", "ปฏิเสธ / ข้อควรระวัง"),
]

def text_to_phrase_sign_sequence(segments_with_time):
    """
    แปลงรายการประโยค [(timestamp, sentence_text), ...]
    ให้เป็นลำดับท่าภาษามือระดับประโยค (2 มือ) โดยไม่มีการสะกดทีละตัวอักษร
    """
    sequence = []
    alt_cycle = ["EXPLAIN_A_2H", "EXPLAIN_B_2H", "EMPHASIS_2H"]
    alt_idx = 0

    for ts, sent in segments_with_time:
        clean_sent = sent.strip()
        if not clean_sent:
            continue

        # ตรวจจับเจตนาและใจความหลักของประโยค
        matched_gesture = None
        matched_label = "อธิบายเนื้อหา"

        for keywords, gesture_code, label in PHRASE_RULES:
            if any(kw in clean_sent for kw in keywords):
                matched_gesture = gesture_code
                matched_label = label
                break

        # หากเป็นประโยคบรรยายทั่วไป ให้สลับท่าอธิบาย 2 มือแบบล่ามมืออาชีพ
        if not matched_gesture:
            matched_gesture = alt_cycle[alt_idx % len(alt_cycle)]
            alt_idx += 1

        # คำนวณเวลาแสดงผลตามความยาวประโยค (ไวและกระชับ 1.4 - 2.6 วินาที/ประโยค)
        word_len = len(clean_sent)
        duration = min(2.6, max(1.3, round(word_len * 0.045, 2)))

        sequence.append({
            "timestamp": ts,
            "sentence": clean_sent,
            "gesture": matched_gesture,
            "label": matched_label,
            "duration": duration
        })

    return sequence

# ==========================================
# 4. โมดูลถอดเสียง (Faster-Whisper) + YouTube Auto-Fallback
# ==========================================
@st.cache_resource
def load_whisper_model():
    from faster_whisper import WhisperModel
    return WhisperModel("base", device="cpu", compute_type="int8")

def format_seconds(sec: float) -> str:
    mins = int(sec // 60)
    secs = int(sec % 60)
    return f"{mins:02d}:{secs:02d}"

def transcribe_audio_to_segments(file_path: str):
    """ถอดเสียงเป็นซับไทยพร้อม Timestamp รายประโยค"""
    model = load_whisper_model()
    segments, _ = model.transcribe(file_path, language="th", beam_size=5)
    result = []
    for seg in segments:
        ts = f"{format_seconds(seg.start)} - {format_seconds(seg.end)}"
        txt = seg.text.strip()
        if txt:
            result.append((ts, txt))
    return result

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

def download_youtube_audio(url: str) -> str:
    """ดูดเฉพาะไฟล์เสียงจาก YouTube กรณีที่คลิปไม่มีคำบรรยาย (Subtitles)"""
    import yt_dlp
    temp_dir = tempfile.mkdtemp()
    out_tmpl = os.path.join(temp_dir, "yt_audio.%(ext)s")
    ydl_opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return ydl.prepare_filename(info)

def process_youtube_smart(yt_url: str):
    """
    ระบบอัจฉริยะ 2 ชั้น:
    ชั้นที่ 1: ดึงคำบรรยายจาก YouTube ทันที (เร็วมาก)
    ชั้นที่ 2: หากคลิปไม่มีคำบรรยาย -> ดูดเสียงด้วย yt-dlp แล้วถอดเสียงสร้างซับไทยด้วย Faster-Whisper อัตโนมัติ
    """
    vid_id = extract_youtube_id(yt_url)
    if not vid_id:
        raise ValueError("ลิงก์ YouTube ไม่ถูกต้อง กรุณาตรวจสอบอีกครั้ง")

    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        transcript_list = YouTubeTranscriptApi.list_transcripts(vid_id)
        try:
            transcript = transcript_list.find_transcript(['th', 'en'])
        except Exception:
            transcript = next(iter(transcript_list))
        fetched = transcript.fetch()

        # รวมคำบรรยายสั้นๆ ให้เป็นประโยคที่อ่านลื่นไหล
        segments = []
        buf_text = []
        buf_start = None
        buf_end = 0.0

        for item in fetched:
            if buf_start is None:
                buf_start = item['start']
            buf_text.append(item['text'].strip())
            buf_end = item['start'] + item.get('duration', 2.0)

            if len(" ".join(buf_text)) >= 45 or item['text'].strip().endswith((".", "?", "!", "ครับ", "ค่ะ")):
                ts = f"{format_seconds(buf_start)} - {format_seconds(buf_end)}"
                segments.append((ts, " ".join(buf_text)))
                buf_text = []
                buf_start = None

        if buf_text and buf_start is not None:
            ts = f"{format_seconds(buf_start)} - {format_seconds(buf_end)}"
            segments.append((ts, " ".join(buf_text)))

        return segments, "ดึงคำบรรยายจาก YouTube สำเร็จ"

    except Exception:
        # Fallback: คลิปนี้ไม่มีซับ -> สกัดเสียงมาถอดเป็นซับไทยด้วย AI
        audio_path = download_youtube_audio(yt_url)
        segments = transcribe_audio_to_segments(audio_path)
        return segments, "คลิปนี้ไม่มีคำบรรยาย ระบบจึงถอดเสียงสร้างซับไทยให้อัตโนมัติเรียบร้อยแล้ว!"

# ==========================================
# 5. สรุปใจความสำคัญเพื่อศึกษาต่อ (Study Notes)
# ==========================================
STOPWORDS = {
    "ที่", "ซึ่ง", "อัน", "และ", "หรือ", "แต่", "ก็", "จะ", "ได้", "ให้", "ว่า",
    "เป็น", "คือ", "มี", "ใน", "ของ", "กับ", "จาก", "ถึง", "อยู่", "แล้ว", "นะ",
    "ครับ", "ค่ะ", "คะ", "จ้า", "เลย", "มาก", "นี้", "นั้น", "โน้น", "การ", "ความ",
    "อย่าง", "แบบ", "ไป", "มา", "ขึ้น", "ลง", "เข้า", "ออก", "กัน", "เอง", "ด้วย"
}

def summarize_for_study(full_text: str, max_points: int = 4):
    if not full_text or not full_text.strip():
        return [], []

    clean_text = re.sub(r'\s+', ' ', full_text).strip()
    words = word_tokenize(clean_text, engine="newmm", keep_whitespace=False)

    tagged = pos_tag(words, engine="perceptron", corpus="orchid")
    content_words = [
        w for w, pos in tagged
        if len(w) >= 2 and w not in STOPWORDS and re.match(r'^[\u0E00-\u0E7Fa-zA-Z]+$', w)
        and (pos.startswith("N") or pos.startswith("V"))
    ]
    word_freq = Counter(content_words)
    top_keywords = [w for w, _ in word_freq.most_common(8)]

    raw_sentences = sent_tokenize(clean_text)
    if len(raw_sentences) <= 1:
        chunks = []
        current = []
        for w in words:
            current.append(w)
            if len(current) >= 16 and w in {"ครับ", "ค่ะ", "แล้ว", "นะ", "ด้วย", "กัน", "เลย", "ได้"}:
                chunks.append("".join(current).strip())
                current = []
        if current:
            chunks.append("".join(current).strip())
        raw_sentences = [c for c in chunks if len(c) > 10]

    scored_sentences = []
    for idx, sent in enumerate(raw_sentences):
        s_words = word_tokenize(sent, engine="newmm", keep_whitespace=False)
        if len(s_words) < 3:
            continue
        score = sum(word_freq.get(w, 0) for w in s_words) / (len(s_words) ** 0.7)
        if idx == 0 or idx == len(raw_sentences) - 1:
            score *= 1.15
        scored_sentences.append((idx, sent.strip(), score))

    top_scored = sorted(scored_sentences, key=lambda x: x[2], reverse=True)[:max_points]
    ordered_points = [item[1] for item in sorted(top_scored, key=lambda x: x[0])]

    if not ordered_points and clean_text:
        ordered_points = [clean_text]

    return ordered_points, top_keywords

# ==========================================
# 6. ตัวแสดงผลอวตาร 3D (พื้นหลังดำเข้มสนิท + 2 มือระดับประโยค + ซับไทยเรียลไทม์)
# ==========================================
def render_3d_avatar(phrase_sequence, speed_multiplier=1.0):
    seq_json = json.dumps(phrase_sequence, ensure_ascii=False)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        body {{
            margin: 0;
            overflow: hidden;
            background: #020106;
            font-family: 'Prompt', sans-serif;
        }}
        #canvas-container {{
            width: 100vw;
            height: 540px;
            position: relative;
            background: radial-gradient(circle at 50% 42%, #0B0817 0%, #020106 85%);
        }}
        #subtitle-box {{
            position: absolute;
            bottom: 14px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(5, 4, 12, 0.94);
            border: 2px solid #A855F7;
            padding: 12px 24px;
            border-radius: 18px;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.9);
            text-align: center;
            width: 86%;
            max-width: 620px;
            z-index: 10;
        }}
        #current-sentence {{
            font-size: 19px;
            font-weight: 600;
            color: #FFFFFF;
            margin: 0;
            line-height: 1.45;
        }}
        #gesture-tag {{
            font-size: 12px;
            color: #C084FC;
            margin: 4px 0 0 0;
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
            border: 1px solid rgba(216, 180, 254, 0.55);
            color: #FFFFFF;
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: 0.2s;
        }}
        .ctrl-btn:hover {{
            background: #9333EA;
        }}
    </style>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    </head>
    <body>
    <div id="canvas-container">
        <div id="controls">
            <button class="ctrl-btn" onclick="replaySequence()">🔄 เล่นซ้ำทั้งคลิป</button>
            <button class="ctrl-btn" onclick="resetCamera()">🎥 มุมตรง</button>
        </div>
        <div id="subtitle-box">
            <p id="current-sentence">พร้อมแปลภาษามือระดับประโยค 💜</p>
            <p id="gesture-tag">ใช้สองมือสื่อความหมายต่อเนื่อง | ลากเมาส์หมุนดู 360°</p>
        </div>
    </div>

    <script>
        const sequence = {seq_json};
        const speedMult = {speed_multiplier};

        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();

        const camera = new THREE.PerspectiveCamera(42, container.clientWidth / container.clientHeight, 0.1, 100);
        camera.position.set(0, 1.46, 3.6);
        camera.lookAt(0, 1.35, 0);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.setPixelRatio(window.devicePixelRatio);
        container.appendChild(renderer.domElement);

        // แสงสว่างสูงเฉพาะตัวอวตารและมือ บนฉากหลังดำสนิท
        const hemiLight = new THREE.HemisphereLight(0xffffff, 0x1e1638, 1.05);
        scene.add(hemiLight);

        const frontLight = new THREE.DirectionalLight(0xffffff, 1.15);
        frontLight.position.set(1.2, 3.2, 4.5);
        scene.add(frontLight);

        const rimLight = new THREE.DirectionalLight(0xd8b4fe, 0.85);
        rimLight.position.set(-2.5, 2.2, -2.0);
        scene.add(rimLight);

        const skinMat = new THREE.MeshStandardMaterial({{ color: 0xFFE9DA, roughness: 0.4 }});
        const shirtMat = new THREE.MeshStandardMaterial({{ color: 0xA855F7, roughness: 0.45 }});
        const shirtTrimMat = new THREE.MeshStandardMaterial({{ color: 0x7E22CE, roughness: 0.4 }});
        const hairMat = new THREE.MeshStandardMaterial({{ color: 0x3B235A, roughness: 0.6 }});
        const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x140A26, roughness: 0.2 }});
        const blushMat = new THREE.MeshStandardMaterial({{ color: 0xF472B6, roughness: 0.5 }});
        const fingerEdgeMat = new THREE.LineBasicMaterial({{ color: 0xFFFFFF, transparent: true, opacity: 0.9 }});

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

        // ท่าภาษามือแบบ 2 มือ (2-Handed Conversational Poses) สื่อสารระดับประโยค
        const POSES = {{
            IDLE: {{
                rShoulder: [-0.25, 0.25, -0.15], rElbow: [-1.1, 0.2, 0], rWrist: [0, 0, 0], rFingers: [0.2, 0.2, 0.2, 0.2],
                lShoulder: [-0.25, -0.25, 0.15], lElbow: [-1.1, -0.2, 0], lWrist: [0, 0, 0], lFingers: [0.2, 0.2, 0.2, 0.2],
                head: [0, 0, 0]
            }},
            GREETING_2H: {{
                rShoulder: [-0.55, 0.35, -0.35], rElbow: [-1.55, 0.2, 0], rWrist: [0, 0.3, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.55, -0.35, 0.35], lElbow: [-1.55, -0.2, 0], lWrist: [0, -0.3, 0], lFingers: [0, 0, 0, 0],
                head: [0.12, 0, 0]
            }},
            THANK_2H: {{
                rShoulder: [-0.7, 0.35, -0.3], rElbow: [-1.45, 0.2, 0], rWrist: [-0.25, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.5, -0.35, 0.25], lElbow: [-1.3, -0.25, 0], lWrist: [-0.15, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.14, 0, 0]
            }},
            SORRY_2H: {{
                rShoulder: [-0.55, 0.55, -0.2], rElbow: [-1.65, 0, 0], rWrist: [0, 0, 0], rFingers: [1.2, 1.2, 1.2, 1.2],
                lShoulder: [-0.45, -0.45, 0.2], lElbow: [-1.45, 0, 0], lWrist: [0, 0, 0], lFingers: [0.5, 0.5, 0.5, 0.5],
                head: [0.12, 0, 0.05]
            }},
            LOVE_2H: {{
                rShoulder: [-0.65, 0.65, -0.2], rElbow: [-1.75, 0, 0], rWrist: [0, 0.3, 0], rFingers: [0.85, 0.85, 0.85, 0.85],
                lShoulder: [-0.65, -0.65, 0.2], lElbow: [-1.75, 0, 0], lWrist: [0, -0.3, 0], lFingers: [0.85, 0.85, 0.85, 0.85],
                head: [0.05, 0, -0.05]
            }},
            HAPPY_2H: {{
                rShoulder: [-0.6, 0.3, -0.45], rElbow: [-1.35, 0, 0], rWrist: [-0.3, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.6, -0.3, 0.45], lElbow: [-1.35, 0, 0], lWrist: [-0.3, 0, 0], lFingers: [0, 0, 0, 0],
                head: [-0.08, 0, 0]
            }},
            STUDY_2H: {{
                rShoulder: [-0.6, 0.35, -0.22], rElbow: [-1.25, 0.35, 0], rWrist: [-0.2, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.6, -0.35, 0.22], lElbow: [-1.25, -0.35, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.12, 0, 0]
            }},
            UNDERSTAND_2H: {{
                rShoulder: [-0.68, 0.25, -0.5], rElbow: [-1.7, 0, 0], rWrist: [0, 0, 0], rFingers: [0, 1.25, 1.25, 1.25],
                lShoulder: [-0.45, -0.3, 0.2], lElbow: [-1.25, -0.2, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [-0.08, 0, 0]
            }},
            CONFUSED_2H: {{
                rShoulder: [-0.6, 0.3, -0.45], rElbow: [-1.55, 0, 0], rWrist: [0.2, 0, 0], rFingers: [0.65, 0.65, 0.65, 0.65],
                lShoulder: [-0.55, -0.3, 0.4], lElbow: [-1.45, 0, 0], lWrist: [0.2, 0, 0], lFingers: [0.65, 0.65, 0.65, 0.65],
                head: [0.05, 0.14, 0.1]
            }},
            QUESTION_2H: {{
                rShoulder: [-0.72, 0.25, -0.38], rElbow: [-1.2, 0, 0], rWrist: [-0.25, 0, 0], rFingers: [0.3, 1.1, 1.1, 1.1],
                lShoulder: [-0.55, -0.3, 0.3], lElbow: [-1.25, -0.2, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.06, -0.1, 0.1]
            }},
            HELP_2H: {{
                rShoulder: [-0.62, 0.38, -0.22], rElbow: [-1.25, 0.25, 0], rWrist: [0, 0, 0], rFingers: [1.0, 1.0, 1.0, 1.0],
                lShoulder: [-0.58, -0.38, 0.22], lElbow: [-1.2, -0.4, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.05, 0, 0]
            }},
            SELF_2H: {{
                rShoulder: [-0.5, 0.55, -0.15], rElbow: [-1.8, 0, 0], rWrist: [0, 0.45, 0], rFingers: [0, 1.2, 1.2, 1.2],
                lShoulder: [-0.4, -0.3, 0.2], lElbow: [-1.2, -0.2, 0], lWrist: [0, 0, 0], lFingers: [0.2, 0.2, 0.2, 0.2],
                head: [0.04, 0, 0]
            }},
            AUDIENCE_2H: {{
                rShoulder: [-0.8, 0.2, -0.25], rElbow: [-0.75, 0.1, 0], rWrist: [-0.2, 0, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.8, -0.2, 0.25], lElbow: [-0.75, -0.1, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0, 0, 0]
            }},
            EAT_DRINK_2H: {{
                rShoulder: [-0.75, 0.35, -0.25], rElbow: [-1.8, 0, 0], rWrist: [-0.2, 0.35, 0], rFingers: [0.75, 0.75, 0.75, 0.75],
                lShoulder: [-0.45, -0.35, 0.2], lElbow: [-1.3, -0.3, 0], lWrist: [0, 0, 0], lFingers: [0, 0, 0, 0],
                head: [0.04, 0, 0]
            }},
            SUMMARY_2H: {{
                rShoulder: [-0.65, 0.4, -0.25], rElbow: [-1.45, 0.35, 0], rWrist: [0, 0.3, 0], rFingers: [0.6, 0.6, 0.6, 0.6],
                lShoulder: [-0.65, -0.4, 0.25], lElbow: [-1.45, -0.35, 0], lWrist: [0, -0.3, 0], lFingers: [0.6, 0.6, 0.6, 0.6],
                head: [0.08, 0, 0]
            }},
            AGREE_2H: {{
                rShoulder: [-0.6, 0.25, -0.35], rElbow: [-1.35, 0, 0], rWrist: [0.3, 0, 0], rFingers: [1.2, 1.2, 1.2, 1.2],
                lShoulder: [-0.5, -0.25, 0.25], lElbow: [-1.25, 0, 0], lWrist: [0.2, 0, 0], lFingers: [0.4, 0.4, 0.4, 0.4],
                head: [0.14, 0, 0]
            }},
            DISAGREE_2H: {{
                rShoulder: [-0.68, 0.25, -0.38], rElbow: [-1.3, 0, 0], rWrist: [0, 0.4, 0], rFingers: [0, 0, 1.2, 1.2],
                lShoulder: [-0.68, -0.25, 0.38], lElbow: [-1.3, 0, 0], lWrist: [0, -0.4, 0], lFingers: [0, 0, 1.2, 1.2],
                head: [0, 0.16, 0]
            }},
            EXPLAIN_A_2H: {{
                rShoulder: [-0.62, 0.35, -0.35], rElbow: [-1.28, 0.2, 0], rWrist: [-0.25, 0.3, 0], rFingers: [0, 0, 0, 0],
                lShoulder: [-0.55, -0.3, 0.28], lElbow: [-1.35, -0.2, 0], lWrist: [-0.15, -0.2, 0], lFingers: [0.2, 0.2, 0.2, 0.2],
                head: [0.03, -0.06, 0]
            }},
            EXPLAIN_B_2H: {{
                rShoulder: [-0.55, 0.3, -0.28], rElbow: [-1.35, 0.2, 0], rWrist: [-0.15, 0.2, 0], rFingers: [0.2, 0.2, 0.2, 0.2],
                lShoulder: [-0.62, -0.35, 0.35], lElbow: [-1.28, -0.2, 0], lWrist: [-0.25, -0.3, 0], lFingers: [0, 0, 0, 0],
                head: [0.03, 0.06, 0]
            }},
            EMPHASIS_2H: {{
                rShoulder: [-0.68, 0.3, -0.32], rElbow: [-1.22, 0.15, 0], rWrist: [-0.2, 0, 0], rFingers: [0, 0.9, 0.9, 0.9],
                lShoulder: [-0.68, -0.3, 0.32], lElbow: [-1.22, -0.15, 0], lWrist: [-0.2, 0, 0], lFingers: [0, 0.9, 0.9, 0.9],
                head: [0.06, 0, 0]
            }}
        }};

        let currentIndex = 0;
        let stepTimer = 0;
        let targetPose = POSES.IDLE;
        let isPlaying = sequence.length > 0;

        const sentEl = document.getElementById('current-sentence');
        const tagEl = document.getElementById('gesture-tag');

        function updateStepUI() {{
            if (!sequence || sequence.length === 0) {{
                targetPose = POSES.IDLE;
                sentEl.innerText = "พร้อมแปลภาษามือระดับประโยค 💜";
                tagEl.innerText = "วางลิงก์ YouTube หรืออัปโหลดไฟล์ด้านซ้าย";
                return;
            }}
            if (currentIndex >= sequence.length) {{
                isPlaying = false;
                targetPose = POSES.IDLE;
                sentEl.innerText = "✅ แปลครบทุกประโยคแล้ว";
                tagEl.innerText = "กด '🔄 เล่นซ้ำทั้งคลิป' เพื่อทบทวนอีกครั้ง";
                return;
            }}
            const item = sequence[currentIndex];
            sentEl.innerText = item.sentence;
            tagEl.innerText = `⏱️ [${{item.timestamp}}] • บริบทท่า: ${{item.label}} (${{currentIndex + 1}}/${{sequence.length}})`;
            targetPose = POSES[item.gesture] || POSES.EXPLAIN_A_2H;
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

        function resetCamera() {{ rotY = 0; }}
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
                const currentDur = (sequence[currentIndex].duration || 1.6) / speedMult;
                stepTimer += dt;
                if (stepTimer >= currentDur) {{
                    stepTimer = 0;
                    currentIndex++;
                    updateStepUI();
                }}
            }}

            // ความไวการขยับแขนและมือแบบกระชับต่อเนื่อง (dt * 12)
            const smooth = Math.min(1, dt * 12.0);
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

            // เพิ่มจังหวะการขยับมือ 2 ข้างให้ดูมีชีวิตชีวาตามจังหวะการพูด
            if (isPlaying && sequence[currentIndex]) {{
                const wave = Math.sin(elapsed * 10);
                rightArm.wrist.rotation.z += wave * 0.03;
                leftArm.wrist.rotation.z -= wave * 0.03;
                rightArm.elbow.rotation.x += Math.cos(elapsed * 8) * 0.02;
                leftArm.elbow.rotation.x -= Math.cos(elapsed * 8) * 0.02;
            }}

            torso.position.y = 0.95 + Math.sin(elapsed * 2.4) * 0.008;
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
    components.html(html_code, height=550)

# ==========================================
# 7. ส่วนแสดงผลหลัก (Main UI)
# ==========================================
st.markdown("""
<div class="hero-header">
    <h1>💜 ED-PULSE | ล่ามภาษามือไทยอัจฉริยะ (ระดับประโยค)</h1>
    <p>ถอดเสียง • ซับไทย • แปลภาษามือ 2 มือแบบประโยคต่อเนื่อง • สรุปใจความสำคัญเพื่อศึกษาต่อ</p>
</div>
""", unsafe_allow_html=True)

default_segments = [
    ("00:00 - 00:04", "สวัสดีครับ ยินดีต้อนรับเข้าสู่บทเรียนออนไลน์ของเราในวันนี้"),
    ("00:04 - 00:09", "ระบบนี้จะช่วยถอดเสียงและสร้างซับไทยอัตโนมัติแม้คลิปจะไม่มีคำบรรยาย"),
    ("00:09 - 00:14", "พร้อมแปลงเป็นภาษามือสองมือระดับประโยคที่เข้าใจง่ายและรวดเร็ว"),
    ("00:14 - 00:18", "และสรุปใจความสำคัญด้านล่างเพื่อให้ทุกคนนำไปทบทวนต่อได้ทันที ขอบคุณครับ")
]

if "subtitle_segments" not in st.session_state:
    st.session_state.subtitle_segments = default_segments
if "phrase_sequence" not in st.session_state:
    st.session_state.phrase_sequence = text_to_phrase_sign_sequence(default_segments)
if "status_note" not in st.session_state:
    st.session_state.status_note = ""

col_left, col_right = st.columns([1.05, 1.15], gap="large")

with col_left:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    tab_yt, tab_media, tab_text = st.tabs([
        "📺 ลิงก์ YouTube (รองรับคลิปไม่มีซับ)",
        "🎙️ อัปโหลดไฟล์เสียง / วิดีโอ",
        "💬 พิมพ์ข้อความ"
    ])

    with tab_yt:
        yt_url = st.text_input("วางลิงก์วิดีโอ YouTube:", placeholder="https://www.youtube.com/watch?v=...")
        if st.button("▶️ ถอดเสียง สร้างซับไทย และแปลภาษามือ", use_container_width=True):
            if not yt_url.strip():
                st.warning("กรุณาวางลิงก์ YouTube ก่อนครับ")
            else:
                with st.spinner("กำลังตรวจสอบคำบรรยาย (หากไม่มีซับ ระบบจะสกัดเสียงมาถอดเป็นซับไทยอัตโนมัติ)..."):
                    try:
                        segs, info_msg = process_youtube_smart(yt_url)
                        st.session_state.subtitle_segments = segs
                        st.session_state.phrase_sequence = text_to_phrase_sign_sequence(segs)
                        st.session_state.status_note = info_msg
                        st.success(info_msg)
                    except Exception as e:
                        st.error(f"ไม่สามารถดึงข้อมูลจากลิงก์นี้ได้: {e}")

    with tab_media:
        uploaded_file = st.file_uploader(
            "อัปโหลดไฟล์เสียงหรือวิดีโอการสอน (MP3, WAV, M4A, MP4, MOV)",
            type=["mp3", "wav", "m4a", "mp4", "mov"]
        )
        if uploaded_file is not None:
            if st.button("🎧 ถอดเสียง สร้างซับไทย และแปลภาษามือ", use_container_width=True):
                with st.spinner("กำลังถอดเสียงภาษาไทยเป็นซับไตเติลด้วย Faster-Whisper..."):
                    temp_path = os.path.join(tempfile.gettempdir(), uploaded_file.name)
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    segs = transcribe_audio_to_segments(temp_path)
                    st.session_state.subtitle_segments = segs
                    st.session_state.phrase_sequence = text_to_phrase_sign_sequence(segs)
                    st.success("ถอดเสียงและสร้างซับไทยเรียบร้อยแล้ว!")

    with tab_text:
        raw_input = st.text_area(
            "พิมพ์หรือวางเนื้อหาบทเรียนภาษาไทย (ขึ้นบรรทัดใหม่เพื่อแบ่งประโยค):",
            value="\n".join([s[1] for s in st.session_state.subtitle_segments]),
            height=110
        )
        if st.button("💜 แปลเป็นภาษามือระดับประโยค & สรุปเนื้อหา", use_container_width=True):
            lines = [line.strip() for line in raw_input.splitlines() if line.strip()]
            segs = [(f"00:{i*4:02d} - 00:{(i+1)*4:02d}", line) for i, line in enumerate(lines)]
            st.session_state.subtitle_segments = segs
            st.session_state.phrase_sequence = text_to_phrase_sign_sequence(segs)

    st.markdown('</div>', unsafe_allow_html=True)

    # กล่องแสดงซับไทยเต็มรูปแบบ (Thai Subtitles)
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("💬 ซับไทยจากการถอดเสียง (Thai Subtitles)")
    subs_html = "".join([
        f'<div style="margin-bottom:6px;"><span class="ts-badge">{ts}</span>{txt}</div>'
        for ts, txt in st.session_state.subtitle_segments
    ])
    st.markdown(f'<div class="subtitle-scroll">{subs_html}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # กล่องสรุปเนื้อหาของคลิปเพื่อศึกษาต่อ
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📝 สรุปเนื้อหาของคลิปเพื่อศึกษาต่อ")
    full_transcript_text = " ".join([s[1] for s in st.session_state.subtitle_segments])
    key_points, keywords = summarize_for_study(full_transcript_text)

    if key_points:
        points_md = "\n".join([f"- **{idx}.** {pt}" for idx, pt in enumerate(key_points, 1)])
        st.markdown(f'<div class="summary-box">{points_md}</div>', unsafe_allow_html=True)

    if keywords:
        st.markdown("**🔑 คำศัพท์สำคัญในบทเรียน:**")
        kw_html = "".join([f'<span class="kw-chip">#{kw}</span>' for kw in keywords])
        st.markdown(kw_html, unsafe_allow_html=True)

    study_note_txt = (
        "=== บันทึกสรุปเนื้อหาและซับไทย (ED-PULSE) ===\n\n"
        "📌 สรุปใจความสำคัญ:\n" + "\n".join([f"{i}. {p}" for i, p in enumerate(key_points, 1)]) +
        "\n\n🔑 คำศัพท์สำคัญ: " + ", ".join(keywords) +
        "\n\n💬 ซับไทยทั้งหมด:\n" + "\n".join([f"[{ts}] {txt}" for ts, txt in st.session_state.subtitle_segments])
    )
    st.download_button(
        label="📥 ดาวน์โหลดสรุปบทเรียน + ซับไทย (.txt)",
        data=study_note_txt,
        file_name="ED_PULSE_Summary_And_Subtitles.txt",
        mime="text/plain",
        use_container_width=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    speed_mult = st.slider(
        "⚡ ปรับความเร็วในการทำท่าภาษามือ (1.0x = จังหวะล่ามสนทนาปกติ):",
        min_value=0.7,
        max_value=1.8,
        value=1.1,
        step=0.1
    )
    render_3d_avatar(st.session_state.phrase_sequence, speed_multiplier=speed_mult)
    st.markdown('</div>', unsafe_allow_html=True)
