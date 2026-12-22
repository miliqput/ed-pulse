import streamlit as st
import streamlit.components.v1 as components
import os
import re
import json
import tempfile
import requests
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
import whisper

# ตั้งค่าหน้าเว็บให้รองรับหน้าจอ iPad/แท็บเล็ต และคอมพิวเตอร์อย่างพอดี
st.set_page_config(
    page_title="ED-PULSE | เว็บเรียนรู้วิดีโอและภาษามือ 3D",
    page_icon="🤟",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ปรับ CSS ให้เข้ากับหน้าจอทุกขนาด (Responsive) และไม่ให้บีบอัดจนล้น
st.markdown("""
<style>
    .main { background-color: #F8FAFC; }
    div[data-testid="column"] {
        padding: 10px;
        background: white;
        border-radius: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        margin-bottom: 15px;
    }
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        width: 100%;
    }
    .stTextArea textarea {
        font-size: 15px;
        line-height: 1.5;
        border-radius: 8px;
    }
    .badge-info {
        background-color: #E0F2FE;
        color: #0369A1;
        padding: 6px 12px;
        border-radius: 6px;
        font-size: 13px;
        font-weight: 500;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- คลังคำศัพท์ภาษามือไทย TSL_DICT ----------------
TSL_DICT = {
    # --- การทักทาย / มารยาท ---
    "สวัสดี": ("HELLO", "greet", "ยิ้ม", "ยกมือขวาแตะข้างขมับแล้วยิ้ม"),
    "ขอบคุณ": ("THANK-YOU", "thank", "ยิ้ม", "แบมือขวาแตะอกแล้วเคลื่อนออกด้านหน้า"),
    "ขอบคุณมาก": ("THANK-YOU-BIG", "thank_big", "ยิ้ม", "ยกสองมือแตะอกแล้วก้มหัวเล็กน้อย"),
    "ขอโทษ": ("SORRY", "sorry", "เศร้า", "กำมือขวาแตะอกแล้ววนเป็นวงกลม"),
    "ยินดี": ("GLAD", "happy", "ยิ้ม", "ยกสองมือขึ้นยิ้มแย้ม"),
    "สบายดี": ("FINE", "thumb_up", "ยิ้ม", "ชูนิ้วโป้งขวาแล้วยิ้ม"),
    "ไม่สบาย": ("SICK", "touch_forehead", "ไม่สบาย", "แตะหน้าผากพร้อมทำสีหน้าไม่สบาย"),

    # --- สรรพนาม / บุคคล ---
    "ฉัน": ("I/ME", "point_self", "ปกติ", "ชี้เข้าหาตัวเองที่กลางอก"),
    "ผม": ("I/ME", "point_self", "ปกติ", "ชี้เข้าหาตัวเองที่กลางอก"),
    "หนู": ("I/ME", "point_self", "ปกติ", "ชี้เข้าหาตัวเองที่กลางอก"),
    "เรา": ("WE", "chest_center", "ปกติ", "กวาดนิ้วรอบหน้าอก"),
    "คุณ": ("YOU", "point_front", "ปกติ", "ชี้ออกไปด้านหน้าตรงๆ"),
    "เธอ": ("YOU", "point_front", "ปกติ", "ชี้ออกไปด้านหน้าตรงๆ"),
    "เขา": ("HE/SHE", "point_side", "ปกติ", "ชี้ไปด้านข้าง"),
    "ครู": ("TEACHER", "touch_shoulder", "ปกติ", "แตะที่ไหล่ซ้าย"),
    "อาจารย์": ("TEACHER", "touch_shoulder", "ปกติ", "แตะที่ไหล่ซ้าย"),
    "นักเรียน": ("STUDENT", "chest_center", "ปกติ", "ทำท่ารวมมือระดับอก"),
    "เพื่อน": ("FRIEND", "heart", "ยิ้ม", "สองมือประสานใกล้หน้าอก"),

    # --- เวลา ---
    "วันนี้": ("TODAY", "time_now", "ปกติ", "ชี้สองมือลงด้านหน้าลำตัว"),
    "ตอนนี้": ("NOW", "time_now", "ปกติ", "ชี้สองมือลงด้านหน้าลำตัว"),
    "พรุ่งนี้": ("TOMORROW", "time_forward", "ปกติ", "โบกมือไปด้านหน้า"),
    "อนาคต": ("FUTURE", "time_forward", "ปกติ", "เคลื่อนมือขวาไปข้างหน้า"),
    "เมื่อวาน": ("YESTERDAY", "time_back", "ปกติ", "ชูนิ้วโป้งชี้ข้ามไหล่ไปด้านหลัง"),
    "อดีต": ("PAST", "time_back", "ปกติ", "ชูนิ้วโป้งชี้ข้ามไหล่ไปด้านหลัง"),
    "เวลา": ("TIME", "wrist_tap", "ปกติ", "แตะที่ข้อมือซ้ายเหมือนชูนาฬิกา"),
    "กี่โมง": ("WHAT-TIME", "wrist_tap", "เลิกคิ้ว", "แตะข้อมือซ้ายพร้อมเลิกคิ้ว"),

    # --- กริยา / ห้องเรียน / การเรียนรู้ ---
    "เรียน": ("LEARN", "touch_forehead", "ปกติ", "ยกมือขวาเข้าหาหน้าผากเหมือนรับความรู้"),
    "สอน": ("TEACH", "time_forward", "ปกติ", "เคลื่อนมือออกจากหน้าผากไปข้างหน้า"),
    "เข้าใจ": ("UNDERSTAND", "nod", "ยิ้ม", "กำมือขวาแล้วพยักหน้า"),
    "ไม่เข้าใจ": ("NOT-UNDERSTAND", "negate", "ส่ายหน้า", "กางมือสองข้างแล้วส่ายหน้า"),
    "ถาม": ("ASK", "question", "เลิกคิ้ว", "ยกนิ้วชี้ขึ้นด้านหน้าพร้อมเลิกคิ้ว"),
    "ตอบ": ("ANSWER", "point_front", "ปกติ", "ชี้นิ้วออกไปด้านหน้า"),
    "มา": ("COME", "point_self", "ปกติ", "กวักมือเข้าหาตัว"),
    "ไป": ("GO", "point_front", "ปกติ", "ชี้นิ้วออกไปข้างหน้า"),
    "เรื่อง": ("TOPIC", "chest_center", "ปกติ", "ทำมือระดับอกเพื่อเปิดประเด็น"),
    "สูตรคูณ": ("MULTIPLY", "rotate_both", "ปกติ", "หมุนสองมือสลับกันระดับอก"),
    "คณิต": ("MATH", "rotate_both", "ปกติ", "หมุนสองมือสลับกันระดับอก"),
    "ดู": ("LOOK", "touch_nose", "ปกติ", "ชี้ใกล้ดวงตา/จมูกแล้วมองตรง"),
    "ฟัง": ("LISTEN", "touch_ear_mouth", "ปกติ", "ชี้ไปที่ข้างใบหู"),
    "พูด": ("SPEAK", "touch_mouth", "ปกติ", "ชี้ที่ริมฝีปากแล้วขยับออก"),
    "บอก": ("TELL", "touch_mouth", "ปกติ", "แตะปากแล้วผายออก"),
    "กิน": ("EAT", "touch_mouth", "ยิ้ม", "ทำมือป้อนเข้าปาก"),
    "ดื่ม": ("DRINK", "touch_mouth", "ปกติ", "ทำมือยกแก้วเข้าหาปาก"),
    "ทำ": ("DO", "rotate_both", "ปกติ", "หมุนสองมือด้านหน้าลำตัว"),
    "บ้าน": ("HOME", "roof", "ปกติ", "ทำมือรูปหลังคาบ้าน"),
    "โรงเรียน": ("SCHOOL", "roof", "ปกติ", "ทำมือรูปหลังคา/อาคาร"),

    # --- อารมณ์ / ความรู้สึก ---
    "รัก": ("LOVE", "heart", "ยิ้ม", "ทำมือ 🤟 ทั้งสองข้างระดับอก"),
    "ชอบ": ("LIKE", "heart", "ยิ้ม", "วางมือใกล้หัวใจแล้วยิ้ม"),
    "ดี": ("GOOD", "thumb_up", "ยิ้ม", "ชูนิ้วโป้งขวา"),
    "ดีมาก": ("VERY-GOOD", "thumb_up", "ยิ้ม", "ชูนิ้วโป้งขวาสูงขึ้น"),
    "ดีใจ": ("HAPPY", "happy", "ยิ้ม", "ยกสองมือขึ้นสูงยิ้มกว้าง"),
    "สนุก": ("FUN", "raise_high", "ยิ้ม", "ยกสองมือขึ้นสูง"),
    "ใช่": ("YES", "nod", "ยิ้ม", "กำมือขวาแล้วพยักหน้า"),
    "ไม่": ("NO", "negate", "ส่ายหน้า", "กางมือสองข้างแล้วส่ายหน้า"),
    "ไม่ใช่": ("NO", "negate", "ส่ายหน้า", "กางมือสองข้างแล้วส่ายหน้า"),
    "ไม่มี": ("NONE", "negate", "ส่ายหน้า", "ส่ายมือทั้งสองข้างระดับอก"),
    "ไหม": ("QUESTION", "question", "เลิกคิ้ว", "ยกนิ้วชี้ขึ้นพร้อมเลิกคิ้ว"),
    "อะไร": ("WHAT", "question", "เลิกคิ้ว", "แบมือ/ชี้ขึ้นพร้อมเลิกคิ้ว"),
    "ทำไม": ("WHY", "question", "เลิกคิ้ว", "ทำสีหน้าสงสัยเลิกคิ้ว"),
}

SORTED_KEYS = sorted(TSL_DICT.keys(), key=len, reverse=True)

def tokenize_thai_simple(text: str):
    clean = re.sub(r"\s+", " ", text.strip())
    if not clean:
        return []
    tokens = []
    i = 0
    n = len(clean)
    while i < n:
        if clean[i] == " ":
            i += 1
            continue
        matched = None
        for key in SORTED_KEYS:
            if clean.startswith(key, i):
                matched = key
                break
        if matched:
            tokens.append(matched)
            i += len(matched)
        else:
            start = i
            while i < n and clean[i] != " ":
                if any(clean.startswith(k, i) for k in SORTED_KEYS):
                    break
                i += 1
            unknown = clean[start:i].strip()
            if unknown:
                tokens.append(unknown)
    return tokens

def convert_thai_to_tsl_gloss(text: str) -> dict:
    original = (text or "").strip()
    if not original:
        return {"original": "", "gloss_sequence": "", "steps": []}
    tokens = tokenize_thai_simple(original)
    steps = []
    gloss_parts = []
    for tok in tokens:
        if tok in TSL_DICT:
            gloss, pose, nms, hint = TSL_DICT[tok]
            steps.append({
                "word": tok, "gloss": gloss, "mode": "SIGN",
                "pose": pose, "nms": nms, "hint": hint,
            })
            gloss_parts.append(tok)
        else:
            steps.append({
                "word": tok, "gloss": tok.upper(), "mode": "FINGERSPELL",
                "pose": "fingerspell", "nms": "ปกติ", "hint": f"สะกดนิ้วมือคำว่า '{tok}'",
            })
            gloss_parts.append(tok)
    return {
        "original": original,
        "gloss_sequence": " + ".join([f"[{g}]" for g in gloss_parts]),
        "steps": steps,
    }

# ---------------- Session State ----------------
if "full_text" not in st.session_state:
    st.session_state.full_text = "สวัสดี ฉันมาเรียนเรื่องคณิต เข้าใจ ขอบคุณมาก"
if "sign_queue" not in st.session_state:
    st.session_state.sign_queue = st.session_state.full_text

@st.cache_resource
def load_whisper_model():
    return whisper.load_model("base")

def get_video_id(url):
    match = re.search(r"(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})", url)
    return match.group(1) if match else None

# ฟังก์ชันดึงคำบรรยาย YouTube ด้วยระบบ Fallback พิเศษ (ป้องกัน Bot Block บน Cloud)
def fetch_youtube_text(url, cookies_path=None):
    video_id = get_video_id(url)
    if not video_id:
        return None, "ลิงก์ YouTube ไม่ถูกต้อง"

    # วิธีที่ 1: ดึงผ่าน API ภายนอก (Invidious / Piped) ที่ไม่แชร์ IP กับ Cloud
    proxies_api = [
        f"https://pipedapi.kavin.rocks/streams/{video_id}",
        f"https://api.piped.yt/streams/{video_id}",
        f"https://pipedapi.adminforge.de/streams/{video_id}"
    ]
    for api_url in proxies_api:
        try:
            r = requests.get(api_url, timeout=5)
            if r.status_code == 200:
                subs = r.json().get("subtitles", [])
                target = next((s for s in subs if s.get("code", "").startswith("th")), None) or \
                         next((s for s in subs if s.get("code", "").startswith("en")), None)
                if target and target.get("url"):
                    sub_res = requests.get(target["url"], timeout=5)
                    if sub_res.status_code == 200:
                        lines = [
                            ln.strip() for ln in sub_res.text.splitlines()
                            if ln.strip() and "-->" not in ln and not ln.strip().isdigit() and ln.strip() != "WEBVTT"
                        ]
                        clean_text = " ".join(lines)
                        if len(clean_text) > 5:
                            return clean_text, "ดึงคำบรรยายสำเร็จผ่าน API Bypass!"
        except Exception:
            continue

    # วิธีที่ 2: YouTube Transcript API
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=['th', 'en'])
        return " ".join([t['text'] for t in transcript]), "ดึงสำเร็จผ่าน Transcript API"
    except Exception:
        pass

    # วิธีที่ 3: ดึงผ่าน yt-dlp พร้อมจำลอง Android client
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extractor_args': {'youtube': {'player_client': ['android', 'tv_embedded']}},
        'format': 'bestaudio/best',
    }
    if cookies_path:
        ydl_opts['cookiefile'] = cookies_path
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            ydl_opts['outtmpl'] = os.path.join(tmpdir, 'audio.%(ext)s')
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                audio_file = ydl.prepare_filename(info)
            res = load_whisper_model().transcribe(audio_file, language="th")
            return res["text"], "ถอดเสียงจากวิดีโอสำเร็จ!"
    except Exception:
        return None, (
            "⚠️ YouTube บล็อก IP ของ Streamlit Cloud เนื่องจากตรวจพบ Bot\n"
            "แนะนำวิธีที่ง่ายและเร็วที่สุด:\n"
            "1. คัดลอกคำบรรยายจาก YouTube มาวางในแท็บ 'พิมพ์/วางซับเอง'\n"
            "2. อัปโหลดไฟล์วิดีโอ/เสียงในแท็บ 'อัปโหลดไฟล์'\n"
            "3. รันโปรเจกต์บนเครื่องตัวเอง (Local) จะไม่โดนบล็อกครับ"
        )

def generate_srt(text):
    words = text.replace("\n", " ").split()
    chunks = [" ".join(words[i:i+6]) for i in range(0, len(words), 6)]
    return "".join(f"{i}\n00:00:{(i-1)*3:02d},000 --> 00:00:{i*3:02d},000\n{c}\n\n" for i, c in enumerate(chunks, 1))

# ---------------- 3D Avatar (Three.js) ----------------
def render_3d_avatar(steps_data, speed_mult=1.0):
    if not steps_data:
        steps_data = [{"word": "พร้อมแสดง", "gloss": "READY", "mode": "SIGN", "pose": "idle", "nms": "ปกติ", "hint": "ป้อนข้อความเพื่อแปล"}]
    steps_json = json.dumps(steps_data, ensure_ascii=False)

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ margin: 0; overflow: hidden; background: #090D16; font-family: sans-serif; }}
            #top-bar {{
                position: absolute; top: 10px; left: 10px; right: 10px;
                display: flex; justify-content: space-between; align-items: center;
                pointer-events: none;
            }}
            .badge {{
                background: rgba(14, 165, 233, 0.9); color: white; font-size: 11px;
                font-weight: bold; padding: 4px 10px; border-radius: 5px;
            }}
            #controls {{ pointer-events: auto; display: flex; gap: 5px; }}
            button {{
                background: rgba(30, 41, 59, 0.92); color: #F8FAFC;
                border: 1px solid #475569; border-radius: 5px;
                padding: 4px 10px; cursor: pointer; font-size: 11px; font-weight: bold;
            }}
            button:hover {{ background: #334155; }}
            #info {{
                position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
                background: rgba(15, 23, 42, 0.93); color: #F8FAFC;
                padding: 8px 18px; border-radius: 12px; font-size: 15px;
                border: 1.5px solid #38BDF8; text-align: center;
                min-width: 260px; max-width: 90%;
                box-shadow: 0 4px 20px rgba(0,0,0,0.5);
            }}
            #hint-display {{ font-size: 11px; color: #94A3B8; margin-top: 3px; }}
            #nms-badge {{
                display: inline-block; margin-left: 6px; padding: 1px 6px;
                border-radius: 999px; font-size: 10px; background: #1E3A8A; color: #BAE6FD;
            }}
        </style>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    </head>
    <body>
        <div id="top-bar">
            <div class="badge">ED-PULSE 3D • TSL_DICT</div>
            <div id="controls">
                <button onclick="togglePlay()" id="playBtn">⏸ หยุด</button>
                <button onclick="prevWord()">◀ ก่อนหน้า</button>
                <button onclick="nextWord()">ถัดไป ▶</button>
            </div>
        </div>
        <div id="info">
            <div><strong id="word-display" style="color:#38BDF8;">...</strong> <span id="gloss-display" style="font-size:12px; color:#E2E8F0;"></span> <span id="nms-badge">ปกติ</span></div>
            <div id="hint-display">...</div>
        </div>
        <script>
            const steps = {steps_json};
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0x090D16);

            const camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.1, 100);
            camera.position.set(0, 1.40, 2.65);
            camera.lookAt(0, 1.30, 0);

            const renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(window.innerWidth, window.innerHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            document.body.appendChild(renderer.domElement);

            scene.add(new THREE.AmbientLight(0xffffff, 0.75));
            const keyLight = new THREE.DirectionalLight(0xfff8f0, 1.0);
            keyLight.position.set(2, 3, 4);
            scene.add(keyLight);
            const fillLight = new THREE.DirectionalLight(0x38bdf8, 0.45);
            fillLight.position.set(-3, 2, 2);
            scene.add(fillLight);

            const skinMat = new THREE.MeshStandardMaterial({{ color: 0xf6cbb0, roughness: 0.4 }});
            const shirtMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.8 }});
            const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x0f172a, roughness: 0.1 }});
            const mouthMat = new THREE.MeshStandardMaterial({{ color: 0xc26c64, roughness: 0.5 }});

            const avatar = new THREE.Group();
            scene.add(avatar);

            const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.23, 0.70, 24), shirtMat);
            torso.position.y = 1.02;
            avatar.add(torso);

            const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.085, 0.16, 16), skinMat);
            neck.position.y = 1.45;
            avatar.add(neck);

            const headGroup = new THREE.Group();
            headGroup.position.set(0, 1.68, 0);
            avatar.add(headGroup);

            headGroup.add(new THREE.Mesh(new THREE.SphereGeometry(0.195, 32, 32), skinMat));
            const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.023, 16, 16), eyeMat);
            leftEye.position.set(-0.068, 0.03, 0.175);
            const rightEye = new THREE.Mesh(new THREE.SphereGeometry(0.023, 16, 16), eyeMat);
            rightEye.position.set(0.068, 0.03, 0.175);
            headGroup.add(leftEye, rightEye);

            const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.038, 0.008, 8, 16, Math.PI), mouthMat);
            mouth.position.set(0, -0.055, 0.18);
            mouth.rotation.x = Math.PI;
            headGroup.add(mouth);

            function createArm(isAvatarRightArm) {{
                const side = isAvatarRightArm ? -1 : 1;
                const shoulder = new THREE.Group();
                shoulder.position.set(side * 0.32, 1.32, 0);

                const upperArm = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.052, 0.34, 16), shirtMat);
                upperArm.position.y = -0.17;
                shoulder.add(upperArm);

                const elbow = new THREE.Group();
                elbow.position.set(0, -0.34, 0);
                shoulder.add(elbow);

                const forearm = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.042, 0.30, 16), skinMat);
                forearm.position.y = -0.15;
                elbow.add(forearm);

                const hand = new THREE.Group();
                hand.position.set(0, -0.31, 0);
                elbow.add(hand);

                const palm = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.105, 0.032), skinMat);
                palm.position.y = -0.052;
                hand.add(palm);

                const fingerOrder = [
                    {{ x: side * 0.056,  y: -0.035, len: 0.068, rotZ: side * -0.45 }},
                    {{ x: side * 0.033,  y: -0.102, len: 0.088, rotZ: 0 }},
                    {{ x: side * 0.011,  y: -0.105, len: 0.098, rotZ: 0 }},
                    {{ x: side * -0.012, y: -0.102, len: 0.090, rotZ: 0 }},
                    {{ x: side * -0.035, y: -0.098, len: 0.072, rotZ: 0 }}
                ];

                const fingers = [];
                fingerOrder.forEach(fp => {{
                    const fGroup = new THREE.Group();
                    fGroup.position.set(fp.x, fp.y, 0);
                    fGroup.rotation.z = fp.rotZ;
                    const fMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.010, 0.008, fp.len, 10), skinMat);
                    fMesh.position.y = -fp.len / 2;
                    fGroup.add(fMesh);
                    const tip = new THREE.Mesh(new THREE.SphereGeometry(0.010, 8, 8), skinMat);
                    tip.position.y = -fp.len;
                    fGroup.add(tip);
                    hand.add(fGroup);
                    fingers.push(fGroup);
                }});

                avatar.add(shoulder);
                return {{ shoulder, elbow, hand, fingers }};
            }}

            const rightArm = createArm(true);
            const leftArm = createArm(false);

            const POSES = {{
                idle: {{
                    rS: [-0.25, 0.0, -0.18], rE: [-0.65, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.1, 0.1, 0.1, 0.1, 0.1],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                greet: {{
                    rS: [-1.35, -0.1, -0.35], rE: [-1.20, 0.30, 0.0], rH: [0.0, 0.3, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.25,  0.0,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                thank: {{
                    rS: [-0.75, 0.25, -0.20], rE: [-1.20, 0.35, 0.0], rH: [0.25, 0.6, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                thank_big: {{
                    rS: [-0.70,  0.35, -0.20], rE: [-1.30,  0.55, 0.0], rH: [0.2,  1.35, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.70, -0.35,  0.20], lE: [-1.30, -0.55, 0.0], lH: [0.2, -1.35, 0.0], lF: [0.0, 0.0, 0.0, 0.0, 0.0]
                }},
                sorry: {{
                    rS: [-0.65, 0.30, -0.18], rE: [-1.45, 0.50, 0.0], rH: [0.0, 1.2, 0.0], rF: [1.2, 1.3, 1.3, 1.3, 1.3],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                happy: {{
                    rS: [-1.15, -0.1, -0.45], rE: [-0.85, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-1.15,  0.1,  0.45], lE: [-0.85, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.0, 0.0, 0.0, 0.0, 0.0]
                }},
                thumb_up: {{
                    rS: [-0.95, 0.0, -0.25], rE: [-0.95, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.0, 1.35, 1.35, 1.35, 1.35],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                touch_forehead: {{
                    rS: [-1.45, 0.1, -0.25], rE: [-1.25, 0.35, 0.0], rH: [0.1, 0.6, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                point_self: {{
                    rS: [-0.60, 0.20, -0.18], rE: [-1.55, 0.45, 0.0], rH: [0.0, 2.2, 0.0], rF: [1.0, 0.0, 1.4, 1.4, 1.4],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                chest_center: {{
                    rS: [-0.70,  0.22, -0.20], rE: [-1.10,  0.30, 0.0], rH: [0.3,  0.4, 0.0], rF: [0.1, 0.1, 0.1, 0.1, 0.1],
                    lS: [-0.70, -0.22,  0.20], lE: [-1.10, -0.30, 0.0], lH: [0.3, -0.4, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                point_front: {{
                    rS: [-1.15, 0.0, -0.10], rE: [-0.40, 0.0, 0.0], rH: [0.1, 0.0, 0.0], rF: [1.0, 0.0, 1.4, 1.4, 1.4],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                point_side: {{
                    rS: [-0.85, -0.55, -0.65], rE: [-0.35, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [1.0, 0.0, 1.4, 1.4, 1.4],
                    lS: [-0.25,  0.00,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                touch_shoulder: {{
                    rS: [-0.85, 0.55, -0.10], rE: [-1.35, 0.35, 0.0], rH: [0.2, 0.6, 0.0], rF: [0.2, 0.1, 0.1, 0.1, 0.1],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                heart: {{
                    rS: [-0.75,  0.25, -0.22], rE: [-1.15,  0.35, 0.0], rH: [0.0,  0.2, 0.0], rF: [0.0, 0.0, 1.35, 1.35, 0.0],
                    lS: [-0.75, -0.25,  0.22], lE: [-1.15, -0.35, 0.0], lH: [0.0, -0.2, 0.0], lF: [0.0, 0.0, 1.35, 1.35, 0.0]
                }},
                time_now: {{
                    rS: [-0.45,  0.10, -0.25], rE: [-0.55, 0.0, 0.0], rH: [-0.4, 0.0, 0.0], rF: [1.0, 0.0, 1.3, 1.3, 1.3],
                    lS: [-0.45, -0.10,  0.25], lE: [-0.55, 0.0, 0.0], lH: [-0.4, 0.0, 0.0], lF: [1.0, 0.0, 1.3, 1.3, 1.3]
                }},
                time_forward: {{
                    rS: [-1.05, 0.0, -0.20], rE: [-0.55, 0.0, 0.0], rH: [0.3, 0.0, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                time_back: {{
                    rS: [-1.15, -0.25, -0.35], rE: [-1.25, -0.3, 0.0], rH: [0.0, -0.5, 0.0], rF: [0.0, 1.3, 1.3, 1.3, 1.3],
                    lS: [-0.25,  0.00,  0.18], lE: [-0.65,  0.0, 0.0], lH: [0.0,  0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                wrist_tap: {{
                    rS: [-0.75,  0.25, -0.18], rE: [-1.15,  0.30, 0.0], rH: [0.2, 0.0, 0.0], rF: [1.0, 0.0, 1.3, 1.3, 1.3],
                    lS: [-0.75, -0.20,  0.18], lE: [-1.10, -0.30, 0.0], lH: [0.6, 0.0, 0.0], lF: [0.2, 0.2, 0.2, 0.2, 0.2]
                }},
                nod: {{
                    rS: [-0.95, 0.0, -0.25], rE: [-0.95, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [1.1, 1.2, 1.2, 1.2, 1.2],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                negate: {{
                    rS: [-0.90, -0.15, -0.45], rE: [-0.70, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-0.90,  0.15,  0.45], lE: [-0.70, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.0, 0.0, 0.0, 0.0, 0.0]
                }},
                question: {{
                    rS: [-1.15, -0.10, -0.25], rE: [-0.85, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [1.0, 0.45, 1.4, 1.4, 1.4],
                    lS: [-0.25,  0.00,  0.18], lE: [-0.65, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                rotate_both: {{
                    rS: [-0.75,  0.15, -0.28], rE: [-1.00,  0.20, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.3, 0.3, 0.3, 0.3, 0.3],
                    lS: [-0.75, -0.15,  0.28], lE: [-1.00, -0.20, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.3, 0.3, 0.3, 0.3, 0.3]
                }},
                touch_nose: {{
                    rS: [-1.30, 0.10, -0.18], rE: [-1.35, 0.35, 0.0], rH: [0.0, 0.2, 0.0], rF: [1.0, 0.0, 1.3, 1.3, 1.3],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                touch_ear_mouth: {{
                    rS: [-1.25, -0.15, -0.32], rE: [-1.35, 0.10, 0.0], rH: [0.0, 0.0, 0.0], rF: [1.0, 0.0, 1.3, 1.3, 1.3],
                    lS: [-0.25,  0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                touch_mouth: {{
                    rS: [-1.15, 0.15, -0.18], rE: [-1.40, 0.40, 0.0], rH: [0.0, 0.4, 0.0], rF: [0.4, 0.1, 0.2, 0.3, 0.4],
                    lS: [-0.25, 0.00,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                roof: {{
                    rS: [-1.10,  0.25, -0.25], rE: [-1.05,  0.35, 0.0], rH: [0.0,  0.3, 0.65], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-1.10, -0.25,  0.25], lE: [-1.05, -0.35, 0.0], lH: [0.0, -0.3, -0.65], lF: [0.0, 0.0, 0.0, 0.0, 0.0]
                }},
                raise_high: {{
                    rS: [-1.85, -0.10, -0.35], rE: [-0.45, 0.0, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.0, 0.0, 0.0, 0.0, 0.0],
                    lS: [-1.85,  0.10,  0.35], lE: [-0.45, 0.0, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.0, 0.0, 0.0, 0.0, 0.0]
                }},
                fingerspell: {{
                    rS: [-0.95, 0.0, -0.28], rE: [-0.95, 0.15, 0.0], rH: [0.0, 0.0, 0.0], rF: [0.2, 0.0, 0.6, 0.8, 0.2],
                    lS: [-0.25, 0.0,  0.18], lE: [-0.65, 0.00, 0.0], lH: [0.0, 0.0, 0.0], lF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }}
            }};

            let currentIdx = 0;
            let isPlaying = true;
            let lastSwitch = Date.now();
            const wordDuration = Math.max(1200, 2600 / {speed_mult});

            window.togglePlay = function() {{
                isPlaying = !isPlaying;
                document.getElementById("playBtn").innerText = isPlaying ? "⏸ หยุด" : "▶ เล่น";
                lastSwitch = Date.now();
            }};
            window.nextWord = function() {{ currentIdx = (currentIdx + 1) % steps.length; lastSwitch = Date.now(); }};
            window.prevWord = function() {{ currentIdx = (currentIdx - 1 + steps.length) % steps.length; lastSwitch = Date.now(); }};

            function lerp(a, b, t) {{ return a + (b - a) * t; }}

            function applyPose(arm, s, e, h, f, speed) {{
                arm.shoulder.rotation.x = lerp(arm.shoulder.rotation.x, s[0], speed);
                arm.shoulder.rotation.y = lerp(arm.shoulder.rotation.y, s[1], speed);
                arm.shoulder.rotation.z = lerp(arm.shoulder.rotation.z, s[2], speed);
                arm.elbow.rotation.x = lerp(arm.elbow.rotation.x, e[0], speed);
                arm.elbow.rotation.y = lerp(arm.elbow.rotation.y, e[1], speed);
                arm.elbow.rotation.z = lerp(arm.elbow.rotation.z, e[2], speed);
                arm.hand.rotation.x = lerp(arm.hand.rotation.x, h[0], speed);
                arm.hand.rotation.y = lerp(arm.hand.rotation.y, h[1], speed);
                arm.hand.rotation.z = lerp(arm.hand.rotation.z, h[2], speed);
                arm.fingers.forEach((fg, i) => {{
                    fg.rotation.x = lerp(fg.rotation.x, -f[i], speed * 1.2);
                }});
            }}

            function animate() {{
                requestAnimationFrame(animate);
                const now = Date.now();
                const t = now * 0.001;

                if (isPlaying && now - lastSwitch > wordDuration) {{
                    currentIdx = (currentIdx + 1) % steps.length;
                    lastSwitch = now;
                }}

                const step = steps[currentIdx];
                document.getElementById("word-display").innerText = step.word;
                document.getElementById("gloss-display").innerText = "(" + step.gloss + ")";
                document.getElementById("nms-badge").innerText = step.nms;
                document.getElementById("hint-display").innerText = step.hint;

                const p = POSES[step.pose] || POSES.idle;
                applyPose(rightArm, p.rS, p.rE, p.rH, p.rF, 0.09);
                applyPose(leftArm, p.lS, p.lE, p.lH, p.lF, 0.09);

                if (step.pose === "rotate_both") {{
                    rightArm.hand.rotation.z += Math.sin(t * 6) * 0.12;
                    leftArm.hand.rotation.z -= Math.sin(t * 6) * 0.12;
                }} else if (step.pose === "sorry") {{
                    rightArm.shoulder.rotation.z += Math.sin(t * 5) * 0.04;
                }}

                let headX = 0, headY = 0;
                if (step.nms === "ส่ายหน้า") headY = Math.sin(t * 6) * 0.18;
                else if (step.pose === "nod") headX = Math.sin(t * 5) * 0.12;
                else if (step.nms === "เลิกคิ้ว") headX = -0.08;
                else if (step.nms === "เศร้า" || step.nms === "ไม่สบาย") headX = 0.09;

                headGroup.rotation.x = lerp(headGroup.rotation.x, headX, 0.1);
                headGroup.rotation.y = lerp(headGroup.rotation.y, headY, 0.1);

                torso.position.y = 1.02 + Math.sin(t * 1.6) * 0.006;
                headGroup.position.y = 1.68 + Math.sin(t * 1.6) * 0.006;
                const blink = (t % 3.8) > 3.65 ? 0.1 : 1.0;
                leftEye.scale.y = lerp(leftEye.scale.y, blink, 0.4);
                rightEye.scale.y = lerp(rightEye.scale.y, blink, 0.4);

                renderer.render(scene, camera);
            }}
            animate();
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=480, scrolling=False)

# ---------------- UI ส่วนแสดงผล ----------------
st.title("🤟 ED-PULSE: เว็บเรียนรู้วิดีโอและแปลภาษามือ 3D")
st.caption("ระบบเรียนรู้ดิจิทัล UDL เพื่อผู้บกพร่องทางการได้ยิน • คลังคำศัพท์ TSL_DICT • รองรับหน้าจอคอมและแท็บเล็ต")

col_l, col_r = st.columns([1.0, 1.0], gap="medium")

with col_l:
    st.markdown("### 1️⃣ เลือกแหล่งข้อมูล")
    tab_yt, tab_file, tab_text = st.tabs(["🔗 ลิงก์ YouTube", "📁 อัปโหลดวิดีโอ/เสียง", "✍️ พิมพ์/วางซับเอง"])

    with tab_yt:
        yt_url = st.text_input("วางลิงก์ YouTube", placeholder="https://www.youtube.com/watch?v=...")
        cookie_file = st.file_uploader("ตัวช่วย: อัปโหลด cookies.txt (กรณี YouTube บล็อก)", type=["txt"])
        
        if st.button("ดึงข้อความจาก YouTube", type="primary"):
            if yt_url:
                with st.spinner("กำลังลองดึงข้อมูลผ่านระบบ Proxy..."):
                    c_path = None
                    if cookie_file:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as cf:
                            cf.write(cookie_file.read())
                            c_path = cf.name
                    text, msg = fetch_youtube_text(yt_url, c_path)
                    if c_path and os.path.exists(c_path):
                        os.remove(c_path)
                    if text:
                        st.session_state.full_text = text
                        st.session_state.sign_queue = text
                        st.success(msg)
                    else:
                        st.warning(msg)
            else:
                st.error("กรุณาวางลิงก์ YouTube ก่อนครับ")

    with tab_file:
        up = st.file_uploader("อัปโหลดไฟล์ MP4, MP3, WAV, M4A", type=["mp4", "mp3", "wav", "m4a"])
        if up and st.button("ถอดเสียงภาษาไทยด้วย Whisper", type="primary"):
            with st.spinner("กำลังถอดเสียงภาษาไทย..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{up.name.split('.')[-1]}") as tmp:
                    tmp.write(up.read())
                    t_path = tmp.name
                res = load_whisper_model().transcribe(t_path, language="th")
                st.session_state.full_text = res["text"]
                st.session_state.sign_queue = res["text"]
                os.remove(t_path)
                st.success("ถอดเสียงเรียบร้อย!")

    with tab_text:
        manual = st.text_area("วางข้อความ หรือ ซับไตเติลที่คัดลอกมาจาก YouTube", value=st.session_state.full_text, height=120)
        if st.button("แสดงภาษามือจากข้อความนี้", type="primary"):
            st.session_state.full_text = manual
            st.session_state.sign_queue = manual

    st.markdown("### 2️⃣ ตรวจสอบข้อความ & ดาวน์โหลดซับ")
    edited = st.text_area("แก้ไขข้อความให้ตรงกับเนื้อหาที่ต้องการ:", value=st.session_state.full_text, height=100)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 อัปเดตท่าทาง", use_container_width=True):
            st.session_state.sign_queue = edited
    with c2:
        if edited:
            st.download_button("⬇️ โหลดไฟล์ .SRT", data=generate_srt(edited), file_name="edpulse.srt", mime="text/plain", use_container_width=True)

with col_r:
    st.markdown("### 3️⃣ อวตารภาษามือ 3D (Smooth Animation)")
    result_tsl = convert_thai_to_tsl_gloss(st.session_state.sign_queue)
    if result_tsl["gloss_sequence"]:
        st.markdown(f"<div class='badge-info'><b>ลำดับคำ (Gloss):</b> {result_tsl['gloss_sequence']}</div>", unsafe_allow_html=True)
    
    speed = st.slider("ปรับความเร็วท่าทาง (ช้า ↔ เร็ว)", 0.5, 2.0, 1.0, 0.1)
    render_3d_avatar(result_tsl["steps"], speed_mult=speed)
    st.caption("💡 รองรับคลังคำศัพท์ TSL_DICT 40+ คำ เช่น: สวัสดี, ขอบคุณ, เข้าใจ, ไม่เข้าใจ, เรียน, สอน, ครู, นักเรียน")
