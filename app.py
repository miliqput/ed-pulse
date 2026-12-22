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
    """โมเดลตัวละครดีไซน์สะอาดตา ดูง่าย นิ้วมือครบ 5 นิ้วชัดเจน พร้อมป้ายบอกรูปมือ"""
    steps = result.get("steps", [])
    steps_json = json.dumps(steps, ensure_ascii=False)
    orig_text = json.dumps(result.get("original", ""), ensure_ascii=False)
    gloss_seq = json.dumps(
        result.get("gloss_sequence", "").replace("[", "").replace("]", "").replace("+", "→"),
        ensure_ascii=False
    )
    delay_ms = max(500, int(1700 / max(speed, 0.25)))

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
      body {{ margin: 0; padding: 0; background: transparent; font-family: 'Segoe UI', Tahoma, sans-serif; }}
      .stage {{
        position: relative;
        width: 100%;
        height: 440px;
        border-radius: 18px;
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        overflow: hidden;
        box-shadow: 0 10px 28px rgba(0,0,0,0.28);
        color: #fff;
        user-select: none;
      }}
      .top-bar {{
        position: absolute; top: 12px; left: 14px; right: 14px;
        display: flex; justify-content: space-between; align-items: center; z-index: 5; flex-wrap: wrap; gap: 6px;
      }}
      .title-pill {{
        background: rgba(20, 184, 166, 0.2);
        border: 1px solid rgba(45, 212, 191, 0.45);
        color: #ccfbf1; padding: 5px 12px; border-radius: 999px;
        font-size: 12px; font-weight: 600;
      }}
      .hand-badge {{
        position: absolute; top: 50px; left: 14px;
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #fde68a; padding: 4px 10px; border-radius: 8px;
        font-size: 12px; font-weight: 600; z-index: 5;
      }}
      .ctrl-group {{ display: flex; gap: 5px; }}
      .ctrl-btn {{
        background: rgba(255, 255, 255, 0.12);
        border: 1px solid rgba(255, 255, 255, 0.22);
        color: #f8fafc; padding: 5px 10px; border-radius: 999px;
        font-size: 12px; font-weight: 600; cursor: pointer;
      }}
      .ctrl-btn:hover {{ background: rgba(255, 255, 255, 0.24); }}
      .avatar-wrap {{
        width: 100%; height: 100%;
        display: flex; justify-content: center; align-items: center;
        padding-top: 10px; padding-bottom: 72px; box-sizing: border-box;
      }}
      svg {{ width: 320px; height: 290px; overflow: visible; }}
      .limb {{ transition: all {min(0.45, delay_ms/2300):.2f}s cubic-bezier(0.22, 1, 0.36, 1); stroke-linecap: round; stroke-linejoin: round; }}
      .bottom-bar {{
        position: absolute; bottom: 12px; left: 16px; right: 16px;
        text-align: center; z-index: 5;
        background: rgba(15, 23, 42, 0.65);
        border-radius: 12px;
        padding: 8px 12px;
        backdrop-filter: blur(6px);
      }}
      .seq-pill {{
        display: inline-block; max-width: 98%;
        background: rgba(20, 184, 166, 0.25);
        border: 1px solid rgba(94, 234, 212, 0.35);
        color: #99f6e4; padding: 3px 10px; border-radius: 999px;
        font-size: 11px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        margin-bottom: 4px;
      }}
      .orig-line {{ font-size: 15px; font-weight: 700; color: #f8fafc; }}
      .step-line {{ font-size: 13px; color: #fcd34d; font-weight: 600; margin-top: 2px; }}
      .hint-line {{ font-size: 11.5px; color: #cbd5e1; margin-top: 2px; }}
    </style>
    </head>
    <body>
      <div class="stage">
        <div class="top-bar">
          <div class="title-pill">🤟 ล่ามภาษามือไทย (TSL)</div>
          <div class="ctrl-group">
            <button class="ctrl-btn" onclick="prevStep()">⏮</button>
            <button class="ctrl-btn" id="playBtn" onclick="togglePlay()">⏸ พัก</button>
            <button class="ctrl-btn" onclick="nextStep()">⏭</button>
            <button class="ctrl-btn" onclick="restart()">🔁 ซ้ำ</button>
            <button class="ctrl-btn" onclick="toggleMirror()">👤 ตรง</button>
          </div>
        </div>
        <div class="hand-badge" id="handBadge">รูปมือขวา: กาง 5 นิ้ว</div>

        <div class="avatar-wrap">
          <svg id="charSvg" viewBox="0 0 280 250">
            <ellipse cx="140" cy="236" rx="64" ry="7" fill="rgba(0,0,0,0.35)"/>
            <!-- ลำตัวสีสว่างตัดกับพื้นหลัง มองเห็นมือชัดเจน -->
            <path d="M92,235 L96,156 Q100,134 140,134 Q180,134 184,156 L188,235 Z" fill="#334155" stroke="#475569" stroke-width="2"/>
            <polygon points="124,134 140,154 156,134" fill="#f8fafc"/>
            <path d="M135,148 L145,148 L147,208 L140,218 L133,208 Z" fill="#14b8a6"/>
            <rect x="128" y="109" width="24" height="28" rx="10" fill="#fbd7b7"/>

            <!-- ศีรษะ -->
            <g id="headGroup" class="limb">
              <circle cx="140" cy="76" r="38" fill="#fde4cc"/>
              <path d="M102,71 Q101,32 140,32 Q179,32 178,71 Q168,49 140,49 Q112,49 102,71 Z" fill="#1e293b"/>
              <circle cx="117" cy="85" r="5.5" fill="rgba(251,113,133,0.35)"/>
              <circle cx="163" cy="85" r="5.5" fill="rgba(251,113,133,0.35)"/>
              <path id="browL" class="limb" d="M116,66 Q123,63 130,66" stroke="#1e293b" stroke-width="3" fill="none"/>
              <path id="browR" class="limb" d="M150,66 Q157,63 164,66" stroke="#1e293b" stroke-width="3" fill="none"/>
              <circle cx="123" cy="76" r="4.5" fill="#0f172a"/>
              <circle cx="124.2" cy="74.5" r="1.4" fill="#fff"/>
              <circle cx="157" cy="76" r="4.5" fill="#0f172a"/>
              <circle cx="158.2" cy="74.5" r="1.4" fill="#fff"/>
              <path id="mouth" class="limb" d="M129,94 Q140,101 151,94" stroke="#be123c" stroke-width="3" fill="none"/>
            </g>

            <!-- แขนซ้าย + มือ 5 นิ้ว (มีขอบบางๆ ให้เห็นชัดขึ้น) -->
            <polyline id="leftArm" class="limb" points="96,150 62,186 84,210" fill="none" stroke="#fbd7b7" stroke-width="14"/>
            <circle cx="96" cy="150" r="8.5" fill="#334155" stroke="#475569" stroke-width="2"/>
            <g id="leftHandGroup" class="limb" transform="translate(84,210) scale(-1,1)">
              <rect x="-11" y="-10" width="22" height="20" rx="8" fill="#fde4cc" stroke="#94a3b8" stroke-width="1.5"/>
              <line id="lf0" class="limb" x1="-10" y1="2" x2="-21" y2="-7" stroke="#fde4cc" stroke-width="6"/>
              <line id="lf1" class="limb" x1="-7" y1="-8" x2="-10" y2="-26" stroke="#fde4cc" stroke-width="5.5"/>
              <line id="lf2" class="limb" x1="-1" y1="-9" x2="-1" y2="-29" stroke="#fde4cc" stroke-width="5.5"/>
              <line id="lf3" class="limb" x1="5" y1="-8" x2="7" y2="-26" stroke="#fde4cc" stroke-width="5.2"/>
              <line id="lf4" class="limb" x1="10" y1="-4" x2="17" y2="-19" stroke="#fde4cc" stroke-width="4.5"/>
            </g>

            <!-- แขนขวา + มือ 5 นิ้ว -->
            <polyline id="rightArm" class="limb" points="184,150 218,186 196,210" fill="none" stroke="#fbd7b7" stroke-width="14"/>
            <circle cx="184" cy="150" r="8.5" fill="#334155" stroke="#475569" stroke-width="2"/>
            <g id="rightHandGroup" class="limb" transform="translate(196,210)">
              <rect x="-11" y="-10" width="22" height="20" rx="8" fill="#fde4cc" stroke="#94a3b8" stroke-width="1.5"/>
              <line id="rf0" class="limb" x1="-10" y1="2" x2="-21" y2="-7" stroke="#fde4cc" stroke-width="6"/>
              <line id="rf1" class="limb" x1="-7" y1="-8" x2="-10" y2="-26" stroke="#fde4cc" stroke-width="5.5"/>
              <line id="rf2" class="limb" x1="-1" y1="-9" x2="-1" y2="-29" stroke="#fde4cc" stroke-width="5.5"/>
              <line id="rf3" class="limb" x1="5" y1="-8" x2="7" y2="-26" stroke="#fde4cc" stroke-width="5.2"/>
              <line id="rf4" class="limb" x1="10" y1="-4" x2="17" y2="-19" stroke="#fde4cc" stroke-width="4.5"/>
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

        const SHAPE_LABELS = {{
          open:  "กาง 5 นิ้ว",
          fist:  "กำมือ",
          point: "ชูนิ้วชี้",
          thumb: "ชูนิ้วโป้ง",
          two:   "ชู 2 นิ้ว",
          ily:   "รัก (ILY 🤟)"
        }};

        const SHAPES = {{
          open:  [[-21,-7], [-10,-26], [-1,-29], [7,-26], [17,-19]],
          fist:  [[-6,-2],  [-7,-10],  [-1,-10], [5,-10], [10,-6]],
          point: [[-6,-2],  [-8,-28],  [-1,-10], [5,-10], [10,-6]],
          thumb: [[-19,-20],[-7,-10],  [-1,-10], [5,-10], [10,-6]],
          two:   [[-6,-2],  [-11,-27], [3,-28],  [5,-10], [10,-6]],
          ily:   [[-20,-9], [-8,-27],  [-1,-10], [5,-10], [18,-21]],
        }};

        const POSE_KEYS = [
          "greet", "thank", "thumb_up", "touch_forehead", "touch_nose",
          "touch_mouth", "heart", "happy", "question", "negate",
          "point_self", "point_front", "point_side", "time_forward",
          "time_now", "roof", "chest_center", "wrist_tap", "nod", "rotate_both"
        ];

        const POSES = {{
          greet:          {{ la: "96,150 64,190 84,214",  ra: "184,150 222,115 182,66", lh: [84,214], rh: [182,66],  ls: "open",  rs: "open" }},
          thank:          {{ la: "96,150 64,190 84,214",  ra: "184,150 210,174 156,150", lh: [84,214], rh: [156,150], ls: "open",  rs: "open" }},
          thank_big:      {{ la: "96,150 72,174 124,150", ra: "184,150 210,174 156,150", lh: [124,150], rh: [156,150], ls: "open", rs: "open" }},
          sorry:          {{ la: "96,150 82,184 126,166", ra: "184,150 188,184 154,160", lh: [126,166], rh: [154,160], ls: "open", rs: "fist" }},
          thumb_up:       {{ la: "96,150 64,190 84,214",  ra: "184,150 226,156 208,122", lh: [84,214], rh: [208,122], ls: "open",  rs: "thumb" }},
          touch_forehead: {{ la: "96,150 64,190 84,214",  ra: "184,150 214,94 172,58",  lh: [84,214], rh: [172,58],  ls: "open",  rs: "open" }},
          touch_nose:     {{ la: "96,150 64,190 84,214",  ra: "184,150 214,122 158,86", lh: [84,214], rh: [158,86],  ls: "open",  rs: "point" }},
          touch_mouth:    {{ la: "96,150 64,190 84,214",  ra: "184,150 212,130 158,98", lh: [84,214], rh: [158,98],  ls: "open",  rs: "point" }},
          touch_neck:     {{ la: "96,150 64,190 84,214",  ra: "184,150 206,142 156,120", lh: [84,214], rh: [156,120], ls: "open",  rs: "point" }},
          touch_shoulder: {{ la: "96,150 64,190 84,214",  ra: "184,150 204,126 116,142", lh: [84,214], rh: [116,142], ls: "open",  rs: "point" }},
          heart:          {{ la: "96,150 76,176 126,158", ra: "184,150 204,176 154,158", lh: [126,158], rh: [154,158], ls: "ily",  rs: "ily" }},
          happy:          {{ la: "96,150 48,125 66,82",   ra: "184,150 232,125 214,82", lh: [66,82],  rh: [214,82],  ls: "open",  rs: "open" }},
          raise_high:     {{ la: "96,150 56,112 72,68",   ra: "184,150 224,112 208,68", lh: [72,68],  rh: [208,68],  ls: "open",  rs: "open" }},
          question:       {{ la: "96,150 58,166 82,136",  ra: "184,150 222,166 198,136", lh: [82,136], rh: [198,136], ls: "open",  rs: "point" }},
          negate:         {{ la: "96,150 52,166 72,142",  ra: "184,150 228,166 208,142", lh: [72,142], rh: [208,142], ls: "open",  rs: "open" }},
          point_self:     {{ la: "96,150 64,190 84,214",  ra: "184,150 206,175 152,162", lh: [84,214], rh: [152,162], ls: "open",  rs: "point" }},
          point_front:    {{ la: "96,150 64,190 84,214",  ra: "184,150 218,155 238,134", lh: [84,214], rh: [238,134], ls: "open",  rs: "point" }},
          point_side:     {{ la: "96,150 64,190 84,214",  ra: "184,150 232,145 256,124", lh: [84,214], rh: [256,124], ls: "open",  rs: "point" }},
          time_forward:   {{ la: "96,150 64,190 84,214",  ra: "184,150 218,135 238,108", lh: [84,214], rh: [238,108], ls: "open",  rs: "open" }},
          time_back:      {{ la: "96,150 64,190 84,214",  ra: "184,150 218,125 200,74", lh: [84,214], rh: [200,74],  ls: "open",  rs: "thumb" }},
          time_now:       {{ la: "96,150 74,180 118,190", ra: "184,150 206,180 162,190", lh: [118,190], rh: [162,190], ls: "two",  rs: "two" }},
          roof:           {{ la: "96,150 72,126 128,110", ra: "184,150 208,126 152,110", lh: [128,110], rh: [152,110], ls: "open", rs: "open" }},
          chest_center:   {{ la: "96,150 74,175 114,165", ra: "184,150 206,175 166,165", lh: [114,165], rh: [166,165], ls: "open", rs: "two" }},
          chest_right:    {{ la: "96,150 64,190 84,214",  ra: "184,150 210,165 190,144", lh: [84,214], rh: [190,144], ls: "open",  rs: "two" }},
          wrist_tap:      {{ la: "96,150 74,175 126,182", ra: "184,150 204,175 154,172", lh: [126,182], rh: [154,172], ls: "fist", rs: "point" }},
          nod:            {{ la: "96,150 64,190 84,214",  ra: "184,150 216,160 186,128", lh: [84,214], rh: [186,128], ls: "open",  rs: "fist" }},
          rotate_both:    {{ la: "96,150 72,168 118,152", ra: "184,150 208,168 162,168", lh: [118,152], rh: [162,168], ls: "open", rs: "open" }},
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
            bL.setAttribute('d','M116,65 Q123,60 130,65'); bR.setAttribute('d','M150,65 Q157,60 164,65'); m.setAttribute('d','M126,93 Q140,106 154,93');
          }} else if (nms.includes('เลิกคิ้ว') || nms.includes('สงสัย')) {{
            bL.setAttribute('d','M116,60 Q123,54 130,60'); bR.setAttribute('d','M150,60 Q157,54 164,60'); m.setAttribute('d','M133,96 Q140,93 147,96');
          }} else if (nms.includes('ส่ายหน้า')) {{
            bL.setAttribute('d','M116,67 Q123,65 130,68'); bR.setAttribute('d','M150,68 Q157,65 164,67'); m.setAttribute('d','M131,98 Q140,91 149,98'); h.setAttribute('transform','rotate(-6 140 76)');
          }} else if (nms.includes('เศร้า') || nms.includes('เจ็บ') || nms.includes('ไม่สบาย')) {{
            bL.setAttribute('d','M116,69 Q123,64 130,63'); bR.setAttribute('d','M150,63 Q157,64 164,69'); m.setAttribute('d','M129,100 Q140,91 151,100');
          }} else {{
            bL.setAttribute('d','M116,66 Q123,63 130,66'); bR.setAttribute('d','M150,66 Q157,63 164,66'); m.setAttribute('d','M129,94 Q140,101 151,94');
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
          document.getElementById('handBadge').textContent = 'รูปมือขวา: ' + (SHAPE_LABELS[p.rs] || 'กาง 5 นิ้ว');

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
    components.html(html_code, height=450)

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
        if st.button("🤟 ดึงคำบรรยายและแปล", key="btn_yt", type="primary"):
            cookie_path = None
            if "YOUTUBE_COOKIES" in st.secrets:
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
                            with st.spinner("กำลังดึงเสียงจากวิดีโอ..."):
                                ap = None
                                try:
                                    ap = download_audio_with_ytdlp(yt_url, cookie_path)
                                    st.session_state.current_text = transcribe_audio_file(ap)
                                except Exception:
                                    st.warning("ไม่สามารถดึงข้อมูลจากลิงก์ YouTube นี้ได้ในขณะนี้ ลองใช้แท็บ 'อัดเสียงสด' หรือ 'อัปโหลดไฟล์' แทนครับ")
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
