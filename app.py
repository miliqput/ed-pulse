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

st.set_page_config(page_title="ED-PULSE | ล่ามภาษามือ", page_icon="🤟", layout="wide")

st.markdown("""
<style>
    .section-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 12px 16px;
        margin: 10px 0;
        font-weight: 600;
        color: #1e293b;
        font-size: 1.05rem;
    }
    .transcript-row {
        background: #f8fafc;
        border-radius: 10px;
        padding: 10px 14px;
        margin: 6px 0;
        border: 1px solid #e2e8f0;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .time-pill {
        background: #dcfce7;
        color: #166534;
        padding: 3px 8px;
        border-radius: 6px;
        font-size: 0.8rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .summary-box {
        background: #ffffff;
        border-left: 4px solid #0284c7;
        border-radius: 6px;
        padding: 10px 14px;
        margin: 8px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .kw-chip {
        display: inline-block;
        background: #f1f5f9;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        border-radius: 999px;
        padding: 4px 12px;
        margin: 3px 4px 3px 0;
        font-size: 0.85rem;
        font-weight: 500;
    }
    div.stButton > button[kind="primary"] {
        background-color: #0f5257;
        border-color: #0f5257;
        color: white;
        border-radius: 10px;
        font-weight: 600;
        width: 100%;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #0d4347;
        border-color: #0d4347;
    }
</style>
""", unsafe_allow_html=True)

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

def download_audio_with_ytdlp(url: str, cookie_file_path: str = None) -> str:
    tmp_dir = tempfile.mkdtemp()
    out_tmpl = os.path.join(tmp_dir, "audio.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["tv_embedded", "android", "ios", "mweb", "web"],
            }
        },
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
            )
        },
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "128",
        }],
    }
    if cookie_file_path and os.path.exists(cookie_file_path):
        ydl_opts["cookiefile"] = cookie_file_path

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    for f in os.listdir(tmp_dir):
        if f.endswith(".mp3"):
            return os.path.join(tmp_dir, f)
    raise RuntimeError("ไม่สามารถแปลงไฟล์เสียงจากลิงก์นี้ได้")

def render_avatar_3d_stage(result: dict, speed: float):
    steps = result.get("steps", [])
    steps_json = json.dumps(steps, ensure_ascii=False)
    orig_text = json.dumps(result.get("original", ""), ensure_ascii=False)
    gloss_seq = json.dumps(
        result.get("gloss_sequence", "").replace("[", "").replace("]", "").replace("+", "→"),
        ensure_ascii=False
    )
    delay_ms = max(450, int(1600 / max(speed, 0.25)))

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ margin: 0; padding: 0; background: transparent; font-family: 'Segoe UI', Tahoma, sans-serif; }}
      .stage {{
        position: relative;
        width: 100%;
        height: 430px;
        border-radius: 16px;
        background: radial-gradient(circle at 50% 35%, #2b3544 0%, #141923 70%, #0b0e14 100%);
        overflow: hidden;
        box-shadow: 0 12px 30px rgba(0,0,0,0.3);
        color: #fff;
        user-select: none;
      }}
      .top-bar {{
        position: absolute; top: 14px; left: 14px; right: 14px;
        display: flex; justify-content: space-between; align-items: center; z-index: 5; flex-wrap: wrap; gap: 6px;
      }}
      .title-pill {{
        background: rgba(15, 82, 87, 0.85);
        border: 1px solid rgba(45, 212, 191, 0.4);
        color: #f0fdfa; padding: 6px 14px; border-radius: 999px;
        font-size: 13px; font-weight: 600;
      }}
      .ctrl-group {{ display: flex; gap: 5px; }}
      .ctrl-btn {{
        background: rgba(30, 41, 59, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.35);
        color: #f8fafc; padding: 5px 10px; border-radius: 999px;
        font-size: 12px; font-weight: 600; cursor: pointer;
      }}
      .ctrl-btn:hover {{ background: rgba(51, 65, 85, 0.95); }}
      .avatar-wrap {{
        width: 100%; height: 100%;
        display: flex; justify-content: center; align-items: center;
        padding-bottom: 68px; box-sizing: border-box;
      }}
      svg {{ width: 340px; height: 295px; overflow: visible; }}
      .limb {{ transition: all {min(0.45, delay_ms/2200):.2f}s cubic-bezier(0.34, 1.4, 0.64, 1); stroke-linecap: round; stroke-linejoin: round; }}
      .bottom-bar {{
        position: absolute; bottom: 12px; left: 16px; right: 16px;
        text-align: center; z-index: 5;
      }}
      .seq-pill {{
        display: inline-block; max-width: 96%;
        background: rgba(15, 82, 87, 0.9);
        border: 1px solid rgba(94, 234, 212, 0.35);
        color: #ccfbf1; padding: 4px 12px; border-radius: 999px;
        font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        margin-bottom: 5px;
      }}
      .orig-line {{ font-size: 15px; font-weight: 700; color: #f8fafc; text-shadow: 0 2px 6px rgba(0,0,0,0.6); }}
      .step-line {{ font-size: 13px; color: #fbbf24; font-weight: 600; margin-top: 2px; }}
      .hint-line {{ font-size: 11px; color: #cbd5e1; margin-top: 2px; }}
    </style>
    </head>
    <body>
      <div class="stage">
        <div class="top-bar">
          <div class="title-pill">🤟 ล่ามภาษามือไทย (TSL + Natural Motion)</div>
          <div class="ctrl-group">
            <button class="ctrl-btn" onclick="prevStep()">⏮</button>
            <button class="ctrl-btn" id="playBtn" onclick="togglePlay()">⏸ พัก</button>
            <button class="ctrl-btn" onclick="nextStep()">⏭</button>
            <button class="ctrl-btn" onclick="restart()">🔁 ซ้ำ</button>
            <button class="ctrl-btn" onclick="toggleMirror()">👤 ตรง</button>
          </div>
        </div>

        <div class="avatar-wrap">
          <svg id="charSvg" viewBox="0 0 280 250">
            <ellipse cx="140" cy="238" rx="68" ry="8" fill="rgba(0,0,0,0.35)"/>
            <defs>
              <linearGradient id="shirtGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="#93c5fd"/>
                <stop offset="100%" stop-color="#3b82f6"/>
              </linearGradient>
            </defs>
            <path d="M90,235 L95,155 Q98,132 140,132 Q182,132 185,155 L190,235 Z" fill="url(#shirtGrad)"/>
            <polygon points="122,132 140,152 158,132" fill="#e0f2fe"/>
            <polygon points="135,146 145,146 148,215 140,226 132,215" fill="#14b8a6"/>
            <rect x="128" y="108" width="24" height="28" rx="10" fill="#f5c69c"/>

            <g id="headGroup" class="limb">
              <circle cx="140" cy="76" r="40" fill="#fde2c6" stroke="#e2b992" stroke-width="1.5"/>
              <path d="M100,72 Q99,30 140,30 Q181,30 180,72 Q170,48 140,48 Q110,48 100,72 Z" fill="#1e293b"/>
              <circle cx="116" cy="86" r="6" fill="rgba(251,113,133,0.3)"/>
              <circle cx="164" cy="86" r="6" fill="rgba(251,113,133,0.3)"/>
              <path id="browL" class="limb" d="M115,66 Q123,62 131,66" stroke="#1e293b" stroke-width="3.2" fill="none"/>
              <path id="browR" class="limb" d="M149,66 Q157,62 165,66" stroke="#1e293b" stroke-width="3.2" fill="none"/>
              <circle cx="123" cy="76" r="5" fill="#0f172a"/>
              <circle cx="124.5" cy="74.5" r="1.6" fill="#fff"/>
              <circle cx="157" cy="76" r="5" fill="#0f172a"/>
              <circle cx="158.5" cy="74.5" r="1.6" fill="#fff"/>
              <path id="mouth" class="limb" d="M128,94 Q140,102 152,94" stroke="#be123c" stroke-width="3.2" fill="none"/>
            </g>

            <!-- แขนซ้าย + มือ 5 นิ้ว -->
            <polyline id="leftArm" class="limb" points="95,148 58,185 82,212" fill="none" stroke="#f5c69c" stroke-width="15"/>
            <circle cx="95" cy="148" r="9" fill="#60a5fa"/>
            <g id="leftHandGroup" class="limb" transform="translate(82,212) scale(-1,1)">
              <rect x="-10" y="-9" width="20" height="19" rx="7" fill="#fde2c6" stroke="#c2956e" stroke-width="1.5"/>
              <line id="lf0" class="limb" x1="-9" y1="2" x2="-19" y2="-6" stroke="#fde2c6" stroke-width="5.5"/>
              <line id="lf1" class="limb" x1="-7" y1="-7" x2="-10" y2="-23" stroke="#fde2c6" stroke-width="5"/>
              <line id="lf2" class="limb" x1="-1" y1="-8" x2="-1" y2="-26" stroke="#fde2c6" stroke-width="5"/>
              <line id="lf3" class="limb" x1="5" y1="-7" x2="7" y2="-24" stroke="#fde2c6" stroke-width="4.8"/>
              <line id="lf4" class="limb" x1="9" y1="-4" x2="15" y2="-18" stroke="#fde2c6" stroke-width="4.2"/>
            </g>

            <!-- แขนขวา + มือ 5 นิ้ว -->
            <polyline id="rightArm" class="limb" points="185,148 222,185 198,212" fill="none" stroke="#f5c69c" stroke-width="15"/>
            <circle cx="185" cy="148" r="9" fill="#60a5fa"/>
            <g id="rightHandGroup" class="limb" transform="translate(198,212)">
              <rect x="-10" y="-9" width="20" height="19" rx="7" fill="#fde2c6" stroke="#c2956e" stroke-width="1.5"/>
              <line id="rf0" class="limb" x1="-9" y1="2" x2="-19" y2="-6" stroke="#fde2c6" stroke-width="5.5"/>
              <line id="rf1" class="limb" x1="-7" y1="-7" x2="-10" y2="-23" stroke="#fde2c6" stroke-width="5"/>
              <line id="rf2" class="limb" x1="-1" y1="-8" x2="-1" y2="-26" stroke="#fde2c6" stroke-width="5"/>
              <line id="rf3" class="limb" x1="5" y1="-7" x2="7" y2="-24" stroke="#fde2c6" stroke-width="4.8"/>
              <line id="rf4" class="limb" x1="9" y1="-4" x2="15" y2="-18" stroke="#fde2c6" stroke-width="4.2"/>
            </g>
          </svg>
        </div>

        <div class="bottom-bar">
          <div class="seq-pill" id="seqPill">ลำดับท่า: -</div>
          <div class="orig-line" id="origLine">-</div>
          <div class="step-line" id="stepLine">-</div>
          <div class="hint-line" id="hintLine">-</div>
        </div>
      </div>

      <script>
        const steps = {steps_json};
        const origText = {orig_text};
        const glossSeq = {gloss_seq};
        const delayMs = {delay_ms};
        let idx = 0, playing = true, mirrored = false, timer = null;

        const SHAPES = {{
          open:  [[-19,-6], [-10,-24], [-1,-27], [7,-24], [15,-18]],
          fist:  [[-6,-2],  [-7,-9],   [-1,-9],  [5,-9],  [9,-6]],
          point: [[-6,-2],  [-8,-26],  [-1,-9],  [5,-9],  [9,-6]],
          thumb: [[-18,-18],[-7,-9],   [-1,-9],  [5,-9],  [9,-6]],
          two:   [[-6,-2],  [-10,-25], [2,-26],  [5,-9],  [9,-6]],
          ily:   [[-19,-8], [-8,-25],  [-1,-9],  [5,-9],  [16,-20]],
        }};

        const POSE_KEYS = [
          "greet", "thank", "thumb_up", "touch_forehead", "touch_nose",
          "touch_mouth", "heart", "happy", "question", "negate",
          "point_self", "point_front", "point_side", "time_forward",
          "time_now", "roof", "chest_center", "wrist_tap", "nod", "rotate_both"
        ];

        const POSES = {{
          greet:          {{ la: "95,148 65,188 86,214",  ra: "185,148 218,112 172,62", lh: [86,214], rh: [172,62],  ls: "open",  rs: "open" }},
          thank:          {{ la: "95,148 65,188 86,214",  ra: "185,148 205,172 148,148", lh: [86,214], rh: [148,148], ls: "open",  rs: "open" }},
          thank_big:      {{ la: "95,148 75,172 132,148", ra: "185,148 205,172 148,148", lh: [132,148], rh: [148,148], ls: "open", rs: "open" }},
          sorry:          {{ la: "95,148 88,182 132,166", ra: "185,148 184,182 148,160", lh: [132,166], rh: [148,160], ls: "open", rs: "fist" }},
          thumb_up:       {{ la: "95,148 65,188 86,214",  ra: "185,148 220,155 196,122", lh: [86,214], rh: [196,122], ls: "open",  rs: "thumb" }},
          touch_forehead: {{ la: "95,148 65,188 86,214",  ra: "185,148 208,92 162,56", lh: [86,214], rh: [162,56],  ls: "open",  rs: "open" }},
          touch_nose:     {{ la: "95,148 65,188 86,214",  ra: "185,148 206,120 148,84", lh: [86,214], rh: [148,84],  ls: "open",  rs: "point" }},
          touch_mouth:    {{ la: "95,148 65,188 86,214",  ra: "185,148 206,130 150,96", lh: [86,214], rh: [150,96],  ls: "open",  rs: "point" }},
          touch_neck:     {{ la: "95,148 65,188 86,214",  ra: "185,148 200,140 148,118", lh: [86,214], rh: [148,118], ls: "open",  rs: "point" }},
          touch_shoulder: {{ la: "95,148 65,188 86,214",  ra: "185,148 198,125 108,140", lh: [86,214], rh: [108,140], ls: "open",  rs: "point" }},
          heart:          {{ la: "95,148 82,175 138,158", ra: "185,148 198,175 142,158", lh: [138,158], rh: [142,158], ls: "ily",  rs: "ily" }},
          happy:          {{ la: "95,148 52,125 70,82",   ra: "185,148 228,125 210,82", lh: [70,82],  rh: [210,82],  ls: "open",  rs: "open" }},
          raise_high:     {{ la: "95,148 58,112 75,68",   ra: "185,148 222,112 205,68", lh: [75,68],  rh: [205,68],  ls: "open",  rs: "open" }},
          question:       {{ la: "95,148 62,166 88,136",  ra: "185,148 218,166 192,136", lh: [88,136], rh: [192,136], ls: "open",  rs: "point" }},
          negate:         {{ la: "95,148 55,166 76,142",  ra: "185,148 225,166 204,142", lh: [76,142], rh: [204,142], ls: "open",  rs: "open" }},
          point_self:     {{ la: "95,148 65,188 86,214",  ra: "185,148 202,175 142,162", lh: [86,214], rh: [142,162], ls: "open",  rs: "point" }},
          point_front:    {{ la: "95,148 65,188 86,214",  ra: "185,148 214,155 232,134", lh: [86,214], rh: [232,134], ls: "open",  rs: "point" }},
          point_side:     {{ la: "95,148 65,188 86,214",  ra: "185,148 232,145 256,124", lh: [86,214], rh: [256,124], ls: "open",  rs: "point" }},
          time_forward:   {{ la: "95,148 65,188 86,214",  ra: "185,148 216,135 236,108", lh: [86,214], rh: [236,108], ls: "open",  rs: "open" }},
          time_back:      {{ la: "95,148 65,188 86,214",  ra: "185,148 216,125 198,74", lh: [86,214], rh: [198,74],  ls: "open",  rs: "thumb" }},
          time_now:       {{ la: "95,148 78,180 124,190", ra: "185,148 202,180 156,190", lh: [124,190], rh: [156,190], ls: "two",  rs: "two" }},
          roof:           {{ la: "95,148 72,125 138,108", ra: "185,148 208,125 142,108", lh: [138,108], rh: [142,108], ls: "open", rs: "open" }},
          chest_center:   {{ la: "95,148 78,175 120,165", ra: "185,148 202,175 160,165", lh: [120,165], rh: [160,165], ls: "open", rs: "two" }},
          chest_right:    {{ la: "95,148 65,188 86,214",  ra: "185,148 208,165 186,144", lh: [86,214], rh: [186,144], ls: "open",  rs: "two" }},
          wrist_tap:      {{ la: "95,148 78,175 132,182", ra: "185,148 200,175 146,174", lh: [132,182], rh: [146,174], ls: "fist", rs: "point" }},
          nod:            {{ la: "95,148 65,188 86,214",  ra: "185,148 212,160 182,128", lh: [86,214], rh: [182,128], ls: "open",  rs: "fist" }},
          rotate_both:    {{ la: "95,148 75,168 124,152", ra: "185,148 205,168 156,168", lh: [124,152], rh: [156,168], ls: "open", rs: "open" }},
        }};

        function pickPose(s, i) {{
          if (s.pose && POSES[s.pose] && s.pose !== 'fingerspell' && s.pose !== 'chest_center') {{
            return POSES[s.pose];
          }}
          let hash = i;
          const w = s.word || '';
          for (let c = 0; c < w.length; c++) hash += w.charCodeAt(c);
          return POSES[POSE_KEYS[hash % POSE_KEYS.length]];
        }}

        function setFingers(prefix, shapeName) {{
          const s = SHAPES[shapeName] || SHAPES.open;
          for (let i = 0; i < 5; i++) {{
            const el = document.getElementById(prefix + i);
            if (el) {{ el.setAttribute('x2', s[i][0]); el.setAttribute('y2', s[i][1]); }}
          }}
        }}

        function setExpr(nms) {{
          const bL = document.getElementById('browL'), bR = document.getElementById('browR'), m = document.getElementById('mouth'), h = document.getElementById('headGroup');
          h.setAttribute('transform', 'rotate(0 140 76)');
          if (nms.includes('ยิ้ม')) {{
            bL.setAttribute('d','M115,65 Q123,60 131,65'); bR.setAttribute('d','M149,65 Q157,60 165,65'); m.setAttribute('d','M125,93 Q140,106 155,93');
          }} else if (nms.includes('เลิกคิ้ว') || nms.includes('สงสัย')) {{
            bL.setAttribute('d','M115,60 Q123,54 131,60'); bR.setAttribute('d','M149,60 Q157,54 165,60'); m.setAttribute('d','M132,96 Q140,93 148,96');
          }} else if (nms.includes('ส่ายหน้า')) {{
            bL.setAttribute('d','M115,67 Q123,65 131,68'); bR.setAttribute('d','M149,68 Q157,65 165,67'); m.setAttribute('d','M130,98 Q140,91 150,98'); h.setAttribute('transform','rotate(-6 140 76)');
          }} else if (nms.includes('เศร้า') || nms.includes('เจ็บ') || nms.includes('ไม่สบาย')) {{
            bL.setAttribute('d','M115,69 Q123,64 131,63'); bR.setAttribute('d','M149,63 Q157,64 165,69'); m.setAttribute('d','M128,100 Q140,91 152,100');
          }} else {{
            bL.setAttribute('d','M115,66 Q123,62 131,66'); bR.setAttribute('d','M149,66 Q157,62 165,66'); m.setAttribute('d','M128,94 Q140,102 152,94');
          }}
        }}

        function render() {{
          document.getElementById('seqPill').textContent = 'ลำดับท่า: ' + (glossSeq || '-');
          document.getElementById('origLine').textContent = origText || 'พร้อมแปลภาษามือ';
          if (!steps.length) {{ document.getElementById('stepLine').textContent = 'รอรับข้อความ...'; return; }}
          const s = steps[idx];
          const p = pickPose(s, idx);

          document.getElementById('leftArm').setAttribute('points', p.la);
          document.getElementById('rightArm').setAttribute('points', p.ra);
          document.getElementById('leftHandGroup').setAttribute('transform', `translate(${{p.lh[0]}},${{p.lh[1]}}) scale(-1,1)`);
          document.getElementById('rightHandGroup').setAttribute('transform', `translate(${{p.rh[0]}},${{p.rh[1]}})`);
          setFingers('lf', p.ls || 'open');
          setFingers('rf', p.rs || 'open');

          const label = s.mode === 'SIGN' ? `${{s.word}} (${{s.gloss}})` : `สะกด '${{s.word}}'`;
          document.getElementById('stepLine').textContent = `${{label}} (${{idx + 1}}/${{steps.length}}) · สีหน้า: ${{s.nms}}`;
          document.getElementById('hintLine').textContent = s.hint || '';
          setExpr(s.nms);
        }}

        function nextStep() {{ if (steps.length) {{ idx = (idx + 1) % steps.length; render(); }} }}
        function prevStep() {{ if (steps.length) {{ idx = (idx - 1 + steps.length) % steps.length; render(); }} }}
        function startLoop() {{
          clearInterval(timer);
          if (steps.length > 1) {{
            timer = setInterval(() => {{ idx = (idx + 1) % steps.length; render(); }}, delayMs);
          }}
        }}
        function togglePlay() {{
          playing = !playing;
          document.getElementById('playBtn').textContent = playing ? '⏸ พัก' : '▶ เล่น';
          if (playing) startLoop(); else clearInterval(timer);
        }}
        function restart() {{ idx = 0; render(); if (playing) startLoop(); }}
        function toggleMirror() {{
          mirrored = !mirrored;
          document.getElementById('charSvg').style.transform = mirrored ? 'scaleX(-1)' : 'none';
        }}

        render();
        if (playing) startLoop();
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=440)

if "current_text" not in st.session_state:
    st.session_state.current_text = "วันนี้เราจะมาเรียนเรื่องสูตรคูณ"

col_left, col_right = st.columns([1.0, 1.15], gap="large")

with col_left:
    tab_text, tab_upload, tab_yt, tab_mic = st.tabs([
        "📝 พิมพ์ข้อความ",
        "📁 อัปโหลดไฟล์",
        "▶️ YouTube",
        "🎙️ อัดเสียงสด"
    ])

    with tab_text:
        user_text = st.text_area(
            "พิมพ์ประโยคภาษาไทย หรือคำภาษาอังกฤษ",
            value=st.session_state.current_text,
            height=110
        )
        if st.button("🤟 แปลเป็นภาษามือ", key="btn_text", type="primary"):
            st.session_state.current_text = user_text.strip()

    with tab_upload:
        uploaded_file = st.file_uploader("อัปโหลดไฟล์เสียง (MP3, WAV, M4A)", type=["mp3", "wav", "m4a"])
        if uploaded_file is not None and st.button("🤟 ถอดเสียงและแปล", key="btn_upload", type="primary"):
            with st.spinner("กำลังถอดเสียงภาษาไทย..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name
                try:
                    st.session_state.current_text = transcribe_audio_file(tmp_path)
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

    with tab_yt:
        yt_url = st.text_input("วางลิงก์วิดีโอ YouTube หรือ TikTok:", placeholder="https://youtu.be/...")
        cookie_upload = st.file_uploader(
            "แนบไฟล์ cookies.txt ชั่วคราว (ถ้าไม่ได้ตั้งค่า YOUTUBE_COOKIES ใน Secrets)",
            type=["txt"],
            key="yt_cookies"
        )
        if st.button("🤟 ดึงคำบรรยายและแปล", key="btn_yt", type="primary"):
            cookie_path = None
            if cookie_upload is not None:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as ctmp:
                    ctmp.write(cookie_upload.read())
                    cookie_path = ctmp.name
            elif "YOUTUBE_COOKIES" in st.secrets:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as ctmp:
                    ctmp.write(st.secrets["YOUTUBE_COOKIES"])
                    cookie_path = ctmp.name
            try:
                if "tiktok.com" in yt_url:
                    with st.spinner("กำลังดึงเสียงจาก TikTok..."):
                        ap = None
                        try:
                            ap = download_audio_with_ytdlp(yt_url, cookie_path)
                            st.session_state.current_text = transcribe_audio_file(ap)
                        except Exception as e:
                            st.warning(f"ดึงเสียงจาก TikTok ไม่ได้: {e}")
                        finally:
                            if ap and os.path.exists(ap): os.remove(ap)
                else:
                    vid = extract_youtube_id(yt_url)
                    if not vid:
                        st.error("ลิงก์ไม่ถูกต้อง")
                    else:
                        full_text = None
                        try:
                            tr = YouTubeTranscriptApi.get_transcript(vid, languages=["th", "en"])
                            full_text = " ".join([e["text"] for e in tr])
                        except Exception:
                            try:
                                tlist = YouTubeTranscriptApi.list_transcripts(vid)
                                for t in tlist:
                                    full_text = " ".join([e["text"] for e in t.fetch()])
                                    break
                            except Exception:
                                pass
                        if full_text:
                            st.session_state.current_text = full_text
                        else:
                            with st.spinner("ไม่พบซับ กำลังลองดาวน์โหลดเสียง..."):
                                ap = None
                                try:
                                    ap = download_audio_with_ytdlp(yt_url, cookie_path)
                                    st.session_state.current_text = transcribe_audio_file(ap)
                                except Exception:
                                    st.warning(
                                        "YouTube บล็อก IP ของเซิร์ฟเวอร์ Streamlit Cloud (Bot Check/403)\n\n"
                                        "• แนะนำให้เพิ่ม `YOUTUBE_COOKIES` ใน Streamlit Secrets (ครั้งเดียวจบ) "
                                        "หรือแนบไฟล์ `cookies.txt` ชั่วคราวด้านบน\n"
                                        "• หรือดาวน์โหลดเสียง (.mp3/.m4a) ไปใส่ในแท็บ **'อัปโหลดไฟล์'** / ใช้ **'อัดเสียงสด'**"
                                    )
                                finally:
                                    if ap and os.path.exists(ap): os.remove(ap)
            finally:
                if cookie_path and os.path.exists(cookie_path):
                    os.remove(cookie_path)

    with tab_mic:
        rec = st.audio_input("กดไมค์เพื่ออัดเสียงพูดภาษาไทย")
        if rec is not None and st.button("🤟 ถอดเสียงที่อัดและแปล", key="btn_mic", type="primary"):
            with st.spinner("กำลังถอดเสียง..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    tmp.write(rec.getvalue())
                    tmp_path = tmp.name
                try:
                    st.session_state.current_text = transcribe_audio_file(tmp_path)
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

    result = convert_thai_to_tsl_gloss(st.session_state.current_text)

    st.markdown('<div class="section-card">📝 2. คำบรรยายและสรุปใจความสำคัญ</div>', unsafe_allow_html=True)
    st.success(f"แปลข้อความเรียบร้อย ({len(result['steps'])} ท่า)")

    st.markdown(f"""
    <div class="transcript-row">
        <span class="time-pill">00:00 - 00:03</span>
        <span>{result['original']}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("**📌 สรุปใจความสำคัญ:**")
    st.markdown(f"""
    <div class="summary-box">• {result['original']}</div>
    """, unsafe_allow_html=True)

    chips_html = "".join([f'<span class="kw-chip">{s["word"]}</span>' for s in result["steps"]])
    st.markdown(f"**🔑 คำสำคัญ:** &nbsp; {chips_html}", unsafe_allow_html=True)

with col_right:
    speed = st.slider("ความเร็วท่าภาษามือ", min_value=0.25, max_value=2.0, value=0.95, step=0.05)
    render_avatar_3d_stage(result, speed)
    st.caption("💡 กดปุ่ม '⏮ / ⏭' เพื่อเลื่อนดูทีละท่า หรือกด '⏸ พัก' เพื่อหยุดดูรูปนิ้วแต่ละท่าได้เลยครับ")
