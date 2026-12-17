import os
import re
import json
import tempfile
import streamlit as st
import streamlit.components.v1 as components
from youtube_transcript_api import YouTubeTranscriptApi
from faster_whisper import WhisperModel
import yt_dlp
from tsl_engine import convert_thai_to_tsl_gloss

st.set_page_config(page_title="ED-PULSE | แปลภาษาไทยเป็นภาษามือ", page_icon="🤟", layout="centered")

st.title("🤟 ED-PULSE: Thai-to-TSL Translator")
st.caption("ระบบแปลงเสียงพูด ข้อความ ไฟล์เสียง YouTube และ TikTok เป็นภาษามือไทย (TSL)")

@st.cache_resource
def load_whisper():
    return WhisperModel("base", device="cpu", compute_type="int8")

def extract_youtube_id(url: str):
    match = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None

def transcribe_audio_file(file_path: str) -> str:
    model = load_whisper()
    segments, _ = model.transcribe(file_path, language="th")
    return " ".join([seg.text.strip() for seg in segments])

def download_audio_with_ytdlp(url: str) -> str:
    tmp_dir = tempfile.mkdtemp()
    out_tmpl = os.path.join(tmp_dir, "audio.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "ios", "web"],
            }
        },
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        },
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "128",
        }],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    for f in os.listdir(tmp_dir):
        if f.endswith(".mp3"):
            return os.path.join(tmp_dir, f)
    raise RuntimeError("ไม่สามารถแปลงไฟล์เสียงจากลิงก์นี้ได้")

def render_avatar_player(steps: list):
    """โมเดล Avatar (SVG + JS) แสดงท่าทางและสีหน้า"""
    steps_json = json.dumps(steps, ensure_ascii=False)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ font-family: 'Segoe UI', Tahoma, sans-serif; margin: 0; padding: 8px; background: transparent; color: #1e293b; }}
      .card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px; max-width: 560px; margin: 0 auto; text-align: center; }}
      .stage {{ background: #f8fafc; border-radius: 12px; padding: 8px; position: relative; }}
      .badge {{ position: absolute; top: 10px; left: 10px; background: #0f172a; color: #fff; font-size: 12px; padding: 3px 9px; border-radius: 999px; }}
      .nms-badge {{ position: absolute; top: 10px; right: 10px; background: #fef3c7; color: #92400e; font-size: 12px; font-weight: 600; padding: 3px 9px; border-radius: 999px; border: 1px solid #fcd34d; }}
      svg {{ width: 100%; max-width: 260px; height: 235px; overflow: visible; }}
      .limb {{ transition: all 0.55s cubic-bezier(0.34, 1.56, 0.64, 1); stroke-linecap: round; stroke-linejoin: round; }}
      .word-title {{ font-size: 22px; font-weight: 700; color: #0284c7; margin: 8px 0 2px; }}
      .word-hint {{ font-size: 13px; color: #475569; min-height: 20px; }}
      .controls {{ margin-top: 12px; display: flex; justify-content: center; gap: 8px; }}
      button {{ border: none; padding: 7px 14px; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer; background: #0284c7; color: white; }}
      button.secondary {{ background: #e2e8f0; color: #1e293b; }}
      .progress {{ margin-top: 8px; font-size: 12px; color: #64748b; }}
    </style>
    </head>
    <body>
      <div class="card">
        <div class="stage">
          <div class="badge" id="modeBadge">SIGN</div>
          <div class="nms-badge" id="nmsBadge">สีหน้า: ปกติ</div>
          <svg viewBox="0 0 260 240">
            <path d="M85,235 L85,155 Q85,130 130,130 Q175,130 175,155 L175,235 Z" fill="#0284c7"/>
            <path d="M112,130 L130,160 L148,130 Z" fill="#e0f2fe"/>
            <rect x="119" y="110" width="22" height="24" rx="8" fill="#fdba74"/>
            <g id="headGroup" class="limb">
              <circle cx="130" cy="78" r="38" fill="#fed7aa" stroke="#f59e0b" stroke-width="1.5"/>
              <path d="M92,74 Q92,34 130,34 Q168,34 168,74 Q158,52 130,52 Q102,52 92,74 Z" fill="#1e293b"/>
              <path id="browL" class="limb" d="M108,68 Q115,65 122,68" stroke="#1e293b" stroke-width="3" fill="none"/>
              <path id="browR" class="limb" d="M138,68 Q145,65 152,68" stroke="#1e293b" stroke-width="3" fill="none"/>
              <circle cx="115" cy="78" r="4" fill="#1e293b"/>
              <circle cx="145" cy="78" r="4" fill="#1e293b"/>
              <path id="mouth" class="limb" d="M118,95 Q130,101 142,95" stroke="#9a3412" stroke-width="3" fill="none"/>
            </g>
            <polyline id="leftArm" class="limb" points="88,145 55,185 75,215" fill="none" stroke="#fdba74" stroke-width="14"/>
            <circle id="leftHand" class="limb" cx="75" cy="215" r="10" fill="#fb923c" stroke="#fff" stroke-width="2"/>
            <polyline id="rightArm" class="limb" points="172,145 205,185 185,215" fill="none" stroke="#fdba74" stroke-width="14"/>
            <circle id="rightHand" class="limb" cx="185" cy="215" r="10" fill="#fb923c" stroke="#fff" stroke-width="2"/>
          </svg>
        </div>
        <div class="word-title" id="wordTitle">-</div>
        <div class="word-hint" id="wordHint">-</div>
        <div class="controls">
          <button class="secondary" onclick="prevStep()">◀ ก่อนหน้า</button>
          <button id="playBtn" onclick="togglePlay()">⏸ หยุดเล่น</button>
          <button class="secondary" onclick="nextStep()">ถัดไป ▶</button>
        </div>
        <div class="progress" id="progressText">0 / 0</div>
      </div>

      <script>
        const steps = {steps_json};
        let idx = 0, playing = true, timer = null;
        const POSES = {{
          greet:          {{ la: "88,145 60,185 80,210", ra: "172,145 205,115 162,65", lh: [80,210], rh: [162,65] }},
          thank:          {{ la: "88,145 60,185 80,210", ra: "172,145 190,170 138,148", lh: [80,210], rh: [138,148] }},
          thank_big:      {{ la: "88,145 70,170 122,148", ra: "172,145 190,170 138,148", lh: [122,148], rh: [138,148] }},
          sorry:          {{ la: "88,145 85,180 122,165", ra: "172,145 170,180 138,158", lh: [122,165], rh: [138,158] }},
          thumb_up:       {{ la: "88,145 60,185 80,210", ra: "172,145 205,155 180,125", lh: [80,210], rh: [180,125] }},
          touch_forehead: {{ la: "88,145 60,185 80,210", ra: "172,145 195,95 152,58", lh: [80,210], rh: [152,58] }},
          touch_nose:     {{ la: "88,145 60,185 80,210", ra: "172,145 195,120 138,85", lh: [80,210], rh: [138,85] }},
          touch_mouth:    {{ la: "88,145 60,185 80,210", ra: "172,145 195,130 140,98", lh: [80,210], rh: [140,98] }},
          touch_neck:     {{ la: "88,145 60,185 80,210", ra: "172,145 190,140 138,118", lh: [80,210], rh: [138,118] }},
          touch_shoulder: {{ la: "88,145 60,185 80,210", ra: "172,145 188,125 100,140", lh: [80,210], rh: [100,140] }},
          heart:          {{ la: "88,145 78,175 128,158", ra: "172,145 182,175 132,158", lh: [128,158], rh: [132,158] }},
          happy:          {{ la: "88,145 48,125 65,85",   ra: "172,145 212,125 195,85", lh: [65,85], rh: [195,85] }},
          raise_high:     {{ la: "88,145 55,115 70,70",   ra: "172,145 205,115 190,70", lh: [70,70], rh: [190,70] }},
          question:       {{ la: "88,145 58,165 82,135",  ra: "172,145 202,165 178,135", lh: [82,135], rh: [178,135] }},
          negate:         {{ la: "88,145 52,165 72,142",  ra: "172,145 208,165 188,142", lh: [72,142], rh: [188,142] }},
          point_self:     {{ la: "88,145 60,185 80,210",  ra: "172,145 190,175 132,162", lh: [80,210], rh: [132,162] }},
          point_front:    {{ la: "88,145 60,185 80,210",  ra: "172,145 200,155 215,135", lh: [80,210], rh: [215,135] }},
          point_side:     {{ la: "88,145 60,185 80,210",  ra: "172,145 220,145 245,125", lh: [80,210], rh: [245,125] }},
          time_forward:   {{ la: "88,145 60,185 80,210",  ra: "172,145 205,135 225,110", lh: [80,210], rh: [225,110] }},
          time_back:      {{ la: "88,145 60,185 80,210",  ra: "172,145 205,125 188,75",  lh: [80,210], rh: [188,75] }},
          time_now:       {{ la: "88,145 75,180 115,190", ra: "172,145 185,180 145,190", lh: [115,190], rh: [145,190] }},
          roof:           {{ la: "88,145 68,125 128,108", ra: "172,145 192,125 132,108", lh: [128,108], rh: [132,108] }},
          chest_center:   {{ la: "88,145 75,175 112,165", ra: "172,145 185,175 148,165", lh: [112,165], rh: [148,165] }},
          chest_right:    {{ la: "88,145 60,185 80,210",  ra: "172,145 195,165 175,145", lh: [80,210], rh: [175,145] }},
          fingerspell:    {{ la: "88,145 75,175 112,175", ra: "172,145 192,168 158,158", lh: [112,175], rh: [158,158] }},
          wrist_tap:      {{ la: "88,145 75,175 122,182", ra: "172,145 185,175 136,174", lh: [122,182], rh: [136,174] }},
          nod:            {{ la: "88,145 60,185 80,210",  ra: "172,145 198,160 170,130", lh: [80,210], rh: [170,130] }},
          rotate_both:    {{ la: "88,145 72,168 115,152", ra: "172,145 188,168 145,168", lh: [115,152], rh: [145,168] }},
          wave_calm:      {{ la: "88,145 72,170 112,160", ra: "172,145 188,170 148,160", lh: [112,160], rh: [148,160] }},
          touch_ear_mouth:{{ la: "88,145 60,185 80,210",  ra: "172,145 202,95 168,78",   lh: [80,210], rh: [168,78] }},
          touch_nose_neg: {{ la: "88,145 60,185 80,210",  ra: "172,145 205,120 155,88",  lh: [80,210], rh: [155,88] }},
        }};

        function setExpression(nms) {{
          const browL = document.getElementById('browL');
          const browR = document.getElementById('browR');
          const mouth = document.getElementById('mouth');
          const head = document.getElementById('headGroup');
          head.setAttribute('transform', 'rotate(0 130 78)');
          if (nms.includes('ยิ้ม')) {{
            browL.setAttribute('d', 'M108,67 Q115,63 122,67');
            browR.setAttribute('d', 'M138,67 Q145,63 152,67');
            mouth.setAttribute('d', 'M116,94 Q130,106 144,94');
          }} else if (nms.includes('เลิกคิ้ว') || nms.includes('สงสัย')) {{
            browL.setAttribute('d', 'M108,62 Q115,56 122,62');
            browR.setAttribute('d', 'M138,62 Q145,56 152,62');
            mouth.setAttribute('d', 'M122,97 Q130,94 138,97');
          }} else if (nms.includes('ส่ายหน้า')) {{
            browL.setAttribute('d', 'M108,69 Q115,66 122,70');
            browR.setAttribute('d', 'M138,70 Q145,66 152,69');
            mouth.setAttribute('d', 'M120,98 Q130,92 140,98');
            head.setAttribute('transform', 'rotate(-6 130 78)');
          }} else if (nms.includes('เศร้า') || nms.includes('เจ็บ') || nms.includes('ไม่สบาย')) {{
            browL.setAttribute('d', 'M108,71 Q115,66 122,65');
            browR.setAttribute('d', 'M138,65 Q145,66 152,71');
            mouth.setAttribute('d', 'M119,101 Q130,92 141,101');
          }} else {{
            browL.setAttribute('d', 'M108,68 Q115,65 122,68');
            browR.setAttribute('d', 'M138,68 Q145,65 152,68');
            mouth.setAttribute('d', 'M118,95 Q130,101 142,95');
          }}
        }}

        function renderStep() {{
          if (!steps.length) return;
          const s = steps[idx];
          const p = POSES[s.pose] || POSES.chest_center;
          document.getElementById('leftArm').setAttribute('points', p.la);
          document.getElementById('rightArm').setAttribute('points', p.ra);
          document.getElementById('leftHand').setAttribute('cx', p.lh[0]);
          document.getElementById('leftHand').setAttribute('cy', p.lh[1]);
          document.getElementById('rightHand').setAttribute('cx', p.rh[0]);
          document.getElementById('rightHand').setAttribute('cy', p.rh[1]);
          document.getElementById('wordTitle').textContent = s.word + (s.mode === 'SIGN' ? ` (${{s.gloss}})` : '');
          document.getElementById('wordHint').textContent = s.hint;
          document.getElementById('modeBadge').textContent = s.mode === 'SIGN' ? '🟢 ท่าภาษามือ' : '🟡 สะกดนิ้วมือ';
          document.getElementById('nmsBadge').textContent = 'สีหน้า: ' + s.nms;
          document.getElementById('progressText').textContent = `${{idx + 1}} / ${{steps.length}}`;
          setExpression(s.nms);
        }}

        function nextStep() {{ if (steps.length) {{ idx = (idx + 1) % steps.length; renderStep(); }} }}
        function prevStep() {{ if (steps.length) {{ idx = (idx - 1 + steps.length) % steps.length; renderStep(); }} }}
        function togglePlay() {{
          playing = !playing;
          document.getElementById('playBtn').textContent = playing ? '⏸ หยุดเล่น' : '▶ เล่นต่อ';
          if (playing) startLoop(); else clearInterval(timer);
        }}
        function startLoop() {{ clearInterval(timer); timer = setInterval(nextStep, 2200); }}
        renderStep();
        if (steps.length > 1) startLoop();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=400)

def render_tsl_output(text: str):
    if not text.strip():
        st.warning("ไม่พบข้อความสำหรับแปล")
        return

    result = convert_thai_to_tsl_gloss(text)

    st.subheader("1. โมเดล Avatar แสดงท่าทาง")
    render_avatar_player(result["steps"])

    st.subheader("2. ข้อความต้นฉบับ")
    st.info(result["original"])

    st.subheader("3. ลำดับประโยคภาษามือไทย (TSL Gloss)")
    st.success(result["gloss_sequence"] if result["gloss_sequence"] else "(ไม่มีคำสำคัญ)")
    st.caption(f"**สีหน้า/อารมณ์ที่ต้องแสดง (NMS):** {result['nms']}")

    st.subheader("4. รายละเอียดท่าทางทีละคำ")
    for idx, step in enumerate(result["steps"], start=1):
        with st.container(border=True):
            if step["mode"] == "SIGN":
                st.markdown(f"**{idx}. {step['word']}** (`{step['gloss']}`) — 🟢 ท่าภาษามือ")
                st.write(f"วิธีทำท่า: {step['hint']}")
                st.caption(f"สีหน้า (NMS): {step['nms']}")
            else:
                st.markdown(f"**{idx}. {step['word']}** — 🟡 สะกดนิ้วมือ")
                st.write(step["hint"])

# --- เมนูหลัก 5 แท็บ (เอาอัดเสียงสดกลับมาแล้ว) ---
tab_mic, tab_text, tab_audio, tab_yt, tab_tt = st.tabs([
    "🎤 อัดเสียงพูด",
    "📝 พิมพ์ข้อความ",
    "📁 อัปโหลดไฟล์เสียง",
    "📺 ลิงก์ YouTube",
    "🎵 ลิงก์ TikTok"
])

with tab_mic:
    st.write("กดรูปไมโครโฟนเพื่อพูดภาษาไทย แล้วกดแปลได้ทันที")
    recorded_audio = st.audio_input("บันทึกเสียงพูด")
    if recorded_audio is not None and st.button("ถอดเสียงที่อัดและแปล", key="btn_mic", type="primary"):
        with st.spinner("กำลังถอดเสียงภาษาไทย..."):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp.write(recorded_audio.getvalue())
                tmp_path = tmp.name
            try:
                transcript_text = transcribe_audio_file(tmp_path)
                render_tsl_output(transcript_text)
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

with tab_text:
    user_text = st.text_area(
        "พิมพ์ประโยคภาษาไทยที่ต้องการแปล:",
        placeholder="เช่น เมื่อวานนี้ฉันไม่สบายและไม่ได้กลิ่นเลยครับ",
        height=120
    )
    if st.button("แปลเป็นภาษามือ", key="btn_text", type="primary"):
        render_tsl_output(user_text)

with tab_audio:
    uploaded_file = st.file_uploader("อัปโหลดไฟล์เสียง (MP3, WAV, M4A)", type=["mp3", "wav", "m4a"])
    if uploaded_file is not None and st.button("ถอดเสียงและแปล", key="btn_audio", type="primary"):
        with st.spinner("กำลังถอดเสียงภาษาไทย..."):
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
                tmp.write(uploaded_file.read())
                tmp_path = tmp.name
            try:
                transcript_text = transcribe_audio_file(tmp_path)
                render_tsl_output(transcript_text)
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

with tab_yt:
    yt_url = st.text_input("วางลิงก์วิดีโอ YouTube / Shorts:", placeholder="https://youtu.be/...")
    if st.button("ดึงคำบรรยายและแปล", key="btn_yt", type="primary"):
        video_id = extract_youtube_id(yt_url)
        if not video_id:
            st.error("ลิงก์ YouTube ไม่ถูกต้อง")
        else:
            with st.spinner("กำลังดึงคำบรรยายจาก YouTube..."):
                full_text = None
                try:
                    transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=["th", "en"])
                    full_text = " ".join([entry["text"] for entry in transcript])
                except Exception:
                    try:
                        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                        for t in transcript_list:
                            full_text = " ".join([entry["text"] for entry in t.fetch()])
                            break
                    except Exception:
                        pass

                if full_text:
                    render_tsl_output(full_text)
                else:
                    st.info("ไม่พบซับอัตโนมัติ กำลังลองดาวน์โหลดเสียงด้วย Whisper...")
                    audio_path = None
                    try:
                        audio_path = download_audio_with_ytdlp(yt_url)
                        full_text = transcribe_audio_file(audio_path)
                        render_tsl_output(full_text)
                    except Exception:
                        st.warning(
                            "YouTube บล็อกการดาวน์โหลดเสียงจากเซิร์ฟเวอร์ (403 Forbidden) "
                            "แนะนำให้ดาวน์โหลดไฟล์เสียงลงเครื่องแล้วอัปโหลดในแท็บ **'อัปโหลดไฟล์เสียง'** "
                            "หรือใช้แท็บ **'อัดเสียงพูด'** แทนครับ"
                        )
                    finally:
                        if audio_path and os.path.exists(audio_path):
                            os.remove(audio_path)

with tab_tt:
    tt_url = st.text_input("วางลิงก์คลิป TikTok:", placeholder="https://www.tiktok.com/@.../video/...")
    if st.button("แกะคำจาก TikTok และแปล", key="btn_tt", type="primary"):
        if "tiktok.com" not in tt_url:
            st.error("กรุณาวางลิงก์ TikTok ที่ถูกต้อง")
        else:
            with st.spinner("กำลังดึงเสียงจาก TikTok และถอดคำภาษาไทย..."):
                audio_path = None
                try:
                    audio_path = download_audio_with_ytdlp(tt_url)
                    full_text = transcribe_audio_file(audio_path)
                    render_tsl_output(full_text)
                except Exception as e:
                    st.warning(f"ไม่สามารถดึงเสียงจาก TikTok นี้ได้ ({e}) ลองอัปโหลดไฟล์เสียงในแท็บ 'อัปโหลดไฟล์เสียง' แทนครับ")
                finally:
                    if audio_path and os.path.exists(audio_path):
                        os.remove(audio_path)
