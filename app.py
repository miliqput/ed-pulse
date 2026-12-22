import streamlit as st
import streamlit.components.v1 as components
import os
import re
import tempfile
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
import whisper

# ตั้งค่าหน้าเว็บให้เรียบง่าย กว้างเต็มจอ
st.set_page_config(
    page_title="ED-PULSE | เว็บเรียนรู้วิดีโอและภาษามือ 3D",
    page_icon="🤟",
    layout="wide"
)

# สไตล์ CSS เพื่อให้หน้าเว็บดูสะอาด ใช้งานง่ายสำหรับผู้เรียนและครู
st.markdown("""
<style>
    .main { background-color: #F8FAFC; }
    .stButton>button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stTextArea textarea {
        font-size: 16px;
        line-height: 1.6;
        border-radius: 10px;
    }
    .step-box {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ตัวแปรเก็บสถานะ
if "full_text" not in st.session_state:
    st.session_state.full_text = ""
if "sign_queue" not in st.session_state:
    st.session_state.sign_queue = "สวัสดี"
if "status_msg" not in st.session_state:
    st.session_state.status_msg = ""

# ฟังก์ชันโหลด Whisper (ใช้ cache เพื่อไม่ให้เว็บหมุนค้าง)
@st.cache_resource
def load_whisper_model():
    return whisper.load_model("base")

# ฟังก์ชันสกัด Video ID จากลิงก์ YouTube
def get_video_id(url):
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(regex, url)
    return match.group(1) if match else None

# ระบบดึงข้อมูล YouTube แบบ 3 ชั้น (ลดโอกาสโดนบล็อก IP)
def fetch_youtube_text(url):
    video_id = get_video_id(url)
    if not video_id:
        return None, "ลิงก์ YouTube ไม่ถูกต้อง"

    # ชั้นที่ 1: ดึงซับผ่าน youtube-transcript-api (เร็วสุด)
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=['th', 'en'])
        text = " ".join([t['text'] for t in transcript])
        return text, "ดึงคำบรรยายสำเร็จ (วิธีที่ 1: Transcript API)"
    except Exception:
        pass

    # ชั้นที่ 2: ใช้ yt-dlp จำลองเป็นมือถือ (Android/iOS) เพื่อหลบการบล็อก HTTP 403
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extractor_args': {'youtube': {'player_client': ['android', 'ios']}},
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(tempfile.gettempdir(), '%(id)s.%(ext)s'),
    }
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            ydl_opts['outtmpl'] = os.path.join(tmpdir, 'audio.%(ext)s')
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                audio_file = ydl.prepare_filename(info)
                
            # ถอดเสียงด้วย Whisper
            model = load_whisper_model()
            result = model.transcribe(audio_file, language="th")
            return result["text"], "ถอดเสียงสำเร็จ (วิธีที่ 2: Mobile Client + Whisper)"
    except Exception as e:
        return None, f"YouTube บล็อก IP ของเซิร์ฟเวอร์ชั่วคราว ({str(e)[:80]}...) แนะนำให้อัปโหลดไฟล์เสียง/วิดีโอ หรือวางข้อความด้านล่างแทนครับ"

# ฟังก์ชันสร้างไฟล์ SRT อย่างง่าย
def generate_srt(text):
    lines = [line.strip() for line in text.replace("\n", " ").split(".") if line.strip()]
    srt_output = ""
    for i, line in enumerate(lines, 1):
        start_sec = (i - 1) * 4
        end_sec = i * 4
        srt_output += f"{i}\n00:00:{start_sec:02d},000 --> 00:00:{end_sec:02d},000\n{line}\n\n"
    return srt_output

# โค้ด Three.js อวตาร 3D แบบสมูทเหมือนคนจริง (มีลมหายใจ, กระพริบตา, นิ้วครบ 5 นิ้ว, ท่าทางต่อเนื่อง)
def render_3d_avatar(text_to_sign):
    safe_text = text_to_sign.replace('"', '\\"').replace('\n', ' ')
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ margin: 0; overflow: hidden; background: #0B1120; font-family: sans-serif; }}
            #info {{
                position: absolute; bottom: 16px; left: 50%; transform: translateX(-50%);
                background: rgba(15, 23, 42, 0.85); color: #F8FAFC;
                padding: 10px 22px; border-radius: 999px; font-size: 16px;
                border: 1px solid rgba(56, 189, 248, 0.4);
                box-shadow: 0 4px 20px rgba(0,0,0,0.4);
                text-align: center; min-width: 240px;
            }}
            #badge {{
                position: absolute; top: 12px; left: 12px;
                background: #0EA5E9; color: white; font-size: 12px; font-weight: bold;
                padding: 4px 10px; border-radius: 6px;
            }}
        </style>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    </head>
    <body>
        <div id="badge">3D Sign Avatar • Smooth Motion</div>
        <div id="info">กำลังแปล: <strong id="word-display">พร้อมแสดงท่าทาง</strong></div>
        <script>
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0x0B1120); // พื้นหลังสีกรมท่าเข้ม เห็นมือชัด

            const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 100);
            camera.position.set(0, 1.45, 3.6);
            camera.lookAt(0, 1.25, 0);

            const renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(window.innerWidth, window.innerHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            renderer.shadowMap.enabled = true;
            document.body.appendChild(renderer.domElement);

            // แสงสว่างแบบสตูดิโอเพื่อให้เห็นมิติของนิ้วมือชัดเจน
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
            scene.add(ambientLight);
            const keyLight = new THREE.DirectionalLight(0xfff5e6, 0.9);
            keyLight.position.set(2, 4, 3);
            scene.add(keyLight);
            const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.5);
            rimLight.position.set(-2, 2, -2);
            scene.add(rimLight);

            // วัสดุสีผิวและเสื้อผ้าที่สบายตา
            const skinMat = new THREE.MeshStandardMaterial({{ color: 0xf4c7a1, roughness: 0.45, metalness: 0.05 }});
            const shirtMat = new THREE.MeshStandardMaterial({{ color: 0x1e3a8a, roughness: 0.7 }});
            const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.1 }});
            const mouthMat = new THREE.MeshStandardMaterial({{ color: 0xc26c64, roughness: 0.5 }});

            const avatar = new THREE.Group();
            scene.add(avatar);

            // ลำตัว
            const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.24, 0.72, 24), shirtMat);
            torso.position.y = 1.05;
            avatar.add(torso);

            // คอและศีรษะ
            const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.16, 16), skinMat);
            neck.position.y = 1.48;
            avatar.add(neck);

            const headGroup = new THREE.Group();
            headGroup.position.set(0, 1.72, 0);
            avatar.add(headGroup);

            const head = new THREE.Mesh(new THREE.SphereGeometry(0.21, 32, 32), skinMat);
            headGroup.add(head);

            // ดวงตา (สามารถกระพริบได้)
            const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.025, 16, 16), eyeMat);
            leftEye.position.set(-0.075, 0.03, 0.185);
            const rightEye = new THREE.Mesh(new THREE.SphereGeometry(0.025, 16, 16), eyeMat);
            rightEye.position.set(0.075, 0.03, 0.185);
            headGroup.add(leftEye, rightEye);

            // ปากยิ้มอ่อน ๆ
            const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.04, 0.009, 8, 16, Math.PI), mouthMat);
            mouth.position.set(0, -0.055, 0.19);
            mouth.rotation.x = Math.PI;
            headGroup.add(mouth);

            // ฟังก์ชันสร้างแขนและมือครบ 5 นิ้วกลมมน
            function createArm(isLeft) {{
                const side = isLeft ? -1 : 1;
                const shoulder = new THREE.Group();
                shoulder.position.set(side * 0.34, 1.35, 0);

                const upperArm = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.058, 0.38, 16), shirtMat);
                upperArm.position.y = -0.19;
                shoulder.add(upperArm);

                const elbow = new THREE.Group();
                elbow.position.set(0, -0.38, 0);
                shoulder.add(elbow);

                const forearm = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.045, 0.34, 16), skinMat);
                forearm.position.y = -0.17;
                elbow.add(forearm);

                const hand = new THREE.Group();
                hand.position.set(0, -0.35, 0);
                elbow.add(hand);

                // ฝ่ามือ
                const palm = new THREE.Mesh(new THREE.BoxGeometry(0.095, 0.11, 0.035), skinMat);
                palm.position.y = -0.055;
                hand.add(palm);

                // สร้าง 5 นิ้วครบถ้วน
                const fingers = [];
                const fingerPositions = [
                    {{ x: side * -0.052, y: -0.04, len: 0.075, rotZ: side * -0.5 }}, // นิ้วโป้ง
                    {{ x: -0.033, y: -0.11, len: 0.09, rotZ: 0 }},                    // นิ้วชี้
                    {{ x: -0.01,  y: -0.11, len: 0.10, rotZ: 0 }},                    // นิ้วกลาง
                    {{ x: 0.014,  y: -0.11, len: 0.092, rotZ: 0 }},                   // นิ้วนาง
                    {{ x: 0.036,  y: -0.11, len: 0.075, rotZ: 0 }}                    // นิ้วก้อย
                ];

                fingerPositions.forEach(fp => {{
                    const fGroup = new THREE.Group();
                    fGroup.position.set(fp.x, fp.y, 0);
                    fGroup.rotation.z = fp.rotZ;
                    const fMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.009, fp.len, 10), skinMat);
                    fMesh.position.y = -fp.len / 2;
                    fGroup.add(fMesh);
                    hand.add(fGroup);
                    fingers.push(fGroup);
                }});

                avatar.add(shoulder);
                return {{ shoulder, elbow, hand, fingers }};
            }}

            const leftArm = createArm(true);
            const rightArm = createArm(false);

            // คลังท่าทางพื้นฐาน (สามารถเพิ่มคำศัพท์ได้เรื่อย ๆ)
            const poses = {{
                idle: {{
                    lS: [0.05, 0, -0.18], lE: [-0.25, 0, 0], lH: [0, 0, 0], lF: [0.1, 0.1, 0.1, 0.1, 0.1],
                    rS: [0.05, 0, 0.18],  rE: [-0.25, 0, 0], rH: [0, 0, 0], rF: [0.1, 0.1, 0.1, 0.1, 0.1]
                }},
                "สวัสดี": {{
                    lS: [-0.55, 0.3, -0.25], lE: [-1.1, 0.4, 0], lH: [0, 0.3, 0], lF: [0.05, 0, 0, 0, 0],
                    rS: [-0.55, -0.3, 0.25], rE: [-1.1, -0.4, 0], rH: [0, -0.3, 0], rF: [0.05, 0, 0, 0, 0]
                }},
                "ขอบคุณ": {{
                    lS: [-0.35, 0.2, -0.2], lE: [-1.3, 0.3, 0], lH: [0.1, 0.2, 0], lF: [0.1, 0, 0, 0, 0],
                    rS: [-0.35, -0.2, 0.2], rE: [-1.3, -0.3, 0], rH: [0.1, -0.2, 0], rF: [0.1, 0, 0, 0, 0]
                }},
                "ฉัน": {{
                    lS: [0.05, 0, -0.18], lE: [-0.25, 0, 0], lH: [0, 0, 0], lF: [0.1, 0.1, 0.1, 0.1, 0.1],
                    rS: [-0.45, -0.3, 0.2], rE: [-1.4, -0.5, 0], rH: [0, -0.8, 0], rF: [1.1, 0.0, 1.3, 1.3, 1.3]
                }},
                "เรียนรู้": {{
                    lS: [-0.4, 0.2, -0.2], lE: [-1.0, 0.3, 0], lH: [0, 0.5, 0], lF: [0.1, 0.1, 0.1, 0.1, 0.1],
                    rS: [-0.6, -0.2, 0.25], rE: [-1.2, -0.2, 0], rH: [0.2, 0, 0], rF: [0.2, 0.2, 0.2, 0.2, 0.2]
                }}
            }};

            // แยกคำจากข้อความที่ส่งมา
            const rawText = "{safe_text}".trim();
            const knownWords = Object.keys(poses).filter(k => k !== "idle");
            let sequence = [];
            knownWords.forEach(w => {{
                if (rawText.includes(w)) sequence.push(w);
            }});
            if (sequence.length === 0) sequence = ["สวัสดี", "เรียนรู้", "ขอบคุณ"];

            let currentIdx = 0;
            let lastSwitch = Date.now();
            const wordDuration = 2200; // แสดงคำละ 2.2 วินาที เพื่อความชัดเจนไม่รีบ

            function lerp(a, b, t) {{ return a + (b - a) * t; }}

            function applySmoothPose(arm, targetRotS, targetRotE, targetRotH, targetFingers, speed) {{
                arm.shoulder.rotation.x = lerp(arm.shoulder.rotation.x, targetRotS[0], speed);
                arm.shoulder.rotation.y = lerp(arm.shoulder.rotation.y, targetRotS[1], speed);
                arm.shoulder.rotation.z = lerp(arm.shoulder.rotation.z, targetRotS[2], speed);
                arm.elbow.rotation.x = lerp(arm.elbow.rotation.x, targetRotE[0], speed);
                arm.elbow.rotation.y = lerp(arm.elbow.rotation.y, targetRotE[1], speed);
                arm.elbow.rotation.z = lerp(arm.elbow.rotation.z, targetRotE[2], speed);
                arm.hand.rotation.x = lerp(arm.hand.rotation.x, targetRotH[0], speed);
                arm.hand.rotation.y = lerp(arm.hand.rotation.y, targetRotH[1], speed);
                arm.hand.rotation.z = lerp(arm.hand.rotation.z, targetRotH[2], speed);
                arm.fingers.forEach((f, i) => {{
                    f.rotation.x = lerp(f.rotation.x, targetFingers[i], speed * 1.2);
                }});
            }}

            function animate() {{
                requestAnimationFrame(animate);
                const now = Date.now();
                const t = now * 0.001;

                // สลับคำศัพท์อย่างต่อเนื่อง
                if (now - lastSwitch > wordDuration) {{
                    currentIdx = (currentIdx + 1) % sequence.length;
                    lastSwitch = now;
                }}
                const currentWord = sequence[currentIdx];
                document.getElementById("word-display").innerText = currentWord;
                const p = poses[currentWord] || poses.idle;

                // Smooth transition ด้วยความเร็ว 0.07 ให้ดูเหมือนคนจริงขยับ ไม่กระชาก
                applySmoothPose(leftArm, p.lS, p.lE, p.lH, p.lF, 0.07);
                applySmoothPose(rightArm, p.rS, p.rE, p.rH, p.rF, 0.07);

                // Idle Breathing (หายใจเบา ๆ)
                torso.position.y = 1.05 + Math.sin(t * 1.8) * 0.008;
                headGroup.position.y = 1.72 + Math.sin(t * 1.8) * 0.008;
                headGroup.rotation.y = Math.sin(t * 0.7) * 0.06;

                // Blink (กระพริบตาทุก 3.5 วินาที)
                const blinkPhase = (t % 3.5);
                const eyeScale = (blinkPhase > 3.35) ? 0.1 : 1.0;
                leftEye.scale.y = lerp(leftEye.scale.y, eyeScale, 0.4);
                rightEye.scale.y = lerp(rightEye.scale.y, eyeScale, 0.4);

                renderer.render(scene, camera);
            }}
            animate();
        </script>
    </body>
    </html>
    """
    components.html(html_code, height=440)

# ---------------- ส่วนหน้าตาเว็บไซต์ (UI ใช้งานง่ายที่สุด) ----------------
st.title("🤟 ED-PULSE: เว็บเรียนรู้วิดีโอและแปลภาษามือ 3D")
st.caption("ออกแบบให้ใช้งานง่ายสำหรับผู้เรียน ครู และผู้บกพร่องทางการได้ยิน รองรับทั้งคอมพิวเตอร์และ iPad")

col_left, col_right = st.columns([1.05, 1.0], gap="large")

with col_left:
    st.subheader("1️⃣ เลือกแหล่งข้อมูลวิดีโอ/ข้อความ")
    tab_yt, tab_file, tab_text = st.tabs(["🔗 ลิงก์ YouTube", "📁 อัปโหลดวิดีโอ/เสียง", "✍️ พิมพ์ข้อความเอง"])

    with tab_yt:
        yt_url = st.text_input("วางลิงก์ YouTube ที่นี่", placeholder="https://www.youtube.com/watch?v=...")
        if st.button("ดึงเสียงและข้อความจาก YouTube", type="primary", use_container_width=True):
            if yt_url:
                with st.spinner("กำลังดึงข้อมูลด้วยระบบกันบล็อก IP..."):
                    text, msg = fetch_youtube_text(yt_url)
                    if text:
                        st.session_state.full_text = text
                        st.session_state.sign_queue = text
                        st.success(msg)
                    else:
                        st.warning(msg)
            else:
                st.error("กรุณาวางลิงก์ YouTube ก่อนกดปุ่มครับ")

    with tab_file:
        uploaded_file = st.file_uploader("อัปโหลดไฟล์ MP4, MP3, WAV, M4A (ไม่โดน YouTube บล็อก 100%)", type=["mp4", "mp3", "wav", "m4a"])
        if uploaded_file and st.button("ถอดเสียงภาษาไทยด้วย AI (Whisper)", type="primary", use_container_width=True):
            with st.spinner("กำลังถอดเสียงภาษาไทย กรุณารอสักครู่..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name
                model = load_whisper_model()
                result = model.transcribe(tmp_path, language="th")
                st.session_state.full_text = result["text"]
                st.session_state.sign_queue = result["text"]
                os.remove(tmp_path)
                st.success("ถอดเสียงเสร็จเรียบร้อย!")

    with tab_text:
        manual_input = st.text_area("พิมพ์ประโยคที่ต้องการให้แปลเป็นภาษามือ", value="สวัสดี ฉันมาเรียนรู้ ขอบคุณ", height=110)
        if st.button("นำไปแสดงบนอวตาร 3D", type="primary", use_container_width=True):
            st.session_state.full_text = manual_input
            st.session_state.sign_queue = manual_input

    st.subheader("2️⃣ แก้ไขข้อความ & ดาวน์โหลดซับไตเติล")
    edited_text = st.text_area("ตรวจสอบหรือแก้ไขคำให้ตรงตามที่ต้องการแปล:", value=st.session_state.full_text, height=130)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("อัปเดตท่าทางตามข้อความนี้", use_container_width=True):
            st.session_state.sign_queue = edited_text
    with c2:
        if edited_text:
            srt_data = generate_srt(edited_text)
            st.download_button("⬇️ ดาวน์โหลดไฟล์ .SRT", data=srt_data, file_name="edpulse_subtitle.srt", mime="text/plain", use_container_width=True)

with col_right:
    st.subheader("3️⃣ อวตารภาษามือ 3D (Smooth Motion)")
    render_3d_avatar(st.session_state.sign_queue)
    st.info("💡 **เคล็ดลับ:** ตอนนี้โมเดลรองรับคำศัพท์ตัวอย่าง `สวัสดี`, `ขอบคุณ`, `ฉัน`, `เรียนรู้` สามารถเพิ่มท่าทางใหม่ ๆ ในตัวแปร `poses` ของโค้ดเพื่อให้แปลได้ตรงกับทุกคำศัพท์ในบทเรียนครับ")
