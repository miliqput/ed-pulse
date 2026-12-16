import streamlit as st
import streamlit.components.v1 as components
import json
import re
import os
import math
import subprocess
import tempfile
import urllib.request
from collections import Counter
from pythainlp.tokenize import word_tokenize, sent_tokenize
from pythainlp.tag import pos_tag

st.set_page_config(
    page_title="ED-PULSE | ล่ามภาษามือไทย (TSL) เต็มความยาวคลิป",
    page_icon="💜",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Prompt', sans-serif; }
.stApp { background: linear-gradient(135deg, #F6F0FF 0%, #EDE2FF 50%, #F9F5FF 100%); color: #2D1B4E; }
.hero-header {
    background: linear-gradient(120deg, #5B21B6, #7C3AED, #9333EA);
    padding: 1.3rem 1.8rem; border-radius: 20px; color: white;
    box-shadow: 0 10px 25px rgba(91, 33, 182, 0.25); margin-bottom: 1.2rem;
}
.hero-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
.hero-header p { margin: 0.3rem 0 0 0; font-size: 0.95rem; opacity: 0.95; }
.glass-card {
    background: rgba(255, 255, 255, 0.94); border: 1px solid #E9D5FF;
    border-radius: 18px; padding: 1.15rem; box-shadow: 0 6px 20px rgba(168, 85, 247, 0.08);
    margin-bottom: 1rem;
}
.summary-box {
    background: #FAF5FF; border-left: 5px solid #7C3AED;
    border-radius: 12px; padding: 0.9rem 1.1rem; margin-top: 0.4rem; line-height: 1.65;
}
.subtitle-scroll {
    max-height: 240px; overflow-y: auto; background: #070510; color: #F3E8FF;
    padding: 0.9rem 1.1rem; border-radius: 12px; border: 1px solid #7C3AED;
    font-size: 0.95rem; line-height: 1.7;
}
.ts-badge {
    background: #7C3AED; color: #FFFFFF; padding: 2px 8px;
    border-radius: 6px; font-size: 0.8rem; font-weight: 600; margin-right: 6px;
}
.kw-chip {
    display: inline-block; background: #EDE9FE; color: #5B21B6;
    border: 1px solid #C4B5FD; padding: 4px 11px; border-radius: 8px;
    font-size: 0.88rem; font-weight: 600; margin: 3px;
}
.stButton > button {
    background: linear-gradient(90deg, #6D28D9, #9333EA); color: white;
    border: none; border-radius: 12px; padding: 0.55rem 1.2rem; font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

TSL_DICTIONARY = {
    "สวัสดี": ("TSL_HELLO", "👋 สวัสดี — ยกมือขวาข้างศีรษะ โบกฝ่ามือซ้าย-ขวา"),
    "หวัดดี": ("TSL_HELLO", "👋 สวัสดี — ยกมือขวาข้างศีรษะ โบกฝ่ามือซ้าย-ขวา"),
    "ยินดีต้อนรับ": ("TSL_WELCOME", "🤗 ยินดีต้อนรับ — ผายสองมือโอบเข้าหาลำตัว"),
    "ขอบคุณ": ("TSL_THANK", "🙏 ขอบคุณ — ปลายนิ้วแตะคางแล้วผายมือออกด้านหน้า"),
    "ขอบใจ": ("TSL_THANK", "🙏 ขอบคุณ — ปลายนิ้วแตะคางแล้วผายมือออกด้านหน้า"),
    "ขอโทษ": ("TSL_SORRY", "😔 ขอโทษ — กำมือขวาหมุนวนที่หน้าอกซ้าย"),
    "ขออภัย": ("TSL_SORRY", "😔 ขออภัย — กำมือขวาหมุนวนที่หน้าอกซ้าย"),
    "รัก": ("TSL_LOVE", "🫶 รัก — ไขว้แขนทั้งสองข้างกอดประสานที่หน้าอก"),
    "ห่วงใย": ("TSL_LOVE", "🫶 ห่วงใย — ไขว้แขนประสานที่หน้าอก"),
    "ดีใจ": ("TSL_HAPPY", "🎉 ดีใจ — ยกสองมือระดับไหล่ โบกมือแสดงความยินดี"),
    "มีความสุข": ("TSL_HAPPY", "🎉 มีความสุข — ยกสองมือระดับไหล่ โบกมือ"),
    "เรียน": ("TSL_STUDY", "📖 เรียน / หนังสือ — ประกบฝ่ามือแล้วเปิดออกเหมือนหนังสือ"),
    "ศึกษา": ("TSL_STUDY", "📖 ศึกษา — เปิดฝ่ามือคู่เหมือนอ่านหนังสือ"),
    "บทเรียน": ("TSL_STUDY", "📖 บทเรียน — เปิดฝ่ามือคู่เหมือนอ่านหนังสือ"),
    "ความรู้": ("TSL_KNOW", "🧠 ความรู้ — แตะหน้าผากแล้วผายมือออกด้านหน้า"),
    "อ่าน": ("TSL_STUDY", "📖 อ่าน — เปิดฝ่ามือคู่เหมือนอ่านหนังสือ"),
    "หนังสือ": ("TSL_STUDY", "📖 หนังสือ — เปิดฝ่ามือคู่เหมือนอ่านหนังสือ"),
    "สอน": ("TSL_TEACH", "👩‍🏫 สอน — จีบปลายนิ้วระดับขมับยื่นส่งความรู้ไปด้านหน้า"),
    "ครู": ("TSL_TEACH", "👩‍🏫 ครู — จีบปลายนิ้วระดับขมับยื่นส่งออกไป"),
    "อาจารย์": ("TSL_TEACH", "👩‍🏫 อาจารย์ — จีบปลายนิ้วระดับขมับยื่นส่งออกไป"),
    "นักเรียน": ("TSL_STUDY", "🎓 นักเรียน — เปิดหนังสือ + ผายมือไปด้านหน้า"),
    "นักศึกษา": ("TSL_STUDY", "🎓 นักศึกษา — เปิดหนังสือ + ผายมือไปด้านหน้า"),
    "เข้าใจ": ("TSL_UNDERSTAND", "💡 เข้าใจ — ชูนิ้วชี้แตะขมับขวาแล้วพยักหน้า"),
    "รู้เรื่อง": ("TSL_UNDERSTAND", "💡 เข้าใจชัดเจน — ชูนิ้วชี้แตะขมับขวา"),
    "ไม่เข้าใจ": ("TSL_CONFUSED", "🤔 ไม่เข้าใจ — ยกมือระดับขมับ งอนิ้วส่ายหน้าเล็กน้อย"),
    "งง": ("TSL_CONFUSED", "🤔 งง / สงสัย — ยกมือระดับขมับ งอนิ้ว"),
    "ยาก": ("TSL_CONFUSED", "🤔 ยาก — ยกมือระดับขมับ งอนิ้ว"),
    "ถาม": ("TSL_QUESTION", "❓ คำถาม — หงายฝ่ามือทั้งสองข้างระดับอก"),
    "อะไร": ("TSL_QUESTION", "❓ อะไร — หงายฝ่ามือทั้งสองข้างระดับอก"),
    "ทำไม": ("TSL_QUESTION", "❓ ทำไม — หงายฝ่ามือทั้งสองข้างระดับอก"),
    "อย่างไร": ("TSL_QUESTION", "❓ อย่างไร — หงายฝ่ามือทั้งสองข้างระดับอก"),
    "ยังไง": ("TSL_QUESTION", "❓ ยังไง — หงายฝ่ามือทั้งสองข้างระดับอก"),
    "ช่วย": ("TSL_HELP", "🤝 ช่วยเหลือ — มือซ้ายหงายรอง มือขวากำชูนิ้วโป้งยกขึ้น"),
    "ร่วมมือ": ("TSL_HELP", "🤝 ร่วมมือกัน — ประคองสองมือยกขึ้นระดับอก"),
    "สื่อสาร": ("TSL_SPEAK", "🗣️ สื่อสาร — เคลื่อนนิ้วชี้จากปากออกไปด้านหน้า"),
    "พูด": ("TSL_SPEAK", "🗣️ พูด — เคลื่อนนิ้วชี้จากปากออกไปด้านหน้า"),
    "ฟัง": ("TSL_LISTEN", "👂 ฟัง — ป้องมือขวาไว้ข้างใบหูขวา"),
    "ดู": ("TSL_LOOK", "👀 ดู / มอง — ชู 2 นิ้วตัว V ชี้จากระดับตาไปด้านหน้า"),
    "เห็น": ("TSL_LOOK", "👀 มองเห็น — ชู 2 นิ้วตัว V ชี้ไปด้านหน้า"),
    "คิด": ("TSL_KNOW", "🧠 คิด — ชูนิ้วชี้แตะหน้าผาก"),
    "ฉัน": ("TSL_ME", "🙋 ฉัน — นิ้วชี้แตะกลางหน้าอก"),
    "ผม": ("TSL_ME", "🙋 ผม — นิ้วชี้แตะกลางหน้าอก"),
    "หนู": ("TSL_ME", "🙋 หนู — นิ้วชี้แตะกลางหน้าอก"),
    "เรา": ("TSL_ME", "🙋 เรา — นิ้วชี้แตะหน้าอก"),
    "คุณ": ("TSL_YOU", "👉 คุณ — เหยียดแขนชี้นิ้วชี้ตรงไปด้านหน้า"),
    "ทุกคน": ("TSL_WELCOME", "👉 ทุกคน — ผายสองมือกวาดไปด้านหน้า"),
    "สรุป": ("TSL_SUMMARY", "📌 สรุป — กางสองมือออกแล้วรวบเข้าหากันกลางอก"),
    "สำคัญ": ("TSL_IMPORTANT", "⭐ สำคัญ — ยกสองมือระดับอกเน้นย้ำขึ้น-ลง"),
    "ใช่": ("TSL_YES", "👍 ใช่ — กำมือขวาผงกข้อมือลงหนักแน่นพร้อมพยักหน้า"),
    "ถูกต้อง": ("TSL_YES", "👍 ถูกต้อง — กำมือขวาผงกยืนยัน"),
    "ดี": ("TSL_GOOD", "👍 ดี / เยี่ยม — ชูนิ้วโป้งระดับอก"),
    "เก่ง": ("TSL_GOOD", "👍 เก่ง / เยี่ยม — ชูนิ้วโป้งระดับอก"),
    "ไม่": ("TSL_NO", "🙅 ไม่ / ปฏิเสธ — ชูนิ้วชี้ส่ายซ้าย-ขวาชัดเจน"),
    "ไม่ใช่": ("TSL_NO", "🙅 ไม่ใช่ — ชูนิ้วชี้ส่ายซ้าย-ขวา"),
    "ห้าม": ("TSL_NO", "🙅 ห้าม — ชูนิ้วชี้ส่ายปฏิเสธ"),
}

def build_tsl_sequence(segments_with_time):
    sequence = []
    explain_cycle = [
        ("TSL_EXPLAIN_R", "💬 อธิบาย — ผายมือขวาประกอบคำพูด"),
        ("TSL_EXPLAIN_L", "💬 อธิบายต่อ — ผายมือซ้ายสลับจังหวะ"),
        ("TSL_SPEAK", "🗣️ บรรยาย — เคลื่อนมือจากปากไปด้านหน้า"),
        ("TSL_IMPORTANT", "⭐ เน้นย้ำ — ยกสองมือเน้นใจความ"),
    ]
    cyc_idx = 0

    for ts, sent in segments_with_time:
        clean_sent = sent.strip()
        if not clean_sent:
            continue

        tokens = word_tokenize(clean_sent, engine="newmm", keep_whitespace=False)
        matched_steps = []

        for tok in tokens:
            if tok in TSL_DICTIONARY:
                g_code, g_label = TSL_DICTIONARY[tok]
                if not matched_steps or matched_steps[-1][0] != g_code:
                    matched_steps.append((g_code, f"{g_label} • คำ: '{tok}'"))

        if not matched_steps:
            g1, l1 = explain_cycle[cyc_idx % len(explain_cycle)]
            cyc_idx += 1
            g2, l2 = explain_cycle[cyc_idx % len(explain_cycle)]
            cyc_idx += 1
            matched_steps = [(g1, l1), (g2, l2)]
        elif len(matched_steps) == 1 and len(clean_sent) > 20:
            g_extra, l_extra = explain_cycle[cyc_idx % len(explain_cycle)]
            cyc_idx += 1
            matched_steps.append((g_extra, l_extra))

        total_sent_dur = min(3.4, max(1.6, len(clean_sent) * 0.055))
        per_step_dur = round(total_sent_dur / len(matched_steps), 2)

        for g_code, g_label in matched_steps:
            sequence.append({
                "timestamp": ts,
                "sentence": clean_sent,
                "gesture": g_code,
                "label": g_label,
                "duration": per_step_dur
            })

    return sequence

@st.cache_resource
def load_whisper_model(model_size: str = "small"):
    from faster_whisper import WhisperModel
    return WhisperModel(model_size, device="cpu", compute_type="int8")

def format_seconds(sec: float) -> str:
    mins = int(sec // 60)
    secs = int(sec % 60)
    return f"{mins:02d}:{secs:02d}"

def get_media_duration(file_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(proc.stdout.strip())
    except Exception:
        return 0.0

def transcribe_media_full(file_path: str, model_size: str = "small", progress_bar=None):
    total_dur = get_media_duration(file_path)
    model = load_whisper_model(model_size)
    thai_prompt = "บทเรียนภาษาไทย การบรรยายสรุปเนื้อหา สวัสดีครับ สวัสดีค่ะ นักเรียน นักศึกษา"
    result = []

    if total_dur <= 0:
        wav_path = os.path.join(tempfile.gettempdir(), "full_fallback.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", file_path, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", wav_path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        segments, _ = model.transcribe(
            wav_path, language="th", beam_size=5,
            vad_filter=False, condition_on_previous_text=False, initial_prompt=thai_prompt
        )
        for seg in segments:
            txt = seg.text.strip()
            if txt:
                result.append((f"{format_seconds(seg.start)} - {format_seconds(seg.end)}", txt))
        return result, total_dur

    chunk_len = 30.0
    num_chunks = math.ceil(total_dur / chunk_len)

    for idx in range(num_chunks):
        start_offset = idx * chunk_len
        dur_chunk = min(chunk_len, total_dur - start_offset)
        if dur_chunk < 0.5:
            break

        if progress_bar is not None:
            progress_bar.progress(
                min(0.99, (idx + 1) / num_chunks),
                text=f"กำลังถอดเสียงช่วงที่ {idx + 1}/{num_chunks} ({format_seconds(start_offset)} - {format_seconds(start_offset + dur_chunk)}) จากทั้งหมด {format_seconds(total_dur)}..."
            )

        chunk_wav = os.path.join(tempfile.gettempdir(), f"chunk_{idx}.wav")
        if os.path.exists(chunk_wav):
            os.remove(chunk_wav)

        cmd = [
            "ffmpeg", "-y", "-ss", str(start_offset), "-t", str(dur_chunk),
            "-i", file_path, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            chunk_wav
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        if not os.path.exists(chunk_wav) or os.path.getsize(chunk_wav) < 1000:
            continue

        segments, _ = model.transcribe(
            chunk_wav,
            language="th",
            beam_size=5,
            vad_filter=False,
            condition_on_previous_text=False,
            initial_prompt=thai_prompt
        )
        for seg in segments:
            abs_start = start_offset + seg.start
            abs_end = min(total_dur, start_offset + seg.end)
            txt = seg.text.strip()
            if txt:
                result.append((f"{format_seconds(abs_start)} - {format_seconds(abs_end)}", txt))

    if not result:
        raise RuntimeError("ไม่พบเสียงพูดภาษาไทยในไฟล์นี้ กรุณาตรวจสอบระดับเสียงในคลิป")

    return result, total_dur

def extract_youtube_id(url: str):
    for p in [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})',
        r'(?:shorts\/)([0-9A-Za-z_-]{11})'
    ]:
        match = re.search(p, url)
        if match:
            return match.group(1)
    return None

def parse_json3_subtitles(sub_url: str):
    req = urllib.request.Request(sub_url, headers={"User-Agent": "Mozilla/5.0"})
    cap_json = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
    events = cap_json.get("events", [])
    segments = []
    buf_words = []
    buf_start = None
    buf_end = 0.0

    for ev in events:
        segs = ev.get("segs")
        if not segs:
            continue
        start_sec = ev.get("tStartMs", 0) / 1000.0
        dur_sec = ev.get("dDurationMs", 2000) / 1000.0
        text_piece = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        if not text_piece:
            continue

        if buf_start is None:
            buf_start = start_sec
        buf_words.append(text_piece)
        buf_end = start_sec + dur_sec

        if len(" ".join(buf_words)) >= 45 or text_piece.endswith((".", "?", "!", "ครับ", "ค่ะ")):
            segments.append((f"{format_seconds(buf_start)} - {format_seconds(buf_end)}", " ".join(buf_words)))
            buf_words, buf_start = [], None

    if buf_words and buf_start is not None:
        segments.append((f"{format_seconds(buf_start)} - {format_seconds(buf_end)}", " ".join(buf_words)))

    return segments

def process_youtube_full(yt_url: str, model_size: str = "small", progress_bar=None):
    vid_id = extract_youtube_id(yt_url)
    if not vid_id:
        raise ValueError("ลิงก์ YouTube ไม่ถูกต้อง กรุณาตรวจสอบอีกครั้ง")

    clean_url = f"https://www.youtube.com/watch?v={vid_id}"
    last_err = ""

    # 1. ดึงคำบรรยายผ่าน YouTubeTranscriptApi
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        if hasattr(YouTubeTranscriptApi, "fetch"):
            api = YouTubeTranscriptApi()
            transcript_list = api.list(vid_id)
        else:
            transcript_list = YouTubeTranscriptApi.list_transcripts(vid_id)

        try:
            transcript = transcript_list.find_transcript(['th'])
        except Exception:
            first_t = next(iter(transcript_list))
            transcript = first_t.translate('th') if first_t.is_translatable else first_t

        fetched = transcript.fetch()
        segments, buf_text, buf_start, buf_end = [], [], None, 0.0
        for item in fetched:
            t_start = item.start if hasattr(item, "start") else item["start"]
            t_dur = item.duration if hasattr(item, "duration") else item.get("duration", 2.0)
            t_txt = (item.text if hasattr(item, "text") else item["text"]).strip()
            if buf_start is None:
                buf_start = t_start
            buf_text.append(t_txt)
            buf_end = t_start + t_dur
            if len(" ".join(buf_text)) >= 45 or t_txt.endswith((".", "?", "!", "ครับ", "ค่ะ")):
                segments.append((f"{format_seconds(buf_start)} - {format_seconds(buf_end)}", " ".join(buf_text)))
                buf_text, buf_start = [], None
        if buf_text and buf_start is not None:
            segments.append((f"{format_seconds(buf_start)} - {format_seconds(buf_end)}", " ".join(buf_text)))
        if segments:
            return segments, f"✅ ดึงซับไทยเต็มทั้งคลิปสำเร็จ ({len(segments)} ช่วงเวลา • จบที่ {segments[-1][0].split(' - ')[-1]})"
    except Exception as e:
        last_err = str(e)

    # 2. ดึงผ่าน yt-dlp สำหรับเซิร์ฟเวอร์คลาวด์
    import yt_dlp
    attempt_configs = [
        {"extractor_args": {"youtube": {"player_client": ["tv_embedded", "ios"]}}},
        {"extractor_args": {"youtube": {"player_client": ["mweb", "web"]}}},
    ]

    info = None
    for cfg in attempt_configs:
        try:
            opts = {
                "quiet": True,
                "no_warnings": True,
                "nocolor": True,
                "skip_download": True,
                "writesubtitles": True,
                "writeautomaticsub": True,
                "subtitleslangs": ["th", "en"],
                **cfg
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(clean_url, download=False)
                if info:
                    break
        except Exception as e:
            last_err = str(e)

    if info:
        for sub_source in [info.get("subtitles", {}), info.get("automatic_captions", {})]:
            if not sub_source:
                continue
            lang_key = "th" if "th" in sub_source else (next(iter(sub_source.keys())) if sub_source else None)
            if lang_key:
                formats = sub_source[lang_key]
                json3_fmt = next((f for f in formats if f.get("ext") == "json3"), None)
                if json3_fmt and json3_fmt.get("url"):
                    sub_url = json3_fmt["url"]
                    if lang_key != "th":
                        sub_url += "&tlang=th"
                    segments = parse_json3_subtitles(sub_url)
                    if segments:
                        return segments, f"✅ ดึงคำบรรยายอัตโนมัติเต็มทั้งคลิปสำเร็จ ({len(segments)} ช่วงเวลา • จบที่ {segments[-1][0].split(' - ')[-1]})"

    # 3. ดาวน์โหลดเสียงมาถอดเสียงทีละ 30 วินาที
    temp_base = os.path.join(tempfile.gettempdir(), f"{vid_id}_yt_full")
    for ext in [".m4a", ".webm", ".mp3", ".opus", ".mp4"]:
        if os.path.exists(temp_base + ext):
            os.remove(temp_base + ext)

    for cfg in attempt_configs:
        try:
            opts_audio = {
                "quiet": True,
                "no_warnings": True,
                "nocolor": True,
                "format": "worstaudio/bestaudio",
                "outtmpl": temp_base + ".%(ext)s",
                **cfg
            }
            with yt_dlp.YoutubeDL(opts_audio) as ydl:
                ydl.download([clean_url])
            dl_file = next((temp_base + ext for ext in [".m4a", ".webm", ".mp3", ".opus", ".mp4"] if os.path.exists(temp_base + ext)), None)
            if dl_file:
                segments, total_dur = transcribe_media_full(dl_file, model_size=model_size, progress_bar=progress_bar)
                return segments, f"✅ ถอดเสียงจาก YouTube เต็มคลิป ({format_seconds(total_dur)}) สำเร็จ ({len(segments)} ช่วงเวลา)"
        except Exception as e:
            last_err = str(e)

    clean_msg = re.sub(r'\x1b\[[0-9;]*m', '', last_err)
    raise RuntimeError(f"YouTube บล็อกการดึงข้อมูลจากเซิร์ฟเวอร์ ({clean_msg[:110]}) — สามารถเปิดเล่นคลิปด้านล่างแล้วกดอัดเสียงสดหรืออัปโหลดไฟล์วิดีโอแทนได้ครับ")

STOPWORDS = {
    "ที่", "ซึ่ง", "อัน", "และ", "หรือ", "แต่", "ก็", "จะ", "ได้", "ให้", "ว่า",
    "เป็น", "คือ", "มี", "ใน", "ของ", "กับ", "จาก", "ถึง", "อยู่", "แล้ว", "นะ",
    "ครับ", "ค่ะ", "คะ", "จ้า", "เลย", "มาก", "นี้", "นั้น", "โน้น", "การ", "ความ",
    "อย่าง", "แบบ", "ไป", "มา", "ขึ้น", "ลง", "เข้า", "ออก", "กัน", "เอง", "ด้วย"
}

def summarize_for_study(full_text: str, max_points: int = 5):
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
    top_keywords = [w for w, _ in word_freq.most_common(10)]
    raw_sentences = sent_tokenize(clean_text)
    if len(raw_sentences) <= 1:
        chunks, current = [], []
        for w in words:
            current.append(w)
            if len(current) >= 16 and w in {"ครับ", "ค่ะ", "แล้ว", "นะ", "ด้วย", "กัน", "เลย", "ได้"}:
                chunks.append("".join(current).strip())
                current = []
        if current:
            chunks.append("".join(current).strip())
        raw_sentences = [c for c in chunks if len(c) > 10]
    scored = []
    for idx, sent in enumerate(raw_sentences):
        s_words = word_tokenize(sent, engine="newmm", keep_whitespace=False)
        if len(s_words) < 3:
            continue
        score = sum(word_freq.get(w, 0) for w in s_words) / (len(s_words) ** 0.7)
        if idx == 0 or idx == len(raw_sentences) - 1:
            score *= 1.15
        scored.append((idx, sent.strip(), score))
    top_scored = sorted(scored, key=lambda x: x[2], reverse=True)[:max_points]
    ordered_points = [item[1] for item in sorted(top_scored, key=lambda x: x[0])]
    return ordered_points or [clean_text], top_keywords

def render_3d_avatar(sign_sequence, speed_multiplier=1.0):
    seq_json = json.dumps(sign_sequence, ensure_ascii=False)
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        html, body {{
            margin: 0; padding: 0; overflow: hidden;
            background-color: #000000 !important;
            font-family: 'Prompt', sans-serif;
        }}
        #canvas-container {{
            width: 100vw; height: 610px; position: relative;
            background-color: #000000 !important;
        }}
        #subtitle-box {{
            position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
            background: #0D0A1A; border: 2px solid #A855F7;
            padding: 12px 22px; border-radius: 18px;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.95);
            text-align: center; width: 92%; max-width: 700px; z-index: 10;
        }}
        #gesture-badge {{
            display: inline-block;
            background: #7C3AED;
            color: #FFFFFF;
            font-size: 14px;
            font-weight: 700;
            padding: 4px 14px;
            border-radius: 999px;
            margin-bottom: 6px;
        }}
        #current-sentence {{
            font-size: 18px; font-weight: 600; color: #FFFFFF; margin: 0; line-height: 1.4;
        }}
        #gesture-tag {{
            font-size: 12px; color: #D8B4FE; margin: 4px 0 0 0;
        }}
        #controls {{
            position: absolute; top: 14px; right: 14px; display: flex; gap: 8px; z-index: 10;
        }}
        .ctrl-btn {{
            background: #1F1B33; border: 1px solid #A855F7; color: #FFFFFF;
            padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer;
        }}
        .ctrl-btn:hover {{ background: #9333EA; }}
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
            <div id="gesture-badge">👋 พร้อมแปลภาษามือไทย (TSL)</div>
            <p id="current-sentence">มือใหญ่ชัดเจน วางตำแหน่งตรงจุดบนร่างกาย 💜</p>
            <p id="gesture-tag">ลากเมาส์หมุนมุมมองได้ 360°</p>
        </div>
    </div>

    <script>
        const sequence = {seq_json};
        const speedMult = {speed_multiplier};

        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x000000);

        const camera = new THREE.PerspectiveCamera(42, container.clientWidth / container.clientHeight, 0.1, 100);
        camera.position.set(0, 1.46, 3.85);
        camera.lookAt(0, 1.38, 0);

        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false }});
        renderer.setClearColor(0x000000, 1);
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.setPixelRatio(window.devicePixelRatio);
        container.appendChild(renderer.domElement);

        scene.add(new THREE.HemisphereLight(0xffffff, 0x251a45, 1.0));
        const keyLight = new THREE.DirectionalLight(0xffffff, 1.45);
        keyLight.position.set(2.2, 3.8, 4.2);
        scene.add(keyLight);
        const fillLight = new THREE.DirectionalLight(0xe9d5ff, 0.7);
        fillLight.position.set(-2.5, 1.8, 2.5);
        scene.add(fillLight);
        const rimLight = new THREE.DirectionalLight(0xc084fc, 1.05);
        rimLight.position.set(0, 2.5, -3.0);
        scene.add(rimLight);

        const skinMat = new THREE.MeshStandardMaterial({{ color: 0xFFE2CE, roughness: 0.35 }});
        const knuckleMat = new THREE.MeshStandardMaterial({{ color: 0xF0BEA0, roughness: 0.42 }});
        const nailMat = new THREE.MeshStandardMaterial({{ color: 0xFFF5F0, roughness: 0.2 }});
        const jacketMat = new THREE.MeshStandardMaterial({{ color: 0x6D28D9, roughness: 0.45 }});
        const innerShirtMat = new THREE.MeshStandardMaterial({{ color: 0xF3E8FF, roughness: 0.5 }});
        const collarMat = new THREE.MeshStandardMaterial({{ color: 0x4C1D95, roughness: 0.4 }});
        const hairMat = new THREE.MeshStandardMaterial({{ color: 0x2E1A47, roughness: 0.55 }});
        const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x0F071E, roughness: 0.15 }});
        const boneEdgeMat = new THREE.LineBasicMaterial({{ color: 0xD99B78, transparent: true, opacity: 0.65 }});

        const avatar = new THREE.Group();
        scene.add(avatar);

        const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.38, 1.18, 32), jacketMat);
        torso.position.y = 0.95;
        avatar.add(torso);

        const chestV = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.07, 0.62, 16), innerShirtMat);
        chestV.position.set(0, 1.22, 0.35);
        chestV.rotation.x = -0.12;
        avatar.add(chestV);

        const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.21, 0.23, 0.14, 24), collarMat);
        collar.position.y = 1.56;
        avatar.add(collar);

        const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.17, 0.22, 24), skinMat);
        neck.position.y = 1.66;
        avatar.add(neck);

        const headGroup = new THREE.Group();
        headGroup.position.set(0, 1.98, 0);
        avatar.add(headGroup);

        headGroup.add(new THREE.Mesh(new THREE.SphereGeometry(0.35, 32, 32), skinMat));
        const hairBack = new THREE.Mesh(new THREE.SphereGeometry(0.37, 32, 32, 0, Math.PI * 2, 0, Math.PI * 0.60), hairMat);
        hairBack.rotation.x = -0.15;
        headGroup.add(hairBack);

        const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.036, 16, 16), eyeMat);
        leftEye.position.set(-0.12, 0.03, 0.33);
        headGroup.add(leftEye);

        const rightEye = new THREE.Mesh(new THREE.SphereGeometry(0.036, 16, 16), eyeMat);
        rightEye.position.set(0.12, 0.03, 0.33);
        headGroup.add(rightEye);

        const leftBrow = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.018, 0.02), hairMat);
        leftBrow.position.set(-0.12, 0.11, 0.335);
        headGroup.add(leftBrow);

        const rightBrow = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.018, 0.02), hairMat);
        rightBrow.position.set(0.12, 0.11, 0.335);
        headGroup.add(rightBrow);

        const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.058, 0.014, 12, 24, Math.PI), new THREE.MeshStandardMaterial({{ color: 0xE11D48 }}));
        mouth.rotation.z = Math.PI;
        mouth.position.set(0, -0.08, 0.338);
        headGroup.add(mouth);

        function createAnatomicalArm(isLeft) {{
            const side = isLeft ? -1 : 1;
            const shoulderPivot = new THREE.Group();
            shoulderPivot.position.set(side * 0.56, 1.45, 0);
            avatar.add(shoulderPivot);

            shoulderPivot.add(new THREE.Mesh(new THREE.SphereGeometry(0.135, 24, 24), jacketMat));
            const upperArm = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.09, 0.44, 24), jacketMat);
            upperArm.position.y = -0.22;
            shoulderPivot.add(upperArm);

            const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.095, 0.045, 24), collarMat);
            cuff.position.y = -0.43;
            shoulderPivot.add(cuff);

            const elbowPivot = new THREE.Group();
            elbowPivot.position.set(0, -0.46, 0);
            shoulderPivot.add(elbowPivot);

            elbowPivot.add(new THREE.Mesh(new THREE.SphereGeometry(0.086, 20, 20), skinMat));
            const forearm = new THREE.Mesh(new THREE.CylinderGeometry(0.084, 0.070, 0.42, 24), skinMat);
            forearm.position.y = -0.21;
            elbowPivot.add(forearm);

            const wristPivot = new THREE.Group();
            wristPivot.position.set(0, -0.44, 0);
            wristPivot.scale.set(1.35, 1.35, 1.35);
            elbowPivot.add(wristPivot);

            wristPivot.add(new THREE.Mesh(new THREE.SphereGeometry(0.072, 18, 18), knuckleMat));

            const palmGroup = new THREE.Group();
            wristPivot.add(palmGroup);

            const palmGeo = new THREE.BoxGeometry(0.21, 0.22, 0.062);
            const palm = new THREE.Mesh(palmGeo, skinMat);
            palm.position.y = -0.11;
            palm.add(new THREE.LineSegments(new THREE.EdgesGeometry(palmGeo), boneEdgeMat));
            palmGroup.add(palm);

            const thenar = new THREE.Mesh(new THREE.SphereGeometry(0.055, 16, 16), skinMat);
            thenar.scale.set(0.9, 1.4, 0.75);
            thenar.position.set(-side * 0.065, -0.09, 0.022);
            palmGroup.add(thenar);

            function makeBonePhalanx(w, h, d, hasNail) {{
                const geo = new THREE.BoxGeometry(w, h, d);
                const mesh = new THREE.Mesh(geo, skinMat);
                mesh.position.y = -h / 2;
                mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo), boneEdgeMat));
                if (hasNail) {{
                    const nail = new THREE.Mesh(new THREE.BoxGeometry(w * 0.72, h * 0.55, 0.008), nailMat);
                    nail.position.set(0, -h * 0.18, -d / 2 - 0.002);
                    mesh.add(nail);
                }}
                return mesh;
            }}

            const fingers = [];
            const fingerOffsets = [-side * 0.078, -side * 0.026, side * 0.026, side * 0.078];
            const fingerLengths = [0.165, 0.19, 0.178, 0.145];
            const fingerWidths = [0.036, 0.038, 0.036, 0.032];

            for (let i = 0; i < 4; i++) {{
                const fPivot = new THREE.Group();
                fPivot.position.set(fingerOffsets[i], -0.22, 0);
                fPivot.add(new THREE.Mesh(new THREE.SphereGeometry(fingerWidths[i] * 0.58, 12, 12), knuckleMat));

                const s1 = fingerLengths[i] * 0.42;
                const s2 = fingerLengths[i] * 0.33;
                const s3 = fingerLengths[i] * 0.25;

                fPivot.add(makeBonePhalanx(fingerWidths[i], s1, 0.036, false));

                const midJoint = new THREE.Group();
                midJoint.position.set(0, -s1, 0);
                midJoint.add(new THREE.Mesh(new THREE.SphereGeometry(fingerWidths[i] * 0.52, 12, 12), knuckleMat));
                midJoint.add(makeBonePhalanx(fingerWidths[i] * 0.92, s2, 0.033, false));

                const tipJoint = new THREE.Group();
                tipJoint.position.set(0, -s2, 0);
                tipJoint.add(new THREE.Mesh(new THREE.SphereGeometry(fingerWidths[i] * 0.46, 12, 12), knuckleMat));
                tipJoint.add(makeBonePhalanx(fingerWidths[i] * 0.85, s3, 0.029, true));

                midJoint.add(tipJoint);
                fPivot.add(midJoint);
                wristPivot.add(fPivot);
                fingers.push({{ base: fPivot, mid: midJoint, tip: tipJoint }});
            }}

            const thumbBase = new THREE.Group();
            thumbBase.position.set(-side * 0.112, -0.11, 0.025);
            thumbBase.add(new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 12), knuckleMat));
            thumbBase.add(makeBonePhalanx(0.042, 0.075, 0.038, false));

            const thumbTip = new THREE.Group();
            thumbTip.position.set(0, -0.075, 0);
            thumbTip.add(new THREE.Mesh(new THREE.SphereGeometry(0.022, 12, 12), knuckleMat));
            thumbTip.add(makeBonePhalanx(0.038, 0.062, 0.034, true));

            thumbBase.add(thumbTip);
            wristPivot.add(thumbBase);

            return {{
                side,
                shoulder: shoulderPivot,
                elbow: elbowPivot,
                wrist: wristPivot,
                fingers,
                thumbBase,
                thumbTip
            }};
        }}

        const rightArm = createAnatomicalArm(false);
        const leftArm = createAnatomicalArm(true);

        const TSL_POSES = {{
            IDLE: {{
                rShoulder: [-0.35, 0.15, -0.25], rElbow: [-1.15, 0.15, 0], rWrist: [0.3, 0.4, 0],
                rFingers: [0.22, 0.25, 0.28, 0.3], rSpread: 0.02, rThumb: [0.25, 0.55],
                lShoulder: [-0.35, -0.15, 0.25], lElbow: [-1.15, -0.15, 0], lWrist: [0.3, -0.4, 0],
                lFingers: [0.22, 0.25, 0.28, 0.3], lSpread: 0.02, lThumb: [0.25, 0.55],
                head: [0, 0, 0], motion: "STATIC_BREATHE"
            }},
            TSL_HELLO: {{
                rShoulder: [-1.55, 0.1, -0.78], rElbow: [-1.5, 0.05, 0], rWrist: [1.45, 0.1, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0.08, rThumb: [0.1, 0.75],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0.02, lThumb: [0.2, 0.5],
                head: [0.05, 0, -0.05], motion: "WAVE_WRIST"
            }},
            TSL_WELCOME: {{
                rShoulder: [-1.05, 0.15, -0.75], rElbow: [-0.95, 0.2, 0], rWrist: [1.0, 1.15, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0.04, rThumb: [0.15, 0.65],
                lShoulder: [-1.05, -0.15, 0.75], lElbow: [-0.95, -0.2, 0], lWrist: [1.0, -1.15, 0],
                lFingers: [0, 0, 0, 0], lSpread: 0.04, lThumb: [0.15, 0.65],
                head: [0.05, 0, 0], motion: "WIDE_SWEEP_IN"
            }},
            TSL_THANK: {{
                rShoulder: [-1.25, 0.48, -0.35], rElbow: [-1.95, 0.1, 0], rWrist: [1.2, 0.65, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0, rThumb: [0.1, 0.35],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.18, 0, 0], motion: "THANK_FORWARD"
            }},
            TSL_SORRY: {{
                rShoulder: [-0.85, 0.78, -0.2], rElbow: [-1.85, 0.05, 0], rWrist: [0.9, 1.0, 0],
                rFingers: [1.55, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.14, 0, 0.08], motion: "ARM_CIRCLE_CHEST"
            }},
            TSL_LOVE: {{
                rShoulder: [-0.92, 0.92, -0.12], rElbow: [-1.95, 0, 0], rWrist: [0.95, 1.15, 0],
                rFingers: [0.1, 0.1, 0.1, 0.1], rSpread: 0, rThumb: [0.2, 0.4],
                lShoulder: [-0.92, -0.92, 0.12], lElbow: [-1.95, 0, 0], lWrist: [0.95, -1.15, 0],
                lFingers: [0.1, 0.1, 0.1, 0.1], lSpread: 0, lThumb: [0.2, 0.4],
                head: [0.08, 0, -0.06], motion: "HUG_PULSE"
            }},
            TSL_HAPPY: {{
                rShoulder: [-1.35, 0.18, -0.75], rElbow: [-1.45, 0.1, 0], rWrist: [1.35, 0.2, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0.1, rThumb: [0.1, 0.8],
                lShoulder: [-1.35, -0.18, 0.75], lElbow: [-1.45, -0.1, 0], lWrist: [1.35, -0.2, 0],
                lFingers: [0, 0, 0, 0], lSpread: 0.1, lThumb: [0.1, 0.8],
                head: [-0.08, 0, 0], motion: "WAVE_WRIST"
            }},
            TSL_STUDY: {{
                rShoulder: [-0.95, 0.34, -0.45], rElbow: [-1.35, 0.35, 0], rWrist: [0.95, 1.25, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0, rThumb: [0.1, 0.5],
                lShoulder: [-0.95, -0.34, 0.45], lElbow: [-1.35, -0.35, 0], lWrist: [0.95, -1.25, 0],
                lFingers: [0, 0, 0, 0], lSpread: 0, lThumb: [0.1, 0.5],
                head: [0.12, 0, 0], motion: "BOOK_OPEN_WIDE"
            }},
            TSL_KNOW: {{
                rShoulder: [-1.45, 0.25, -0.52], rElbow: [-1.95, 0.05, 0], rWrist: [1.3, 0.55, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.05, 0.08, 0.05], motion: "TAP_HEAD"
            }},
            TSL_TEACH: {{
                rShoulder: [-1.35, 0.25, -0.58], rElbow: [-1.5, 0.15, 0], rWrist: [1.25, 0.3, 0],
                rFingers: [0.85, 1.45, 1.45, 1.45], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-1.35, -0.25, 0.58], lElbow: [-1.5, -0.15, 0], lWrist: [1.25, -0.3, 0],
                lFingers: [0.85, 1.45, 1.45, 1.45], lSpread: 0, lThumb: [0.85, 0.2],
                head: [0.05, 0, 0], motion: "BOTH_ARMS_REACH"
            }},
            TSL_UNDERSTAND: {{
                rShoulder: [-1.42, 0.22, -0.55], rElbow: [-1.92, 0.05, 0], rWrist: [1.3, 0.35, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [-0.08, 0, 0], motion: "NOD_CONFIRM"
            }},
            TSL_CONFUSED: {{
                rShoulder: [-1.35, 0.22, -0.58], rElbow: [-1.75, 0.1, 0], rWrist: [1.25, 0.35, 0],
                rFingers: [0.85, 0.85, 0.85, 0.85], rSpread: 0.08, rThumb: [0.4, 0.7],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.04, 0.12, 0.12], motion: "WAVE_WRIST"
            }},
            TSL_QUESTION: {{
                rShoulder: [-1.05, 0.25, -0.62], rElbow: [-1.15, 0.25, 0], rWrist: [1.0, 1.35, 0],
                rFingers: [0.1, 0.1, 0.1, 0.1], rSpread: 0.08, rThumb: [0.1, 0.75],
                lShoulder: [-1.05, -0.25, 0.62], lElbow: [-1.15, -0.25, 0], lWrist: [1.0, -1.35, 0],
                lFingers: [0.1, 0.1, 0.1, 0.1], lSpread: 0.08, lThumb: [0.1, 0.75],
                head: [0.06, -0.08, 0.1], motion: "ALTERNATE_ARMS"
            }},
            TSL_HELP: {{
                rShoulder: [-0.98, 0.45, -0.35], rElbow: [-1.3, 0.25, 0], rWrist: [0.85, 0.55, 0],
                rFingers: [1.55, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [-0.15, 0.95],
                lShoulder: [-0.92, -0.42, 0.38], lElbow: [-1.25, -0.3, 0], lWrist: [0.95, -1.35, 0],
                lFingers: [0, 0, 0, 0], lSpread: 0, lThumb: [0.1, 0.5],
                head: [0.06, 0, 0], motion: "BOTH_ARMS_LIFT"
            }},
            TSL_SPEAK: {{
                rShoulder: [-1.25, 0.38, -0.45], rElbow: [-1.75, 0.1, 0], rWrist: [1.22, 0.45, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.04, 0, 0], motion: "ARM_FORWARD_REACH"
            }},
            TSL_LISTEN: {{
                rShoulder: [-1.42, 0.08, -0.75], rElbow: [-1.92, 0.05, 0], rWrist: [1.25, 0.65, 0],
                rFingers: [0.35, 0.35, 0.35, 0.35], rSpread: 0, rThumb: [0.2, 0.5],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.05, -0.14, 0.1], motion: "STATIC_BREATHE"
            }},
            TSL_LOOK: {{
                rShoulder: [-1.35, 0.3, -0.52], rElbow: [-1.72, 0.1, 0], rWrist: [1.22, 0.35, 0],
                rFingers: [0, 0, 1.55, 1.55], rSpread: 0.2, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.04, 0, 0], motion: "ARM_FORWARD_REACH"
            }},
            TSL_ME: {{
                rShoulder: [-0.88, 0.68, -0.25], rElbow: [-1.92, 0.05, 0], rWrist: [0.9, 1.35, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.05, 0, 0], motion: "TAP_CHEST"
            }},
            TSL_YOU: {{
                rShoulder: [-1.15, 0.22, -0.45], rElbow: [-0.75, 0.1, 0], rWrist: [0.95, 0.6, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0, 0, 0], motion: "ARM_FORWARD_REACH"
            }},
            TSL_SUMMARY: {{
                rShoulder: [-1.05, 0.38, -0.68], rElbow: [-1.25, 0.3, 0], rWrist: [1.05, 0.65, 0],
                rFingers: [0.3, 0.3, 0.3, 0.3], rSpread: 0.05, rThumb: [0.3, 0.5],
                lShoulder: [-1.05, -0.38, 0.68], lElbow: [-1.25, -0.3, 0], lWrist: [1.05, -0.65, 0],
                lFingers: [0.3, 0.3, 0.3, 0.3], lSpread: 0.05, lThumb: [0.3, 0.5],
                head: [0.08, 0, 0], motion: "WIDE_SWEEP_IN"
            }},
            TSL_IMPORTANT: {{
                rShoulder: [-1.15, 0.28, -0.62], rElbow: [-1.3, 0.2, 0], rWrist: [1.1, 0.45, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [-0.1, 0.9],
                lShoulder: [-1.15, -0.28, 0.62], lElbow: [-1.3, -0.2, 0], lWrist: [1.1, -0.45, 0],
                lFingers: [0, 1.55, 1.55, 1.55], lSpread: 0, lThumb: [-0.1, 0.9],
                head: [0.06, 0, 0], motion: "BOTH_ARMS_LIFT"
            }},
            TSL_YES: {{
                rShoulder: [-1.08, 0.28, -0.55], rElbow: [-1.3, 0.15, 0], rWrist: [1.1, 0.5, 0],
                rFingers: [1.55, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.75, 0.25],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.16, 0, 0], motion: "NOD_CONFIRM"
            }},
            TSL_GOOD: {{
                rShoulder: [-1.12, 0.28, -0.58], rElbow: [-1.3, 0.15, 0], rWrist: [1.1, 0.5, 0],
                rFingers: [1.55, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [-0.2, 0.95],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0.1, 0, 0], motion: "ARM_FORWARD_REACH"
            }},
            TSL_NO: {{
                rShoulder: [-1.18, 0.22, -0.62], rElbow: [-1.4, 0.15, 0], rWrist: [1.3, 0.2, 0],
                rFingers: [0, 1.55, 1.55, 1.55], rSpread: 0, rThumb: [0.85, 0.2],
                lShoulder: [-0.4, -0.15, 0.28], lElbow: [-1.2, -0.15, 0], lWrist: [0.35, -0.4, 0],
                lFingers: [0.2, 0.2, 0.2, 0.2], lSpread: 0, lThumb: [0.2, 0.5],
                head: [0, 0.18, 0], motion: "WAVE_WRIST"
            }},
            TSL_EXPLAIN_R: {{
                rShoulder: [-1.08, 0.3, -0.65], rElbow: [-1.15, 0.25, 0], rWrist: [1.05, 1.15, 0],
                rFingers: [0, 0, 0, 0], rSpread: 0.05, rThumb: [0.15, 0.65],
                lShoulder: [-0.8, -0.3, 0.48], lElbow: [-1.25, -0.2, 0], lWrist: [0.75, -0.9, 0],
                lFingers: [0.15, 0.15, 0.15, 0.15], lSpread: 0.02, lThumb: [0.2, 0.55],
                head: [0.04, -0.08, 0], motion: "ALTERNATE_ARMS"
            }},
            TSL_EXPLAIN_L: {{
                rShoulder: [-0.8, 0.3, -0.48], rElbow: [-1.25, 0.2, 0], rWrist: [0.75, 0.9, 0],
                rFingers: [0.15, 0.15, 0.15, 0.15], rSpread: 0.02, rThumb: [0.2, 0.55],
                lShoulder: [-1.08, -0.3, 0.65], lElbow: [-1.15, -0.25, 0], lWrist: [1.05, -1.15, 0],
                lFingers: [0, 0, 0, 0], lSpread: 0.05, lThumb: [0.15, 0.65],
                head: [0.04, 0.08, 0], motion: "ALTERNATE_ARMS"
            }}
        }};

        let currentIndex = 0;
        let stepTimer = 0;
        let targetPose = TSL_POSES.IDLE;
        let isPlaying = sequence.length > 0;

        const badgeEl = document.getElementById('gesture-badge');
        const sentEl = document.getElementById('current-sentence');
        const tagEl = document.getElementById('gesture-tag');

        function updateStepUI() {{
            if (!sequence || sequence.length === 0) {{
                targetPose = TSL_POSES.IDLE;
                badgeEl.innerText = "👋 พร้อมแปลภาษามือไทย (TSL)";
                sentEl.innerText = "มือใหญ่ชัดเจน วางตำแหน่งตรงจุดบนร่างกาย 💜";
                tagEl.innerText = "เลือกโหมดด้านซ้ายเพื่อเริ่มแปล";
                return;
            }}
            if (currentIndex >= sequence.length) {{
                isPlaying = false;
                targetPose = TSL_POSES.IDLE;
                badgeEl.innerText = "✅ เสร็จสิ้นการแปลทั้งคลิป";
                sentEl.innerText = "แปลครบทุกช่วงเวลาเรียบร้อยแล้ว";
                tagEl.innerText = "กด '🔄 เล่นซ้ำทั้งคลิป' เพื่อทบทวนอีกครั้ง";
                return;
            }}
            const item = sequence[currentIndex];
            badgeEl.innerText = item.label;
            sentEl.innerText = item.sentence;
            tagEl.innerText = `⏱️ [${{item.timestamp}}] • ท่าที่ ${{currentIndex + 1}} จาก ${{sequence.length}}`;
            targetPose = TSL_POSES[item.gesture] || TSL_POSES.TSL_EXPLAIN_R;
        }}

        function replaySequence() {{
            if (sequence.length > 0) {{
                currentIndex = 0;
                stepTimer = 0;
                isPlaying = true;
                updateStepUI();
            }}
        }}

        let isDragging = false, prevX = 0, rotY = 0;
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
                const currentDur = (sequence[currentIndex].duration || 1.3) / speedMult;
                stepTimer += dt;
                if (stepTimer >= currentDur) {{
                    stepTimer = 0;
                    currentIndex++;
                    updateStepUI();
                }}
            }}

            const smooth = Math.min(1, dt * 13.0);
            const m = targetPose.motion || "STATIC_BREATHE";
            const tCycle = elapsed * 6.5 * speedMult;

            lerpVec3(rightArm.shoulder.rotation, targetPose.rShoulder, smooth);
            lerpVec3(rightArm.elbow.rotation, targetPose.rElbow, smooth);
            lerpVec3(rightArm.wrist.rotation, targetPose.rWrist, smooth);

            const spreadOffsets = [-1.5, -0.5, 0.5, 1.5];
            for (let i = 0; i < 4; i++) {{
                const bend = targetPose.rFingers[i];
                rightArm.fingers[i].base.rotation.x = lerp(rightArm.fingers[i].base.rotation.x, bend, smooth);
                rightArm.fingers[i].mid.rotation.x = lerp(rightArm.fingers[i].mid.rotation.x, bend * 0.92, smooth);
                rightArm.fingers[i].tip.rotation.x = lerp(rightArm.fingers[i].tip.rotation.x, bend * 0.78, smooth);
                rightArm.fingers[i].base.rotation.z = lerp(rightArm.fingers[i].base.rotation.z, spreadOffsets[i] * (targetPose.rSpread || 0), smooth);
            }}
            rightArm.thumbBase.rotation.x = lerp(rightArm.thumbBase.rotation.x, targetPose.rThumb ? targetPose.rThumb[0] : 0.2, smooth);
            rightArm.thumbBase.rotation.z = lerp(rightArm.thumbBase.rotation.z, -(targetPose.rThumb ? targetPose.rThumb[1] : 0.55), smooth);
            rightArm.thumbTip.rotation.x = lerp(rightArm.thumbTip.rotation.x, (targetPose.rThumb ? targetPose.rThumb[0] : 0.2) * 0.85, smooth);

            lerpVec3(leftArm.shoulder.rotation, targetPose.lShoulder, smooth);
            lerpVec3(leftArm.elbow.rotation, targetPose.lElbow, smooth);
            lerpVec3(leftArm.wrist.rotation, targetPose.lWrist, smooth);

            for (let i = 0; i < 4; i++) {{
                const bend = targetPose.lFingers[i];
                leftArm.fingers[i].base.rotation.x = lerp(leftArm.fingers[i].base.rotation.x, bend, smooth);
                leftArm.fingers[i].mid.rotation.x = lerp(leftArm.fingers[i].mid.rotation.x, bend * 0.92, smooth);
                leftArm.fingers[i].tip.rotation.x = lerp(leftArm.fingers[i].tip.rotation.x, bend * 0.78, smooth);
                leftArm.fingers[i].base.rotation.z = lerp(leftArm.fingers[i].base.rotation.z, spreadOffsets[i] * (targetPose.lSpread || 0), smooth);
            }}
            leftArm.thumbBase.rotation.x = lerp(leftArm.thumbBase.rotation.x, targetPose.lThumb ? targetPose.lThumb[0] : 0.2, smooth);
            leftArm.thumbBase.rotation.z = lerp(leftArm.thumbBase.rotation.z, (targetPose.lThumb ? targetPose.lThumb[1] : 0.55), smooth);
            leftArm.thumbTip.rotation.x = lerp(leftArm.thumbTip.rotation.x, (targetPose.lThumb ? targetPose.lThumb[0] : 0.2) * 0.85, smooth);

            lerpVec3(headGroup.rotation, targetPose.head, smooth);

            if (m === "WAVE_WRIST") {{
                rightArm.wrist.rotation.z += Math.sin(tCycle) * 0.22;
                headGroup.rotation.y += Math.sin(tCycle) * 0.06;
            }} else if (m === "THANK_FORWARD") {{
                const reach = (Math.sin(tCycle * 0.8) + 1) * 0.24;
                rightArm.shoulder.rotation.x -= reach * 0.4;
                rightArm.elbow.rotation.x += reach * 0.9;
            }} else if (m === "WIDE_SWEEP_IN") {{
                const sweep = Math.sin(tCycle * 0.8) * 0.24;
                rightArm.shoulder.rotation.y += sweep;
                leftArm.shoulder.rotation.y -= sweep;
            }} else if (m === "ARM_FORWARD_REACH") {{
                const reach = (Math.sin(tCycle * 0.85) + 1) * 0.22;
                rightArm.shoulder.rotation.x -= reach * 0.5;
                rightArm.elbow.rotation.x += reach * 0.85;
            }} else if (m === "BOTH_ARMS_REACH") {{
                const reach = (Math.sin(tCycle * 0.85) + 1) * 0.22;
                rightArm.shoulder.rotation.x -= reach * 0.45;
                leftArm.shoulder.rotation.x -= reach * 0.45;
                rightArm.elbow.rotation.x += reach * 0.8;
                leftArm.elbow.rotation.x += reach * 0.8;
            }} else if (m === "BOTH_ARMS_LIFT") {{
                const lift = (Math.sin(tCycle * 0.85) + 1) * 0.16;
                rightArm.shoulder.rotation.x -= lift;
                leftArm.shoulder.rotation.x -= lift;
            }} else if (m === "BOOK_OPEN_WIDE") {{
                const openVal = (Math.sin(tCycle * 0.75) + 1) * 0.22;
                rightArm.shoulder.rotation.y -= openVal * 0.5;
                leftArm.shoulder.rotation.y += openVal * 0.5;
                rightArm.wrist.rotation.y += openVal * 0.75;
                leftArm.wrist.rotation.y -= openVal * 0.75;
            }} else if (m === "ARM_CIRCLE_CHEST") {{
                rightArm.shoulder.rotation.x += Math.sin(tCycle) * 0.12;
                rightArm.shoulder.rotation.y += Math.cos(tCycle) * 0.14;
            }} else if (m === "HUG_PULSE") {{
                const hug = Math.abs(Math.sin(tCycle * 0.75)) * 0.12;
                rightArm.elbow.rotation.x -= hug;
                leftArm.elbow.rotation.x -= hug;
            }} else if (m === "NOD_CONFIRM") {{
                rightArm.wrist.rotation.x += Math.sin(tCycle) * 0.18;
                headGroup.rotation.x += Math.sin(tCycle) * 0.1;
            }} else if (m === "TAP_CHEST" || m === "TAP_HEAD") {{
                const tap = Math.abs(Math.sin(tCycle)) * 0.16;
                rightArm.elbow.rotation.x -= tap;
            }} else if (m === "ALTERNATE_ARMS") {{
                const alt = Math.sin(tCycle) * 0.22;
                rightArm.shoulder.rotation.x -= alt * 0.6;
                leftArm.shoulder.rotation.x += alt * 0.6;
                rightArm.elbow.rotation.x += alt * 0.5;
                leftArm.elbow.rotation.x -= alt * 0.5;
            }}

            torso.rotation.z = Math.sin(elapsed * 1.8) * 0.025;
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
    components.html(html_code, height=620)

st.markdown("""
<div class="hero-header">
    <h1>💜 ED-PULSE | ล่ามภาษามือไทยมาตรฐาน (TSL) ครบทุกนาที</h1>
    <p>ถอดเสียงครบทุกวินาทีตั้งแต่ 00:00 จนจบคลิป • โมเดลภาษาไทยแม่นยำขึ้น • ท่าภาษามือชัดเจน</p>
</div>
""", unsafe_allow_html=True)

default_segments = [
    ("00:00 - 00:04", "สวัสดีครับ ยินดีต้อนรับทุกคนเข้าสู่บทเรียนออนไลน์ของเรา"),
    ("00:04 - 00:09", "ฉันจะช่วยสอนและอธิบายเนื้อหาสำคัญเพื่อให้คุณเข้าใจง่ายขึ้น"),
    ("00:09 - 00:14", "สามารถตั้งใจดูและฟังบทเรียนพร้อมสรุปใจความสำคัญด้านล่างได้ทันที"),
    ("00:14 - 00:18", "หากมีคำถามสามารถสอบถามได้ตลอดเวลา ขอบคุณครับ")
]

if "ep_segments" not in st.session_state:
    st.session_state.ep_segments = default_segments
if "ep_sequence" not in st.session_state:
    st.session_state.ep_sequence = build_tsl_sequence(default_segments)

col_left, col_right = st.columns([1.05, 1.15], gap="large")

with col_left:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    tab_yt, tab_mic, tab_file, tab_text = st.tabs([
        "📺 ลิงก์ YouTube",
        "🎙️ อัดเสียงสด",
        "📁 อัปโหลดไฟล์วิดีโอ/เสียง",
        "💬 พิมพ์ข้อความ"
    ])

    with tab_yt:
        yt_url = st.text_input("วางลิงก์วิดีโอ YouTube:", placeholder="https://youtu.be/...")
        if st.button("▶️ ดึงข้อมูลเต็มคลิปจาก YouTube", use_container_width=True):
            if not yt_url.strip():
                st.warning("กรุณาวางลิงก์ YouTube ก่อนครับ")
            else:
                pbar = st.progress(0.05, text="กำลังเชื่อมต่อและดึงข้อมูลจาก YouTube...")
                try:
                    segs, info_msg = process_youtube_full(yt_url, model_size="small", progress_bar=pbar)
                    pbar.progress(1.0, text="เสร็จสมบูรณ์!")
                    st.session_state.ep_segments = segs
                    st.session_state.ep_sequence = build_tsl_sequence(segs)
                    st.success(info_msg)
                except Exception as e:
                    pbar.empty()
                    st.error(f"เกิดข้อผิดพลาด: {e}")
                    vid_preview = extract_youtube_id(yt_url)
                    if vid_preview:
                        st.video(f"https://www.youtube.com/watch?v={vid_preview}")

    with tab_mic:
        st.caption("กดปุ่มไมโครโฟนด้านล่างเพื่อบันทึกเสียงพูดหรือเสียงจากลำโพง:")
        audio_rec = st.audio_input("บันทึกเสียงสด")
        if audio_rec is not None:
            if st.button("🎧 ถอดเสียงที่อัดและแปลภาษามือ", use_container_width=True):
                pbar = st.progress(0.1, text="กำลังถอดเสียงภาษาไทย...")
                try:
                    temp_path = os.path.join(tempfile.gettempdir(), "recorded_live_clip.wav")
                    with open(temp_path, "wb") as f:
                        f.write(audio_rec.getbuffer())
                    segs, total_dur = transcribe_media_full(temp_path, model_size="small", progress_bar=pbar)
                    pbar.progress(1.0, text="เสร็จสมบูรณ์!")
                    st.session_state.ep_segments = segs
                    st.session_state.ep_sequence = build_tsl_sequence(segs)
                    st.success(f"ถอดเสียงครบ {format_seconds(total_dur)} สำเร็จ ({len(segs)} ช่วงเวลา)")
                except Exception as e:
                    pbar.empty()
                    st.error(f"เกิดข้อผิดพลาด: {e}")

    with tab_file:
        uploaded_file = st.file_uploader(
            "เลือกไฟล์วิดีโอหรือไฟล์เสียง (MP4, MOV, MKV, MP3, WAV, M4A):",
            type=["mp4", "mov", "mkv", "mp3", "wav", "m4a"]
        )
        if uploaded_file is not None:
            st.caption(f"ไฟล์ที่เลือก: {uploaded_file.name}")
            if st.button("📂 ถอดเสียงเต็มทั้งไฟล์ตั้งแต่ 00:00 จนจบคลิป", use_container_width=True):
                pbar = st.progress(0.05, text="กำลังเตรียมไฟล์และเช็กความยาวทั้งหมด...")
                try:
                    safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', uploaded_file.name)
                    temp_path = os.path.join(tempfile.gettempdir(), safe_name)
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    segs, total_dur = transcribe_media_full(temp_path, model_size="small", progress_bar=pbar)
                    pbar.progress(1.0, text="ถอดเสียงครบทุกนาทีเรียบร้อย!")
                    st.session_state.ep_segments = segs
                    st.session_state.ep_sequence = build_tsl_sequence(segs)
                    st.success(f"✅ ถอดเสียงครบทั้งคลิป ({format_seconds(total_dur)}) สำเร็จทั้งหมด {len(segs)} ช่วงเวลา!")
                except Exception as e:
                    pbar.empty()
                    st.error(f"เกิดข้อผิดพลาด: {e}")

    with tab_text:
        raw_input = st.text_area(
            "พิมพ์หรือวางข้อความภาษาไทย (1 บรรทัดต่อ 1 ช่วงประโยค):",
            value="\n".join([s[1] for s in st.session_state.ep_segments]),
            height=110
        )
        if st.button("💜 แปลข้อความเป็นภาษามือทันที", use_container_width=True):
            lines = [line.strip() for line in raw_input.splitlines() if line.strip()]
            if not lines:
                st.warning("กรุณาพิมพ์ข้อความภาษาไทยก่อนครับ")
            else:
                segs = [(f"{format_seconds(i*4)} - {format_seconds((i+1)*4)}", line) for i, line in enumerate(lines)]
                st.session_state.ep_segments = segs
                st.session_state.ep_sequence = build_tsl_sequence(segs)
                st.success(f"แปลข้อความเป็นภาษามือสำเร็จ ({len(segs)} ประโยค)")

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    end_ts = st.session_state.ep_segments[-1][0].split(" - ")[-1] if st.session_state.ep_segments else "00:00"
    st.subheader(f"💬 ซับไทยเต็มทั้งคลิป ({len(st.session_state.ep_segments)} ช่วงเวลา • จบที่ {end_ts})")
    subs_html = "".join([
        f'<div style="margin-bottom:6px;"><span class="ts-badge">{ts}</span>{txt}</div>'
        for ts, txt in st.session_state.ep_segments
    ])
    st.markdown(f'<div class="subtitle-scroll">{subs_html}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📝 สรุปเนื้อหาเพื่อศึกษาต่อ")
    full_transcript_text = " ".join([s[1] for s in st.session_state.ep_segments])
    key_points, keywords = summarize_for_study(full_transcript_text)

    if key_points:
        points_md = "\n".join([f"- **{idx}.** {pt}" for idx, pt in enumerate(key_points, 1)])
        st.markdown(f'<div class="summary-box">{points_md}</div>', unsafe_allow_html=True)

    if keywords:
        st.markdown("**🔑 คำศัพท์สำคัญ:**")
        kw_html = "".join([f'<span class="kw-chip">#{kw}</span>' for kw in keywords])
        st.markdown(kw_html, unsafe_allow_html=True)

    study_note_txt = (
        "=== บันทึกสรุปเนื้อหาและซับไทย (ED-PULSE) ===\n\n"
        "📌 สรุปใจความสำคัญ:\n" + "\n".join([f"{i}. {p}" for i, p in enumerate(key_points, 1)]) +
        "\n\n🔑 คำศัพท์สำคัญ: " + ", ".join(keywords) +
        "\n\n💬 ซับไทยทั้งหมด:\n" + "\n".join([f"[{ts}] {txt}" for ts, txt in st.session_state.ep_segments])
    )
    st.download_button(
        label="📥 ดาวน์โหลดสรุปบทเรียน + ซับไทย (.txt)",
        data=study_note_txt,
        file_name="ED_PULSE_Summary.txt",
        mime="text/plain",
        use_container_width=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    speed_mult = st.slider(
        "⚡ ปรับความเร็วในการทำท่าภาษามือ:",
        min_value=0.7, max_value=1.8, value=1.0, step=0.1
    )
    render_3d_avatar(st.session_state.ep_sequence, speed_multiplier=speed_mult)
    st.markdown('</div>', unsafe_allow_html=True)
