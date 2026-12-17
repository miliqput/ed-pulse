import streamlit as st
import streamlit.components.v1 as components
import json, re, os, shutil, subprocess, tempfile, uuid
from collections import Counter
from pythainlp.tokenize import word_tokenize, sent_tokenize
from pythainlp.tag import pos_tag

st.set_page_config(
    page_title="ED-PULSE | ล่ามภาษามือสากล 3D",
    page_icon="🤟",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Prompt', sans-serif; }
.stApp { background-color: #F1F5F9; color: #0F172A; }
.topbar { background: linear-gradient(120deg, #0F766E 0%, #0D9488 60%, #14B8A6 100%); padding: 0.95rem 1.4rem; border-radius: 14px; color: #FFF; margin-bottom: 1rem; box-shadow: 0 4px 14px rgba(15,118,110,0.18); }
.topbar h1 { margin: 0; font-size: 1.42rem; font-weight: 700; }
.topbar p { margin: 0.15rem 0 0 0; font-size: 0.87rem; opacity: 0.94; }
.panel-card { background: #FFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 1rem 1.15rem; box-shadow: 0 2px 10px rgba(15,23,42,0.04); margin-bottom: 0.9rem; }
.panel-title { font-size: 1.03rem; font-weight: 700; color: #0F766E; margin-bottom: 0.65rem; }
.summary-item { background: #F0FDFA; border-left: 4px solid #0D9488; border-radius: 8px; padding: 0.62rem 0.9rem; margin-bottom: 0.45rem; font-size: 0.92rem; color: #134E4A; }
.transcript-box { max-height: 220px; overflow-y: auto; background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 10px; padding: 0.75rem 0.9rem; font-size: 0.9rem; line-height: 1.65; }
.ts-pill { display: inline-block; background: #CCFBF1; color: #0F766E; font-weight: 600; font-size: 0.76rem; padding: 1px 7px; border-radius: 6px; margin-right: 6px; }
.kw-tag { display: inline-block; background: #E2E8F0; color: #334155; padding: 3px 10px; border-radius: 999px; font-size: 0.82rem; font-weight: 600; margin: 3px 4px 3px 0; }
.stButton > button { background: #0F766E; color: #FFF; border: none; border-radius: 10px; padding: 0.48rem 1.1rem; font-weight: 600; }
.stButton > button:hover { background: #115E59; color: #FFF; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------
# 1. คลังคำศัพท์ภาษาไทย -> ท่าภาษามือ (พื้นฐาน + การเรียนการสอนหลายรายวิชา)
# ------------------------------------------------------------------
SIGN_LEXICON = {
    # รสชาติ & การชี้ตัว (จากคลิปตัวอย่างทั้ง 2 คลิป)
    "อร่อย": ("DELICIOUS", "อร่อย", "MODIFIER", "HAPPY"),
    "หวาน": ("SWEET", "หวาน", "MODIFIER", "HAPPY"),
    "เปรี้ยว": ("SOUR", "เปรี้ยว", "MODIFIER", "SHOCK"),
    "เผ็ด": ("SPICY", "เผ็ด", "MODIFIER", "SHOCK"),
    "เค็ม": ("SALTY", "เค็ม", "MODIFIER", "DENY"),
    "จืด": ("BLAND", "จืด", "MODIFIER", "NEUTRAL"),

    # คณิตศาสตร์
    "สูตรคูณ": ("MULTIPLY", "สูตรคูณ/คูณ", "OBJECT", "FOCUS"),
    "บวก": ("ADD", "บวก (+)", "ACTION", "FOCUS"),
    "ลบ": ("SUBTRACT", "ลบ (-)", "ACTION", "FOCUS"),
    "คูณ": ("MULTIPLY", "คูณ (×)", "ACTION", "FOCUS"),
    "หาร": ("DIVIDE", "หาร (÷)", "ACTION", "FOCUS"),
    "เท่ากับ": ("EQUAL", "เท่ากับ (=)", "MODIFIER", "FOCUS"),
    "จำนวน": ("NUMBER", "จำนวน/ตัวเลข", "OBJECT", "FOCUS"),
    "ตัวเลข": ("NUMBER", "ตัวเลข", "OBJECT", "FOCUS"),
    "กราฟ": ("GRAPH", "กราฟ", "OBJECT", "FOCUS"),
    "มาก": ("BIG", "มาก/ใหญ่", "MODIFIER", "EMPHASIS"),
    "ใหญ่": ("BIG", "ใหญ่/มาก", "MODIFIER", "EMPHASIS"),
    "น้อย": ("SMALL", "น้อย/เล็ก", "MODIFIER", "FOCUS"),
    "เล็ก": ("SMALL", "เล็ก/น้อย", "MODIFIER", "FOCUS"),
    "หนึ่ง": ("NUM_1", "เลข 1", "OBJECT", "FOCUS"), "1": ("NUM_1", "เลข 1", "OBJECT", "FOCUS"),
    "สอง": ("NUM_2", "เลข 2", "OBJECT", "FOCUS"), "2": ("NUM_2", "เลข 2", "OBJECT", "FOCUS"),
    "สาม": ("NUM_3", "เลข 3", "OBJECT", "FOCUS"), "3": ("NUM_3", "เลข 3", "OBJECT", "FOCUS"),
    "สี่": ("NUM_4", "เลข 4", "OBJECT", "FOCUS"), "4": ("NUM_4", "เลข 4", "OBJECT", "FOCUS"),
    "ห้า": ("NUM_5", "เลข 5", "OBJECT", "FOCUS"), "5": ("NUM_5", "เลข 5", "OBJECT", "FOCUS"),

    # วิทยาศาสตร์
    "วิทยาศาสตร์": ("SCIENCE", "วิทยาศาสตร์", "OBJECT", "FOCUS"),
    "ทดลอง": ("SCIENCE", "ทดลอง", "ACTION", "FOCUS"),
    "พลังงาน": ("ENERGY", "พลังงาน", "OBJECT", "EMPHASIS"),
    "ไฟฟ้า": ("ENERGY", "ไฟฟ้า", "OBJECT", "FOCUS"),
    "แสง": ("LIGHT", "แสง", "OBJECT", "FOCUS"),
    "อากาศ": ("AIR", "อากาศ/ลม", "OBJECT", "FOCUS"),
    "ลม": ("AIR", "ลม/อากาศ", "OBJECT", "FOCUS"),
    "โลก": ("WORLD", "โลก", "OBJECT", "FOCUS"),
    "ดวงอาทิตย์": ("SUN", "ดวงอาทิตย์", "OBJECT", "FOCUS"),
    "ต้นไม้": ("PLANT", "ต้นไม้/พืช", "OBJECT", "FOCUS"),
    "พืช": ("PLANT", "พืช", "OBJECT", "FOCUS"),
    "สัตว์": ("ANIMAL", "สัตว์", "OBJECT", "FOCUS"),
    "เซลล์": ("CELL", "เซลล์", "OBJECT", "FOCUS"),
    "อะตอม": ("ATOM", "อะตอม", "OBJECT", "FOCUS"),
    "ร้อน": ("HOT", "ร้อน", "MODIFIER", "SHOCK"),
    "เย็น": ("COLD", "เย็น/หนาว", "MODIFIER", "SAD"),
    "หนาว": ("COLD", "หนาว/เย็น", "MODIFIER", "SAD"),

    # คอมพิวเตอร์ & เทคโนโลยี
    "คอมพิวเตอร์": ("COMPUTER", "คอมพิวเตอร์", "OBJECT", "FOCUS"),
    "อินเทอร์เน็ต": ("INTERNET", "อินเทอร์เน็ต", "OBJECT", "FOCUS"),
    "โปรแกรม": ("CODE", "โปรแกรม/โค้ด", "OBJECT", "FOCUS"),
    "โค้ด": ("CODE", "โค้ด", "OBJECT", "FOCUS"),
    "ข้อมูล": ("DATA", "ข้อมูล", "OBJECT", "FOCUS"),
    "แอป": ("APP", "แอปพลิเคชัน", "OBJECT", "FOCUS"),
    "วิดีโอ": ("VIDEO", "วิดีโอ", "OBJECT", "FOCUS"),
    "คลิป": ("VIDEO", "คลิปวิดีโอ", "OBJECT", "FOCUS"),
    "เสียง": ("LISTEN", "เสียง/ฟัง", "OBJECT", "FOCUS"),
    "คลิก": ("CLICK", "กด/คลิก", "ACTION", "FOCUS"),
    "กด": ("CLICK", "กด/คลิก", "ACTION", "FOCUS"),

    # ภาษา & สังคมศึกษา
    "ภาษา": ("LANGUAGE", "ภาษา", "OBJECT", "FOCUS"),
    "อังกฤษ": ("ENGLISH", "ภาษาอังกฤษ", "OBJECT", "FOCUS"),
    "ไทย": ("THAI", "ประเทศไทย/ไทย", "OBJECT", "FOCUS"),
    "ประโยค": ("SENTENCE", "ประโยค", "OBJECT", "FOCUS"),
    "คำศัพท์": ("WORD", "คำศัพท์", "OBJECT", "FOCUS"),
    "แปล": ("TRANSLATE", "แปล", "ACTION", "FOCUS"),
    "ความหมาย": ("MEANING", "ความหมาย", "OBJECT", "FOCUS"),
    "ประวัติศาสตร์": ("HISTORY", "ประวัติศาสตร์", "OBJECT", "FOCUS"),
    "ประเทศ": ("COUNTRY", "ประเทศ", "OBJECT", "FOCUS"),
    "เมือง": ("CITY", "เมือง", "OBJECT", "FOCUS"),
    "กฎหมาย": ("LAW", "กฎหมาย", "OBJECT", "EMPHASIS"),
    "วัฒนธรรม": ("CULTURE", "วัฒนธรรม", "OBJECT", "FOCUS"),

    # คำสั่งในห้องเรียน & คลิปการสอน
    "ตัวอย่าง": ("EXAMPLE", "ตัวอย่าง", "CONTEXT", "FOCUS"),
    "แบบฝึกหัด": ("PRACTICE", "แบบฝึกหัด", "OBJECT", "FOCUS"),
    "ทดสอบ": ("TEST", "ทดสอบ/สอบ", "ACTION", "FOCUS"),
    "สอบ": ("TEST", "สอบ", "ACTION", "FOCUS"),
    "คะแนน": ("SCORE", "คะแนน", "OBJECT", "FOCUS"),
    "ผ่าน": ("PASS", "ผ่าน", "MODIFIER", "HAPPY"),
    "ถูกต้อง": ("CORRECT", "ถูกต้อง", "MODIFIER", "YES"),
    "ถูก": ("CORRECT", "ถูก", "MODIFIER", "YES"),
    "ผิด": ("WRONG", "ผิด", "MODIFIER", "DENY"),
    "เริ่ม": ("START", "เริ่ม", "ACTION", "EMPHASIS"),
    "ต่อไป": ("NEXT", "ต่อไป", "CONTEXT", "FOCUS"),
    "ต่อ": ("NEXT", "ต่อ", "ACTION", "FOCUS"),
    "จด": ("WRITE", "จดบันทึก", "ACTION", "FOCUS"),
    "บันทึก": ("WRITE", "บันทึก", "ACTION", "FOCUS"),
    "กระดาน": ("BOARD", "กระดาน/จอ", "OBJECT", "FOCUS"),
    "คิด": ("THINK", "คิด", "ACTION", "FOCUS"),
    "ไอเดีย": ("IDEA", "ไอเดีย/ความคิด", "OBJECT", "HAPPY"),
    "จำ": ("REMEMBER", "จำ", "ACTION", "FOCUS"),
    "ลืม": ("FORGET", "ลืม", "ACTION", "SAD"),
    "บทเรียน": ("STUDY", "บทเรียน", "OBJECT", "FOCUS"),
    "การบ้าน": ("STUDY", "การบ้าน", "OBJECT", "FOCUS"),
    "หนังสือ": ("BOOK", "หนังสือ", "OBJECT", "FOCUS"),
    "อธิบาย": ("EXPLAIN", "อธิบาย", "ACTION", "EMPHASIS"),
    "เข้าใจ": ("UNDERSTAND", "เข้าใจ", "MODIFIER", "HAPPY"),
    "สำคัญ": ("IMPORTANT", "สำคัญ", "MODIFIER", "EMPHASIS"),
    "สรุป": ("SUMMARY", "สรุป", "MODIFIER", "EMPHASIS"),
    "อ่าน": ("BOOK", "อ่าน", "ACTION", "FOCUS"),
    "เขียน": ("WRITE", "เขียน", "ACTION", "FOCUS"),
    "พิมพ์": ("WRITE", "พิมพ์/เขียน", "ACTION", "FOCUS"),
    "เรียน": ("STUDY", "เรียน", "OBJECT", "FOCUS"),
    "สอน": ("TEACH", "สอน", "ACTION", "EMPHASIS"),

    # ประโยคฉุกเฉิน
    "อันตราย": ("DANGER", "อันตราย", "MODIFIER", "SHOCK"),
    "วิ่งหนี": ("RUN_AWAY", "วิ่งหนี", "ACTION", "SHOCK"),
    "เตือน": ("WARN", "เตือน", "ACTION", "EMPHASIS"),
    "ระวังตัว": ("BE_CAREFUL", "ระวังตัว", "ACTION", "EMPHASIS"),
    "ระวัง": ("BE_CAREFUL", "ระวัง", "ACTION", "EMPHASIS"),
    "ปลอดภัย": ("SAFE", "ปลอดภัยแล้ว", "MODIFIER", "HAPPY"),
    "ตามฉันมา": ("FOLLOW_ME", "ตามฉันมา", "ACTION", "EMPHASIS"),

    # ชีวิตประจำวัน & ทักทาย
    "เปิดเทอม": ("NEW_TERM", "เปิดเทอม", "CONTEXT", "HAPPY"),
    "มหาวิทยาลัย": ("UNIVERSITY", "มหาวิทยาลัย", "OBJECT", "FOCUS"),
    "รับน้อง": ("FRESHMAN", "รับน้อง", "ACTION", "HAPPY"),
    "พร้อม": ("READY", "พร้อม", "MODIFIER", "HAPPY"),
    "เกี่ยวกับ": ("ABOUT", "เกี่ยวกับ", "CONTEXT", "FOCUS"),
    "มีอะไร": ("QUESTION", "มีอะไร?", "QUESTION", "QUESTION"),
    "ทำอะไร": ("QUESTION", "ทำอะไร?", "ACTION", "QUESTION"),
    "กินแล้ว": ("ATE", "กินแล้ว", "ACTION", "HAPPY"),
    "ยังเลย": ("NOT_YET", "ยังเลย", "MODIFIER", "NEUTRAL"),
    "อิ่ม": ("FULL", "อิ่มแล้ว", "MODIFIER", "HAPPY"),
    "ไม่ว่าง": ("BUSY", "ไม่ว่าง/ยุ่ง", "MODIFIER", "FOCUS"),
    "ยุ่ง": ("BUSY", "ยุ่ง/ไม่ว่าง", "MODIFIER", "FOCUS"),
    "คุยกัน": ("TALK", "คุยกัน", "ACTION", "HAPPY"),
    "บาย": ("HELLO", "บาย", "ACTION", "HAPPY"),
    "พบกันใหม่": ("SEE_AGAIN", "พบกันใหม่", "ACTION", "HAPPY"),
    "ฉันรักเธอ": ("LOVE", "ฉันรักเธอ", "ACTION", "HAPPY"),
    "ฉันชื่อ": ("NAME", "ฉันชื่อ...", "SUBJECT", "HAPPY"),
    "ขอความช่วยเหลือ": ("HELP", "ขอความช่วยเหลือ", "ACTION", "EMPHASIS"),
    "ช่วยด้วย": ("HELP", "ช่วยด้วย", "ACTION", "EMPHASIS"),
    "ได้โปรด": ("PLEASE", "ได้โปรด", "MODIFIER", "SAD"),
    "ขอบคุณ": ("THANK", "ขอบคุณ", "ACTION", "HAPPY"),
    "ขอโทษ": ("SORRY", "ขอโทษ", "ACTION", "SAD"),
    "สวัสดี": ("HELLO", "สวัสดี", "CONTEXT", "HAPPY"),
    "หวัดดี": ("HELLO", "สวัสดี", "CONTEXT", "HAPPY"),
    "โชคดี": ("GOOD_LUCK", "โชคดี", "MODIFIER", "HAPPY"),
    "ยินดี": ("GLAD", "ยินดี", "MODIFIER", "HAPPY"),
    "ไม่สบาย": ("SICK", "ไม่สบาย", "MODIFIER", "SAD"),
    "ฉลาด": ("SMART", "ฉลาด", "MODIFIER", "HAPPY"),
    "ช่วย": ("HELP", "ช่วยเหลือ", "ACTION", "EMPHASIS"),
    "ชื่อ": ("NAME", "ชื่อ", "OBJECT", "FOCUS"),
    "หยุด": ("STOP", "หยุด", "ACTION", "EMPHASIS"),
    "โอเค": ("OK", "โอเค", "MODIFIER", "HAPPY"),
    "เจ็บ": ("HURT", "เจ็บ", "MODIFIER", "SAD"),

    # เวลา
    "เมื่อวาน": ("TIME_YESTERDAY", "เมื่อวาน", "CONTEXT", "FOCUS"),
    "พรุ่งนี้": ("TIME_TOMORROW", "พรุ่งนี้", "CONTEXT", "FOCUS"),
    "วันนี้": ("TIME_NOW", "วันนี้", "CONTEXT", "FOCUS"),
    "ตอนนี้": ("TIME_NOW", "ตอนนี้", "CONTEXT", "FOCUS"),
    "เวลา": ("TIME_NOW", "เวลา", "CONTEXT", "FOCUS"),
    "พอแล้ว": ("DONE", "พอแล้ว/เสร็จ", "MODIFIER", "HAPPY"),
    "เสร็จ": ("DONE", "เสร็จแล้ว", "MODIFIER", "HAPPY"),
    "จบ": ("DONE", "จบแล้ว", "MODIFIER", "FOCUS"),

    # บุคคล (ชี้เข้าหาตัว / ชี้ออก)
    "ทุกคน": ("EVERYONE", "ทุกคน", "SUBJECT", "HAPPY"),
    "นักเรียน": ("STUDY", "นักเรียน", "SUBJECT", "FOCUS"),
    "อาจารย์": ("TEACH", "อาจารย์", "SUBJECT", "EMPHASIS"),
    "เพื่อน": ("FRIEND", "เพื่อน", "SUBJECT", "HAPPY"),
    "ครู": ("TEACH", "ครู", "SUBJECT", "EMPHASIS"),
    "พ่อ": ("DAD", "พ่อ", "SUBJECT", "NEUTRAL"),
    "แม่": ("MOM", "แม่", "SUBJECT", "NEUTRAL"),
    "ฉัน": ("ME", "ฉัน", "SUBJECT", "NEUTRAL"),
    "ผม": ("ME", "ผม", "SUBJECT", "NEUTRAL"),
    "เรา": ("ME", "พวกเรา", "SUBJECT", "NEUTRAL"),
    "หนู": ("ME", "หนู", "SUBJECT", "NEUTRAL"),
    "คุณ": ("YOU", "คุณ", "SUBJECT", "EMPHASIS"),
    "เธอ": ("YOU", "เธอ", "SUBJECT", "EMPHASIS"),

    # กริยาพื้นฐาน
    "กิน": ("EAT", "กิน", "ACTION", "FOCUS"),
    "ทาน": ("EAT", "ทาน/กิน", "ACTION", "FOCUS"),
    "ข้าว": ("EAT", "ข้าว/อาหาร", "OBJECT", "FOCUS"),
    "ดื่ม": ("DRINK", "ดื่ม", "ACTION", "FOCUS"),
    "น้ำ": ("WATER", "น้ำ", "OBJECT", "FOCUS"),
    "นอน": ("SLEEP", "นอน", "ACTION", "NEUTRAL"),
    "ไป": ("GO", "ไป", "ACTION", "FOCUS"),
    "มา": ("COME", "มา", "ACTION", "FOCUS"),
    "บ้าน": ("HOME", "บ้าน", "OBJECT", "FOCUS"),
    "ฟัง": ("LISTEN", "ฟัง", "ACTION", "FOCUS"),
    "ดู": ("LOOK", "ดู/มอง", "ACTION", "FOCUS"),
    "เห็น": ("LOOK", "เห็น/มอง", "ACTION", "FOCUS"),
    "เปิด": ("OPEN", "เปิด", "ACTION", "FOCUS"),
    "ปิด": ("CLOSE", "ปิด", "ACTION", "FOCUS"),
    "ให้": ("GIVE", "ให้", "ACTION", "FOCUS"),
    "เอา": ("WANT", "ต้องการ/เอา", "ACTION", "FOCUS"),
    "ต้องการ": ("WANT", "ต้องการ", "ACTION", "FOCUS"),
    "รัก": ("LOVE", "รัก", "ACTION", "HAPPY"),
    "ชอบ": ("LIKE", "ชอบ", "ACTION", "HAPPY"),
    "ดีใจ": ("HAPPY", "ดีใจ", "MODIFIER", "HAPPY"),
    "ดี": ("GOOD", "ดี", "MODIFIER", "HAPPY"),
    "เศร้า": ("SAD", "เศร้า", "MODIFIER", "SAD"),
    "กลัว": ("AFRAID", "กลัว", "MODIFIER", "SAD"),

    # คำถาม & ยืนยัน/ปฏิเสธ
    "เมื่อไหร่": ("WHEN", "เมื่อไหร่?", "MODIFIER", "QUESTION"),
    "อย่างไร": ("HOW", "อย่างไร?", "MODIFIER", "QUESTION"),
    "ที่ไหน": ("WHERE", "ที่ไหน?", "MODIFIER", "QUESTION"),
    "อะไร": ("QUESTION", "อะไร?", "MODIFIER", "QUESTION"),
    "ทำไม": ("QUESTION", "ทำไม?", "MODIFIER", "QUESTION"),
    "ยังไง": ("HOW", "ยังไง?", "MODIFIER", "QUESTION"),
    "ใคร": ("WHO", "ใคร?", "SUBJECT", "QUESTION"),
    "ไหม": ("QUESTION", "ใช่ไหม?", "MODIFIER", "QUESTION"),
    "ใช่": ("YES", "ใช่", "MODIFIER", "YES"),
    "ได้": ("YES", "ได้/โอเค", "MODIFIER", "HAPPY"),
    "ไม่": ("NO", "ไม่", "MODIFIER", "DENY"),
    "ห้าม": ("NO", "ห้าม/ไม่", "MODIFIER", "DENY"),
}

THAI_CHAR_MAP = {
    "ก": "ASL_K", "ข": "ASL_K", "ค": "ASL_K", "ฆ": "ASL_K",
    "ง": "ASL_W", "จ": "ASL_J", "ฉ": "ASL_C", "ช": "ASL_C", "ซ": "ASL_S",
    "ญ": "ASL_Y", "ด": "ASL_D", "ต": "ASL_T", "ถ": "ASL_T", "ท": "ASL_H", "ธ": "ASL_H",
    "น": "ASL_N", "บ": "ASL_B", "ป": "ASL_P", "ผ": "ASL_P", "ฝ": "ASL_F", "พ": "ASL_P", "ฟ": "ASL_F",
    "ม": "ASL_M", "ย": "ASL_Y", "ร": "ASL_R", "ล": "ASL_L", "ว": "ASL_W",
    "ศ": "ASL_S", "ษ": "ASL_S", "ส": "ASL_S", "ห": "ASL_H", "อ": "ASL_O", "ฮ": "ASL_H",
    "ะ": "ASL_A", "ั": "ASL_A", "า": "ASL_A", "ำ": "ASL_A",
    "ิ": "ASL_I", "ี": "ASL_I", "ึ": "ASL_U", "ื": "ASL_U", "ุ": "ASL_U", "ู": "ASL_U",
    "เ": "ASL_E", "แ": "ASL_E", "โ": "ASL_O", "ใ": "ASL_I", "ไ": "ASL_I",
    "็": "ASL_E", "่": "ASL_T", "้": "ASL_H", "๊": "ASL_Z", "๋": "ASL_J", "์": "ASL_S"
}

SORTED_LEX_KEYS = sorted(SIGN_LEXICON.keys(), key=len, reverse=True)
STOP_WORDS_SIGN = {"ที่","ซึ่ง","และ","หรือ","แต่","ก็","จะ","ให้","ว่า","เป็น","คือ","มี","ใน","ของ","กับ","จาก","อยู่","แล้ว","นะ","ครับ","ค่ะ","คะ","เลย","นี้","นั้น","การ","ความ","หน่อย","กัน","ด้วย","เคย","อย่าง","เดียว","ก็คง"}

def detect_emotion(s: str) -> str:
    if any(w in s for w in ["?", "ไหม", "อะไร", "ทำไม", "ยังไง", "อย่างไร", "ที่ไหน", "เมื่อไหร่", "เท่าไร", "ใคร"]): return "QUESTION"
    if any(w in s for w in ["!", "ตกใจ", "ช็อก", "อันตราย", "วิ่งหนี", "เผ็ด", "เปรี้ยว", "ร้อน"]): return "SHOCK"
    if any(w in s for w in ["เสียใจ", "ขอโทษ", "ไม่สบาย", "เศร้า", "เจ็บ", "กลัว", "ลืม", "หนาว"]): return "SAD"
    if any(w in s for w in ["ไม่", "ห้าม", "ผิด", "เค็ม"]): return "DENY"
    if any(w in s for w in ["ใช่", "จริง", "แน่นอน", "ถูก"]): return "YES"
    if any(w in s for w in ["สวัสดี", "ขอบคุณ", "ดีใจ", "รัก", "ชอบ", "โชคดี", "อร่อย", "หวาน", "ผ่าน", "เข้าใจ", "พร้อม"]): return "HAPPY"
    return "FOCUS"

def spell_word_steps(word: str):
    steps = []
    clean = re.sub(r'[^ก-ฮa-zA-Zะ-ูเ-์]', '', word)
    for ch in clean[:12]:
        up = ch.upper()
        if 'A' <= up <= 'Z':
            steps.append((f"ASL_{up}", f"สะกด '{up}'", "FOCUS"))
        elif ch in THAI_CHAR_MAP:
            steps.append((THAI_CHAR_MAP[ch], f"สะกด '{ch}'", "FOCUS"))
    return steps

def extract_signs_from_text(txt: str):
    matches = []
    occupied = [False] * len(txt)

    for key in SORTED_LEX_KEYS:
        start = 0
        while True:
            idx = txt.find(key, start)
            if idx == -1:
                break
            end = idx + len(key)
            if not any(occupied[idx:end]):
                g, gl, role, ge = SIGN_LEXICON[key]
                matches.append((idx, [(g, gl, ge)]))
                for k in range(idx, end):
                    occupied[k] = True
            start = end

    for tok in word_tokenize(txt, engine="newmm", keep_whitespace=False):
        t = tok.strip()
        if len(t) >= 2 and t not in STOP_WORDS_SIGN and re.match(r'^[\u0E00-\u0E7Fa-zA-Z]+$', t):
            idx = txt.find(t)
            if idx != -1 and not any(occupied[idx:idx + len(t)]):
                sp_steps = spell_word_steps(t)
                if sp_steps:
                    matches.append((idx, sp_steps))
                for k in range(idx, idx + len(t)):
                    occupied[k] = True

    matches.sort(key=lambda x: x[0])
    result = []
    for _, step_list in matches:
        result.extend(step_list)
    return result

def build_sign_sequence(segments):
    seq = []
    for ts, sent in segments:
        txt = sent.strip()
        if not txt:
            continue
        emo = detect_emotion(txt)
        steps = extract_signs_from_text(txt)
        if not steps:
            steps = [("EXPLAIN", "อธิบายเนื้อหา", emo), ("IMPORTANT", "จุดสำคัญ", emo)]
        chain = " ➔ ".join(s[1] for s in steps[:6]) + (" ..." if len(steps) > 6 else "")
        for g, gl, ge in steps:
            dur = 1.25 if gl.startswith("สะกด") else 2.1
            seq.append({
                "timestamp": ts,
                "sentence": txt,
                "gloss_chain": chain,
                "active_gloss": gl,
                "gesture": g,
                "emotion": ge if ge != "NEUTRAL" else emo,
                "duration": dur
            })
    return seq

# ------------------------------------------------------------------
# 2. ระบบถอดเสียง (FFmpeg + Faster-Whisper) & YouTube (CC ทุกภาษา + Error จริง)
# ------------------------------------------------------------------
def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None

@st.cache_resource
def load_whisper(size="base"):
    from faster_whisper import WhisperModel
    return WhisperModel(size, device="cpu", compute_type="int8")

def format_sec(sec):
    sec = max(0, float(sec))
    return f"{int(sec // 60):02d}:{int(sec % 60):02d}"

def transcribe_full(path, model_size="base", pbar=None):
    if not has_ffmpeg():
        raise RuntimeError("ไม่พบโปรแกรม FFmpeg ในเครื่องนี้ กรุณาติดตั้งก่อนใช้งานครับ")
    wav = os.path.join(tempfile.gettempdir(), f"edpulse_{uuid.uuid4().hex}.wav")
    try:
        if pbar: pbar.progress(0.2, text="กำลังแปลงไฟล์เสียงเป็น 16kHz Mono...")
        cmd = ["ffmpeg", "-y", "-i", path, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", wav]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0 or not os.path.exists(wav) or os.path.getsize(wav) < 1000:
            raise RuntimeError("ไม่สามารถอ่านแทร็กเสียงจากไฟล์นี้ได้ (ตรวจสอบว่าไฟล์มีเสียงพูดและไม่เสียหาย)")
        if pbar: pbar.progress(0.55, text=f"กำลังโหลดโมเดล Whisper ({model_size}) และถอดเสียงภาษาไทย...")
        model = load_whisper(model_size)
        segs, _ = model.transcribe(
            wav,
            language="th",
            task="transcribe",
            beam_size=5,
            temperature=0.0,
            vad_filter=False,
            no_speech_threshold=0.35,
            condition_on_previous_text=False,
        )
        res = [(f"{format_sec(s.start)} - {format_sec(s.end)}", s.text.strip()) for s in segs if s.text.strip()]
        if not res:
            raise RuntimeError("ไม่พบเสียงพูดภาษาไทยในไฟล์นี้")
        return res
    finally:
        if os.path.exists(wav):
            try: os.remove(wav)
            except Exception: pass

def extract_youtube_id(url: str):
    for p in [r'(?:v=|\/embed\/|\/shorts\/|\/live\/|youtu\.be\/)([0-9A-Za-z_-]{11})', r'^([0-9A-Za-z_-]{11})$']:
        m = re.search(p, url.strip())
        if m: return m.group(1)
    return None

def process_youtube(url, model_size="base", pbar=None):
    vid = extract_youtube_id(url)
    if not vid:
        raise ValueError("ลิงก์ YouTube ไม่ถูกต้อง กรุณาวางลิงก์เช่น https://youtu.be/... หรือ https://www.youtube.com/watch?v=...")

    cc_error = None
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        if pbar:
            pbar.progress(0.25, text="กำลังค้นหาคำบรรยาย (CC) จาก YouTube...")
        raw = None
        api = YouTubeTranscriptApi()
        if hasattr(api, "list"):
            tlist = api.list(vid)
            for finder in (
                lambda: tlist.find_manually_created_transcript(['th']),
                lambda: tlist.find_generated_transcript(['th']),
                lambda: tlist.find_transcript(['th', 'en']),
            ):
                try:
                    t = finder()
                    raw = t.translate('th').fetch() if getattr(t, "language_code", "th") != "th" and getattr(t, "is_translatable", False) else t.fetch()
                    break
                except Exception:
                    continue
            if not raw:
                for t in tlist:
                    try:
                        raw = t.translate('th').fetch() if getattr(t, "is_translatable", False) and getattr(t, "language_code", "") != "th" else t.fetch()
                        break
                    except Exception:
                        continue
        else:
            raw = YouTubeTranscriptApi.get_transcript(vid, languages=['th', 'en'])

        if raw:
            segs, buf, bs, be = [], [], None, 0.0
            for it in raw:
                ts = it.start if hasattr(it, "start") else it["start"]
                td = it.duration if hasattr(it, "duration") else it.get("duration", 2.0)
                tt = (it.text if hasattr(it, "text") else it["text"]).strip()
                if not tt: continue
                if bs is None: bs = ts
                buf.append(tt); be = ts + td
                if len(" ".join(buf)) >= 48 or tt.endswith(("ครับ", "ค่ะ", ".", "?")):
                    segs.append((f"{format_sec(bs)} - {format_sec(be)}", " ".join(buf)))
                    buf, bs = [], None
            if buf and bs is not None:
                segs.append((f"{format_sec(bs)} - {format_sec(be)}", " ".join(buf)))
            if segs:
                return segs, f"ดึงคำบรรยาย (CC) สำเร็จ ({len(segs)} ช่วง)"
    except Exception as e:
        cc_error = str(e)

    import yt_dlp
    client_profiles = [["tv_embedded"], ["ios"], ["mweb"], ["android"]]
    for i, clients in enumerate(client_profiles):
        if pbar:
            pbar.progress(0.45 + i * 0.12, text=f"กำลังลองดึงเสียง ({i+1}/{len(client_profiles)})...")
        out_tpl = os.path.join(tempfile.gettempdir(), f"{vid}_{uuid.uuid4().hex}.%(ext)s")
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "format": "bestaudio/best",
            "outtmpl": out_tpl,
            "extractor_args": {"youtube": {"player_client": clients}},
        }
        dl_path = None
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=True)
                dl_path = ydl.prepare_filename(info)
            if dl_path and os.path.exists(dl_path) and os.path.getsize(dl_path) > 1000:
                return transcribe_full(dl_path, model_size, pbar), "ถอดเสียงจากวิดีโอ YouTube สำเร็จ"
        except Exception:
            pass
        finally:
            if dl_path and os.path.exists(dl_path):
                try: os.remove(dl_path)
                except Exception: pass

    detail = f" (สาเหตุจากระบบ CC: {cc_error})" if cc_error else ""
    raise RuntimeError(f"ดึงคำบรรยายไม่สำเร็จและ YouTube บล็อกการดึงเสียงจาก Cloud (HTTP 403){detail}")

STOP = {"ที่","ซึ่ง","และ","หรือ","แต่","ก็","จะ","ได้","ให้","ว่า","เป็น","คือ","มี","ใน","ของ","กับ","จาก","อยู่","แล้ว","นะ","ครับ","ค่ะ","คะ","เลย","มาก","นี้","นั้น","การ","ความ"}
def summarize_content(text, n=4):
    if not text.strip(): return [], []
    words = word_tokenize(text, engine="newmm", keep_whitespace=False)
    tagged = pos_tag(words, engine="perceptron", corpus="orchid")
    freq = Counter(w for w, p in tagged if len(w) >= 2 and w not in STOP and re.match(r'^[\u0E00-\u0E7Fa-zA-Z]+$', w) and (p.startswith("N") or p.startswith("V")))
    kws = [w for w, _ in freq.most_common(8)]
    sents = sent_tokenize(text)
    scored = [(i, s.strip(), sum(freq.get(w, 0) for w in word_tokenize(s, engine="newmm")) / max(1, len(s) ** 0.5)) for i, s in enumerate(sents) if len(s.strip()) > 5]
    top = [x[1] for x in sorted(sorted(scored, key=lambda x: x[2], reverse=True)[:n], key=lambda x: x[0])]
    return top or [text], kws

# ------------------------------------------------------------------
# 3. โมเดลล่ามภาษามือ 3D (แยกตำแหน่งมือ หน้า/ปาก/อก/ศีรษะ/2 มือชัดเจน)
# ------------------------------------------------------------------
def render_3d_avatar(sign_sequence, speed_multiplier=0.95):
    seq_json = json.dumps(sign_sequence, ensure_ascii=False)
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{{margin:0;padding:0;overflow:hidden;background:#0F172A;font-family:'Prompt',sans-serif;touch-action:none;}}
    #c{{width:100%;height:395px;position:relative;background:radial-gradient(circle at 50% 35%,#1E3A8A,#0F172A);border:2px solid #334155;border-radius:14px;box-sizing:border-box;overflow:hidden;}}
    #b{{position:absolute;top:8px;left:8px;background:#0F766E;color:#FFF;padding:3px 10px;border-radius:999px;font-size:11px;font-weight:600;z-index:10;}}
    #ctr{{position:absolute;top:8px;right:8px;display:flex;gap:5px;z-index:10;}}
    .btn{{background:rgba(15,23,42,.85);border:1px solid #14B8A6;color:#FFF;padding:3px 9px;border-radius:999px;font-size:10.5px;font-weight:600;cursor:pointer;}}
    #sub{{position:absolute;bottom:8px;left:50%;transform:translateX(-50%);background:rgba(15,23,42,.94);border:1px solid #2DD4BF;padding:8px 14px;border-radius:10px;text-align:center;width:93%;max-width:520px;z-index:10;}}
    #gp{{display:inline-block;background:#0F766E;color:#CCFBF1;font-size:10.5px;font-weight:600;padding:1px 9px;border-radius:999px;margin-bottom:2px;}}
    #st{{font-size:13.5px;font-weight:600;color:#FFF;margin:2px 0 0;}}
    #at{{font-size:13.5px;color:#FDE047;margin:3px 0 0;font-weight:700;}}
    </style><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script></head><body>
    <div id="c"><div id="b">🤟 ล่ามภาษามือสากล 3D (IS + Natural Motion)</div>
    <div id="ctr"><button class="btn" onclick="tp()" id="pb">⏸️ พัก</button><button class="btn" onclick="rp()">🔄 ซ้ำ</button><button class="btn" onclick="rc()">🎥 ตรง</button></div>
    <div id="sub"><div id="gp">โครงสร้างภาษามือ</div><p id="st">กำลังโหลด...</p><p id="at">ใช้นิ้วหรือเมาส์ลากหมุนดูองศามือได้</p></div></div>
    <script>
    const seq={seq_json}, spd={speed_multiplier};
    const el=document.getElementById('c');
    const scene=new THREE.Scene(); scene.background=new THREE.Color(0x0F172A);
    const cam=new THREE.PerspectiveCamera(34,el.clientWidth/el.clientHeight,0.1,100);
    cam.position.set(0,1.46,3.65); cam.lookAt(0,1.36,0);
    const ren=new THREE.WebGLRenderer({{antialias:true}}); ren.setSize(el.clientWidth,el.clientHeight); ren.setPixelRatio(window.devicePixelRatio); el.appendChild(ren.domElement);
    scene.add(new THREE.HemisphereLight(0xffffff,0x475569,1.15));
    const kl=new THREE.DirectionalLight(0xffffff,1.3); kl.position.set(2.2,3.8,4); scene.add(kl);
    const rl=new THREE.DirectionalLight(0xe2e8f0,0.7); rl.position.set(-2.4,1.6,2.5); scene.add(rl);

    const skin=new THREE.MeshStandardMaterial({{color:0xF6C7AA,roughness:0.38}});
    const jMat=new THREE.MeshStandardMaterial({{color:0xC88A65,roughness:0.55}});
    const nailM=new THREE.MeshStandardMaterial({{color:0xFFF5EE,roughness:0.25}});
    const suit=new THREE.MeshStandardMaterial({{color:0x475569,roughness:0.55}});
    const shirt=new THREE.MeshStandardMaterial({{color:0x0F766E,roughness:0.45}});
    const hair=new THREE.MeshStandardMaterial({{color:0x1E293B,roughness:0.65}});
    const eyeW=new THREE.MeshStandardMaterial({{color:0xFFFFFF,roughness:0.2}});
    const pup=new THREE.MeshStandardMaterial({{color:0x0F172A,roughness:0.1}});
    const mMat=new THREE.MeshStandardMaterial({{color:0xBE123C,roughness:0.35}});

    const av=new THREE.Group(); scene.add(av);
    const torso=new THREE.Mesh(new THREE.CylinderGeometry(0.45,0.38,1.22,32),suit); torso.position.y=0.92; av.add(torso);
    const sh=new THREE.Mesh(new THREE.CylinderGeometry(0.16,0.08,0.64,16),shirt); sh.position.set(0,1.22,0.34); sh.rotation.x=-0.1; av.add(sh);
    const nk=new THREE.Mesh(new THREE.CylinderGeometry(0.145,0.165,0.22,24),skin); nk.position.y=1.63; av.add(nk);
    const hd=new THREE.Group(); hd.position.set(0,1.94,0); av.add(hd);
    hd.add(new THREE.Mesh(new THREE.SphereGeometry(0.34,32,32),skin));
    const hr=new THREE.Mesh(new THREE.SphereGeometry(0.358,32,32,0,Math.PI*2,0,Math.PI*0.58),hair); hr.rotation.x=-0.18; hd.add(hr);
    const mkEye=x=>{{const g=new THREE.Group();g.position.set(x,0.035,0.315);g.add(new THREE.Mesh(new THREE.SphereGeometry(0.042,16,16),eyeW));const p=new THREE.Mesh(new THREE.SphereGeometry(0.024,16,16),pup);p.position.z=0.024;g.add(p);hd.add(g);return g;}};
    mkEye(-0.115); mkEye(0.115);
    const lBr=new THREE.Mesh(new THREE.BoxGeometry(0.1,0.019,0.02),hair); lBr.position.set(-0.115,0.112,0.325); hd.add(lBr);
    const rBr=new THREE.Mesh(new THREE.BoxGeometry(0.1,0.019,0.02),hair); rBr.position.set(0.115,0.112,0.325); hd.add(rBr);
    const mth=new THREE.Mesh(new THREE.SphereGeometry(0.046,20,16),mMat); mth.scale.set(1.22,0.44,0.5); mth.position.set(0,-0.09,0.322); hd.add(mth);

    function makeArm(isL){{
        const s = isL ? -1 : 1;
        const shd = new THREE.Group(); shd.position.set(s * 0.65, 1.42, 0.06); av.add(shd);
        shd.add(new THREE.Mesh(new THREE.SphereGeometry(0.132, 24, 24), suit));
        const ua = new THREE.Mesh(new THREE.CylinderGeometry(0.102, 0.086, 0.42, 24), suit); ua.position.y = -0.21; shd.add(ua);

        const elb = new THREE.Group(); elb.position.set(0, -0.43, 0); shd.add(elb);
        elb.add(new THREE.Mesh(new THREE.SphereGeometry(0.084, 20, 20), suit));
        const fa = new THREE.Mesh(new THREE.CylinderGeometry(0.086, 0.072, 0.38, 24), suit); fa.position.y = -0.19; elb.add(fa);
        const cf = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.032, 24), shirt); cf.position.y = -0.385; elb.add(cf);

        const wr = new THREE.Group(); wr.position.set(0, -0.415, 0); wr.scale.set(1.32, 1.32, 1.32); elb.add(wr);
        const wj = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.062, 0.045, 20), skin);
        wj.scale.set(1.15, 1.0, 0.62); wj.position.y = -0.022; wr.add(wj);
        const pm = new THREE.Mesh(new THREE.BoxGeometry(0.156, 0.165, 0.048), skin);
        pm.position.set(0, -0.112, 0); wr.add(pm);
        const knBar = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.156, 16), skin);
        knBar.rotation.z = Math.PI / 2; knBar.position.set(0, -0.192, 0); wr.add(knBar);
        const thPad = new THREE.Mesh(new THREE.SphereGeometry(0.046, 18, 18), skin);
        thPad.scale.set(0.85, 1.25, 0.68); thPad.position.set(-s * 0.058, -0.105, 0.018); wr.add(thPad);

        function seg(rt, rb, ln, tip){{
            const g = new THREE.Group();
            const c = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, ln, 20), skin); c.position.y = -ln / 2; g.add(c);
            const cap = new THREE.Mesh(new THREE.SphereGeometry(rb, 16, 16), tip ? skin : jMat); cap.position.y = -ln; g.add(cap);
            if(tip){{
                const nl = new THREE.Mesh(new THREE.BoxGeometry(rb * 1.25, ln * 0.52, rb * 0.28), nailM);
                nl.position.set(0, -ln * 0.62, -rb * 0.85); g.add(nl);
            }}
            return g;
        }}
        const fgs = [];
        const ox = [-s*0.058, -s*0.019, s*0.020, s*0.058];
        const oy = [-0.190, -0.200, -0.192, -0.172];
        const ln = [0.148, 0.168, 0.156, 0.118];
        const rd = [0.0185, 0.0195, 0.0182, 0.0155];
        for(let i = 0; i < 4; i++){{
            const r = rd[i], b = new THREE.Group();
            b.position.set(ox[i], oy[i], 0);
            b.add(new THREE.Mesh(new THREE.SphereGeometry(r * 1.05, 16, 16), skin));
            const l1 = ln[i] * 0.44, l2 = ln[i] * 0.31, l3 = ln[i] * 0.25;
            b.add(seg(r, r * 0.90, l1, false));
            const m = new THREE.Group(); m.position.y = -l1; m.add(seg(r * 0.90, r * 0.82, l2, false));
            const t = new THREE.Group(); t.position.y = -l2; t.add(seg(r * 0.82, r * 0.72, l3, true));
            m.add(t); b.add(m); wr.add(b); fgs.push({{b, m, t}});
        }}
        const tb = new THREE.Group();
        tb.position.set(-s * 0.088, -0.118, 0.022);
        tb.add(new THREE.Mesh(new THREE.SphereGeometry(0.022, 16, 16), skin));
        tb.add(seg(0.022, 0.0195, 0.064, false));
        const tt = new THREE.Group(); tt.position.y = -0.064;
        tt.add(seg(0.0195, 0.0175, 0.052, true));
        tb.add(tt); wr.add(tb);
        return {{s, shd, elb, wr, fgs, tb, tt}};
    }}
    const rArm=makeArm(false), lArm=makeArm(true);

    const fs = (rF, rSp, rT, rW=[0,0,0]) => ({{
        rS:[-0.96,0.0,0.40], rE:[-1.58,0,0], rW, rF, rSp, rT,
        lS:[-0.62,0.0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.03,0,0]
    }});
    const twoH = (rF, lF, rSp=0.05, lSp=0.05, rS=[-0.88,0,0.34], lS=[-0.88,0,-0.34], rW=[0,0,0], lW=[0,0,0]) => ({{
        rS, rE:[-1.52,0,0], rW, rF, rSp, rT:[0.2,0.55],
        lS, lE:[-1.52,0,0], lW, lF, lSp, lT:[0.2,0.55], h:[0.03,0,0]
    }});
    const mouthH = (rF, rT=[0.2,0.5], rW=[0.2,0,0], rSp=0.0) => ({{
        rS:[-1.12,0.14,0.22], rE:[-1.88,0,0], rW, rF, rSp, rT,
        lS:[-0.62,0.0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.04,0,0]
    }});
    const headH = (rF, rT=[0.2,0.5], rW=[0,0,0], rSp=0.0) => ({{
        rS:[-1.28,0.12,0.38], rE:[-1.86,0,0], rW, rF, rSp, rT,
        lS:[-0.62,0.0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.02,0.04,0]
    }});

    const P={{
        // สะกดนิ้วมือ (ASL)
        ASL_A: fs([1.55,1.55,1.55,1.55], 0.0, [0.10,0.75]), ASL_B: fs([0,0,0,0], 0.0, [0.85,0.20]),
        ASL_C: fs([0.85,0.85,0.85,0.85], 0.03, [0.55,0.65], [0,0,-0.35]), ASL_D: fs([0,1.45,1.45,1.45], 0.0, [0.85,0.30]),
        ASL_E: fs([1.45,1.45,1.45,1.45], 0.0, [1.05,0.18]), ASL_F: fs([1.28,0,0,0], 0.16, [0.95,0.35], [0,0,-0.25]),
        ASL_G: fs([0,1.45,1.45,1.45], 0.0, [0.25,0.65], [0,0,1.25]), ASL_H: fs([0,0,1.45,1.45], 0.02, [0.75,0.25], [0,0,1.25]),
        ASL_I: fs([1.50,1.50,1.50,0], 0.0, [0.95,0.20]), ASL_J: fs([1.50,1.50,1.50,0], 0.0, [0.95,0.20], [0.2,0,0.45]),
        ASL_K: fs([0,0,1.45,1.45], 0.18, [0.55,0.45]), ASL_L: fs([0,1.50,1.50,1.50], 0.0, [0.0,0.95]),
        ASL_M: fs([1.25,1.25,1.25,1.50], 0.0, [0.95,0.10], [0.45,0,0]), ASL_N: fs([1.25,1.25,1.50,1.50], 0.0, [0.95,0.10], [0.45,0,0]),
        ASL_O: fs([1.22,1.22,1.22,1.22], 0.0, [0.98,0.42], [0,0,-0.35]), ASL_P: fs([0,0,1.45,1.45], 0.16, [0.55,0.45], [1.15,0,0]),
        ASL_Q: fs([0,1.45,1.45,1.45], 0.0, [0.35,0.60], [1.15,0,0]), ASL_R: fs([0,0,1.45,1.45], -0.06, [0.85,0.20]),
        ASL_S: fs([1.60,1.60,1.60,1.60], 0.0, [1.05,0.12]), ASL_T: fs([1.50,1.50,1.50,1.50], 0.0, [0.75,0.35]),
        ASL_U: fs([0,0,1.45,1.45], 0.0, [0.85,0.20]), ASL_V: fs([0,0,1.45,1.45], 0.22, [0.85,0.20]),
        ASL_W: fs([0,0,0,1.45], 0.20, [0.85,0.20]), ASL_X: fs([0.95,1.50,1.50,1.50], 0.0, [0.95,0.20]),
        ASL_Y: fs([1.50,1.50,1.50,0], 0.0, [0.0,0.95]), ASL_Z: fs([0,1.45,1.45,1.45], 0.0, [0.85,0.20], [0,0,0.35]),

        // ชี้เข้าหาตัว / ชี้ออก
        ME:  {{rS:[-0.88,0.28,0.12], rE:[-2.05,0,0], rW:[0.35,-0.45,-0.25], rF:[0,1.55,1.55,1.55], rSp:0, rT:[0.85,0.2], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.05,0,0]}},
        YOU: {{rS:[-1.18,0.0,0.22], rE:[-0.82,0,0], rW:[0.15,0,0], rF:[0,1.55,1.55,1.55], rSp:0, rT:[0.85,0.2], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[-0.03,0,0]}},

        // รสชาติ (ระดับปาก/แก้ม)
        DELICIOUS: mouthH([0,1.5,1.5,1.5], [0.0,0.92], [0.2,-0.25,0]),
        SWEET:     {{rS:[-1.15,0,0.36], rE:[-1.82,0,0], rW:[0,0,-0.15], rF:[1.55,1.55,1.55,1.55], rSp:0, rT:[0.0,0.98], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.02,0,-0.05]}},
        SOUR:      mouthH([0,1.5,1.5,1.5], [0.85,0.2], [0.15,-0.2,0]),
        SPICY:     mouthH([0,0,0,0], [0.15,0.65], [0.85,0,0], 0.12),
        SALTY:     mouthH([0,0,1.45,1.45], [0.85,0.2], [0.35,0.25,0.95]),
        BLAND:     mouthH([1.5,1.5,1.5,0], [0.85,0.2], [0,0,0]),

        // คณิตศาสตร์ (2 มือประสานกัน)
        ADD:      twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-0.90,0,0.28], [-0.82,0,-0.28], [0,0,0], [0,0,-1.1]),
        SUBTRACT: twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.88,0,0.32], [-0.88,0,-0.32], [0.2,0,0], [0.35,0,0]),
        MULTIPLY: twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-0.90,0,0.22], [-0.90,0,-0.22], [0,0,-0.5], [0,0,0.5]),
        DIVIDE:   twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.95,0,0.30], [-0.80,0,-0.30], [0,0,-0.4], [0,0,0.4]),
        EQUAL:    twoH([0,0,1.45,1.45], [0,0,1.45,1.45], 0, 0),
        NUMBER:   twoH([0.5,0.5,0.5,0.5], [0.5,0.5,0.5,0.5], 0.1, 0.1),
        GRAPH:    twoH([0,1.45,1.45,1.45], [0,0,0,0], 0, 0, [-0.92,0,0.34], [-0.82,0,-0.32]),
        BIG:      twoH([0,0,0,0], [0,0,0,0], 0.12, 0.12, [-0.92,0,0.52], [-0.92,0,-0.52]),
        SMALL:    twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.88,0,0.16], [-0.88,0,-0.16]),
        NUM_1: fs([0,1.50,1.50,1.50], 0, [0.85,0.2]), NUM_2: fs([0,0,1.50,1.50], 0.20, [0.85,0.2]),
        NUM_3: fs([0,0,1.50,1.50], 0.20, [-0.1,0.85]), NUM_4: fs([0,0,0,0], 0.16, [0.95,0.15]), NUM_5: fs([0,0,0,0], 0.20, [-0.1,0.85]),

        // วิทยาศาสตร์
        SCIENCE: twoH([1.5,1.5,1.5,1.5], [1.5,1.5,1.5,1.5], 0, 0, [-1.05,0,0.38], [-0.92,0,-0.38]),
        ENERGY:  twoH([0.2,0.2,0.2,0.2], [0.2,0.2,0.2,0.2], 0.15, 0.15, [-0.95,0,0.44], [-0.95,0,-0.44]),
        LIGHT:   headH([0,0,0,0], [0.15,0.75], [0,0,0], 0.18),
        AIR:     twoH([0,0,0,0], [0,0,0,0], 0.1, 0.1, [-0.92,0,0.40], [-0.92,0,-0.40]),
        WORLD:   twoH([0.5,0.5,0.5,0.5], [0.5,0.5,0.5,0.5], 0, 0, [-0.92,0,0.28], [-0.92,0,-0.28]),
        SUN:     headH([0,1.45,1.45,1.45], [0.85,0.2]),
        PLANT:   twoH([0,0,0,0], [0.8,0.8,0.8,0.8], 0.18, 0, [-0.98,0,0.30], [-0.78,0,-0.30]),
        ANIMAL:  twoH([0.4,0.4,0.4,0.4], [0.4,0.4,0.4,0.4], 0.12, 0.12, [-0.84,0,0.26], [-0.84,0,-0.26]),
        CELL:    twoH([1.1,1.1,1.1,1.1], [1.1,1.1,1.1,1.1], 0, 0),
        ATOM:    twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-0.95,0,0.32], [-0.85,0,-0.32]),
        HOT:     mouthH([0.5,0.5,0.5,0.5], [0.3,0.6], [0.3,0,0], 0.14),
        COLD:    twoH([1.5,1.5,1.5,1.5], [1.5,1.5,1.5,1.5], 0, 0, [-0.82,0,0.22], [-0.82,0,-0.22]),

        // คอมพิวเตอร์ & เทคโนโลยี
        COMPUTER: twoH([0,0,0,0], [0,0,0,0], 0.08, 0.08, [-0.84,0,0.34], [-0.84,0,-0.34]),
        INTERNET: twoH([0.3,0.3,0.3,0.3], [0.3,0.3,0.3,0.3], 0.1, 0.1),
        CODE:     twoH([0,0,1.45,1.45], [0,0,1.45,1.45], 0.1, 0.1),
        DATA:     twoH([0.1,0.1,0.1,0.1], [0.1,0.1,0.1,0.1], 0.12, 0.12),
        APP:      fs([0,1.45,1.45,1.45], 0, [0.85,0.2], [0.3,0,0]),
        VIDEO:    twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.96,0,0.38], [-0.88,0,-0.38]),
        CLICK:    fs([0.85,1.5,1.5,1.5], 0, [0.85,0.2], [0.35,0,0]),

        // ภาษา & สังคม
        LANGUAGE:  twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-0.95,0,0.38], [-0.95,0,-0.38]),
        ENGLISH:   twoH([0.3,0.3,0.3,0.3], [0.3,0.3,0.3,0.3], 0, 0, [-0.82,0,0.24], [-0.82,0,-0.24]),
        THAI:      fs([0,1.45,1.45,1.45], 0, [0.85,0.2], [0,0,0.3]),
        SENTENCE:  twoH([1.1,1.1,1.1,1.1], [1.1,1.1,1.1,1.1], 0, 0, [-0.88,0,0.42], [-0.88,0,-0.42]),
        WORD:      fs([0,1.45,1.45,1.45], 0, [0.7,0.4]),
        TRANSLATE: twoH([0,0,1.45,1.45], [0,0,1.45,1.45], 0.1, 0.1),
        MEANING:   twoH([0,0,1.45,1.45], [0,0,0,0], 0.12, 0),
        HISTORY:   headH([0,0,1.45,1.45]),
        COUNTRY:   twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.86,0,0.30], [-0.86,0,-0.30]),
        CITY:      twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.96,0,0.26], [-0.96,0,-0.26]),
        LAW:       twoH([0,1.45,1.45,1.45], [0,0,0,0], 0, 0, [-0.94,0,0.32], [-0.78,0,-0.32]),
        CULTURE:   twoH([0,0,0,0], [0,0,0,0], 0.1, 0.1),

        // คำสั่งในห้องเรียน & คลิปสอน
        THINK:    headH([0,1.45,1.45,1.45], [0.85,0.2]),
        IDEA:     headH([1.5,1.5,1.5,0], [0.85,0.2]),
        REMEMBER: headH([1.5,1.5,1.5,1.5], [0.1,0.75]),
        FORGET:   headH([0,0,0,0], [0.2,0.5], [0,0,-0.2]),
        EXAMPLE:  fs([0,0,0,0], 0.1, [0.2,0.5]),
        PRACTICE: twoH([1.5,1.5,1.5,1.5], [0,1.45,1.45,1.45], 0, 0),
        TEST:     twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-1.02,0,0.34], [-1.02,0,-0.34]),
        SCORE:    twoH([0,0,1.45,1.45], [0,0,0,0], 0.15, 0),
        PASS:     twoH([1.5,1.5,1.5,1.5], [0,0,0,0], 0, 0, [-0.94,0,0.36], [-0.82,0,-0.30]),
        CORRECT:  twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0, [-0.95,0,0.26], [-0.85,0,-0.26]),
        WRONG:    mouthH([1.5,1.5,1.5,0], [0.0,0.9]),
        START:    twoH([0,1.45,1.45,1.45], [0,0,0,0], 0, 0),
        NEXT:     twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.96,0,0.38], [-0.84,0,-0.32]),
        BOARD:    twoH([0,0,0,0], [0,0,0,0], 0, 0, [-1.06,0,0.42], [-1.06,0,-0.42]),

        // ท่าพื้นฐาน
        IDLE: {{rS:[-0.68,0,0.34], rE:[-1.48,0,0], rW:[0.1,0,0], rF:[0.18,0.22,0.25,0.28], rSp:0.03, rT:[0.2,0.55], lS:[-0.68,0,-0.34], lE:[-1.48,0,0], lW:[0.1,0,0], lF:[0.18,0.22,0.25,0.28], lSp:0.03, lT:[0.2,0.55], h:[0,0,0]}},
        HELLO: {{rS:[-1.25,0,0.55], rE:[-1.85,0,0], rW:[0,0,0], rF:[0,0,0,0], rSp:0.04, rT:[0.15,0.60], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.03, lT:[0.2,0.55], h:[0.03,0,-0.04]}},
        THANK: mouthH([0,0,0,0], [0.15,0.45], [0.25,0,0]),
        LOVE:  twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.82,0,0.22], [-0.82,0,-0.22]),
        YES:   {{rS:[-0.85,0,0.42], rE:[-1.50,0,0], rW:[0.35,0,0], rF:[1.55,1.55,1.55,1.55], rSp:0, rT:[0.85,0.2], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.12,0,0]}},
        NO:    mouthH([0.35,0.35,1.45,1.45], [0.85,0.45], [0,0,0], 0.04),
        HELP:  twoH([1.55,1.55,1.55,1.55], [0,0,0,0], 0, 0, [-0.78,0,0.32], [-0.62,0,-0.32]),
        SORRY: {{rS:[-0.75,0,0.22], rE:[-1.78,0,0], rW:[0,0,0], rF:[1.55,1.55,1.55,1.55], rSp:0, rT:[0.8,0.2], lS:[-0.62,0,-0.28], lE:[-1.42,0,0], lW:[0.45,0,0], lF:[0,0,0,0], lSp:0, lT:[0.15,0.5], h:[0.14,0,0]}},
        STOP:  {{rS:[-0.85,0,0.26], rE:[-1.50,0,0], rW:[0,0,-0.45], rF:[0,0,0,0], rSp:0, rT:[0.15,0.5], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0,0,0]}},
        EAT:   mouthH([0.85,0.85,0.85,0.85], [0.7,0.4], [0.25,0,0]),
        DRINK: mouthH([0.75,0.75,0.75,0.75], [0.4,0.6], [-0.35,0,0]),
        STUDY: twoH([0.15,0.15,0.15,0.15], [0,0,0,0], 0.16, 0),
        TEACH: twoH([1.2,1.2,1.2,1.2], [1.2,1.2,1.2,1.2], 0, 0, [-1.12,0,0.38], [-1.12,0,-0.38]),
        BOOK:  twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.82,0,0.26], [-0.82,0,-0.26], [0.25,-0.25,0], [0.25,0.25,0]),
        WRITE: twoH([1.1,1.45,1.45,1.45], [0,0,0,0], 0, 0),
        UNDERSTAND: headH([0,1.5,1.5,1.5], [0.85,0.2]),
        IMPORTANT:  twoH([1.25,0,0,0], [1.25,0,0,0], 0.15, 0.15),
        SUMMARY:    twoH([0.95,0.95,0.95,0.95], [0.95,0.95,0.95,0.95], 0, 0),
        QUESTION:   twoH([0.15,0.15,0.15,0.15], [0.15,0.15,0.15,0.15], 0.1, 0.1, [-0.78,0,0.36], [-0.78,0,-0.36], [-0.15,0,0], [-0.15,0,0]),
        EXPLAIN:    twoH([0,0,0,0], [0.1,0.1,0.1,0.1], 0.08, 0.06, [-0.78,0,0.40], [-0.68,0,-0.40]),
        GO:         twoH([0,1.5,1.5,1.5], [0,1.5,1.5,1.5], 0, 0, [-1.08,0,0.34], [-1.08,0,-0.34]),
        COME:       twoH([0.45,1.5,1.5,1.5], [0.45,1.5,1.5,1.5], 0, 0, [-0.96,0,0.32], [-0.96,0,-0.32]),
        LISTEN:     headH([0.55,0.55,0.55,0.55], [0.4,0.6]),
        LOOK:       headH([0,0,1.5,1.5], [0.85,0.2], [0,0,0], 0.20),
        GIVE:       twoH([1.1,1.1,1.1,1.1], [1.1,1.1,1.1,1.1], 0, 0, [-0.96,0,0.32], [-0.96,0,-0.32]),
        WANT:       twoH([0.65,0.65,0.65,0.65], [0.65,0.65,0.65,0.65], 0.1, 0.1),
        HAPPY:      twoH([0,0,0,0], [0,0,0,0], 0.08, 0.08, [-0.92,0,0.36], [-0.92,0,-0.36]),
        GOOD:       fs([1.55,1.55,1.55,1.55], 0, [0.0,0.95]),
        SAD:        fs([1.55,1.55,1.55,1.55], 0, [0.8,0.2]),
        AFRAID:     twoH([0,0,0,0], [0,0,0,0], 0.18, 0.18, [-0.98,0,0.26], [-0.98,0,-0.26]),
        TALK:       mouthH([0.3,0.3,0.3,0.3], [0.4,0.5], [0,0,0], 0.05),
        BUSY:       {{rS:[-0.88,0,0.34], rE:[-1.60,0,0], rW:[0,0,0], rF:[0,0,0,0], rSp:0.02, rT:[0.15,0.5], lS:[-0.65,0,-0.32], lE:[-1.42,0,0], lW:[0.4,0,0], lF:[0,0,0,0], lSp:0, lT:[0.2,0.5], h:[0.03,0.05,-0.04]}},
        ATE:        mouthH([0.2,1.45,1.45,1.45], [0.0,0.9], [0,0,-0.3]),
        NOT_YET:    fs([1.45,1.45,1.45,0], 0, [0.0,0.9], [0.15,0,0.2]),
        FULL:       {{rS:[-0.95,0,0.28], rE:[-1.78,0,0], rW:[0.45,0,0], rF:[0,0,0,0], rSp:0, rT:[0.2,0.45], lS:[-0.62,0,-0.32], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[-0.05,0,0.06]}},
        DONE:       twoH([0,0,0,0], [0,0,0,0], 0.15, 0.15),
        TIME_NOW:   twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.68,0,0.32], [-0.68,0,-0.32]),
        TIME_YESTERDAY: headH([1.5,1.5,1.5,1.5], [0.0,0.95], [0,-0.35,0]),
        TIME_TOMORROW:  headH([1.5,1.5,1.5,1.5], [0.0,0.95], [-0.35,0,0]),
        EVERYONE:   twoH([0,1.5,1.5,1.5], [0,1.5,1.5,1.5], 0, 0, [-0.92,0,0.48], [-0.92,0,-0.48]),
        FRIEND:     twoH([0.9,1.5,1.5,1.5], [0.9,1.5,1.5,1.5], 0, 0),
        DAD:        headH([0,0,0,0], [0.0,0.95], [0,0,0], 0.18),
        MOM:        mouthH([0,0,0,0], [0.0,0.95], [0,0,0], 0.18),
        WHO:        mouthH([0.35,1.5,1.5,1.5], [0.0,0.9]),
        WHERE:      fs([0,1.5,1.5,1.5], 0, [0.85,0.2], [0,0,0.25]),
        HOW:        twoH([0.9,0.9,0.9,0.9], [0.9,0.9,0.9,0.9], 0, 0),
        WHEN:       twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0),
        NAME:       twoH([0,0,1.5,1.5], [0,0,1.5,1.5], 0, 0, [-0.92,0,0.34], [-0.86,0,-0.34], [0,0,1.15], [0,0,-1.15]),
        DANGER:     fs([1.55,1.55,1.55,1.55], 0, [0.8,0.2], [0,0,-0.25]),
        RUN_AWAY:   twoH([0,1.45,1.45,1.45], [0,0,0,0], 0, 0),
        WARN:       fs([0,0,1.45,1.45], 0.1, [0.85,0.2]),
        BE_CAREFUL: twoH([0,0,1.45,1.45], [0,0,1.45,1.45], 0.08, 0.08),
        SAFE:       twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.82,0,0.24], [-0.72,0,-0.24]),
        FOLLOW_ME:  fs([0,1.45,1.45,1.45], 0, [0.85,0.2]),
        NEW_TERM:   twoH([0,0,0,0], [0,0,0,0], 0.05, 0.05, [-0.90,0,0.48], [-0.90,0,-0.48]),
        UNIVERSITY: twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0),
        FRESHMAN:   twoH([1.5,1.5,1.5,1.5], [1.5,1.5,1.5,1.5], 0, 0),
        READY:      twoH([0,0,0,0], [0,0,0,0], 0.08, 0.08, [-0.86,0,0.42], [-0.86,0,-0.42]),
        ABOUT:      twoH([0,1.45,1.45,1.45], [0,1.45,1.45,1.45], 0, 0),
        OK:         fs([1.28,0,0,0], 0.16, [0.95,0.35], [0,0,-0.25]),
        HURT:       twoH([0,1.5,1.5,1.5], [0,1.5,1.5,1.5], 0, 0),
        HOME:       twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.98,0,0.24], [-0.98,0,-0.24], [0.2,0,0.45], [0.2,0,-0.45]),
        OPEN:       twoH([0,0,0,0], [0,0,0,0], 0.06, 0.06, [-0.88,0,0.48], [-0.88,0,-0.48]),
        CLOSE:      twoH([0,0,0,0], [0,0,0,0], 0, 0, [-0.88,0,0.20], [-0.88,0,-0.20]),
        WATER:      fs([0,0,0,1.45], 0.18, [0.85,0.2]),
        SLEEP:      twoH([0,0,0,0], [0,0,0,0], 0, 0, [-1.12,0,0.26], [-1.12,0,-0.26]),
        SMART:      headH([0,1.45,1.45,1.45], [0.0,0.9]),
        SICK:       headH([0,0,0,0], [0.15,0.45], [0.2,0,0]),
        GLAD:       twoH([1.55,1.55,1.55,1.55], [1.55,1.55,1.55,1.55], 0, 0),
        GOOD_LUCK:  fs([1.28,0,0,0], 0.16, [0.95,0.35], [0,0,-0.25]),
        PLEASE:     {{rS:[-0.82,0,0.22], rE:[-1.78,0,0], rW:[0,0,0], rF:[0,0,0,0], rSp:0, rT:[0.2,0.5], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.06,0,0]}},
        SEE_AGAIN:  headH([0,0,1.5,1.5], [0.85,0.2], [0,0,0], 0.20),
        LIKE:       {{rS:[-0.86,0,0.22], rE:[-1.76,0,0], rW:[0,0,0], rF:[0,0.95,0,0], rSp:0.12, rT:[0.85,0.35], lS:[-0.62,0,-0.34], lE:[-1.46,0,0], lW:[0,0,0], lF:[0.2,0.2,0.2,0.2], lSp:0.02, lT:[0.2,0.55], h:[0.04,0,0]}},
    }};

    let dr=false,px=0,py=0,ry=0,rx=0.05,paused=false,idx=0,se=0,clk=0,lt=performance.now();
    el.addEventListener('mousedown',e=>{{dr=true;px=e.clientX;py=e.clientY;}});
    window.addEventListener('mouseup',()=>dr=false);
    window.addEventListener('mousemove',e=>{{if(!dr)return;ry+=(e.clientX-px)*0.008;rx=Math.max(-0.25,Math.min(0.45,rx+(e.clientY-py)*0.006));px=e.clientX;py=e.clientY;}});
    el.addEventListener('touchstart',e=>{{if(e.touches.length===1){{dr=true;px=e.touches[0].clientX;py=e.touches[0].clientY;}}}}, {{passive:true}});
    window.addEventListener('touchend',()=>dr=false);
    window.addEventListener('touchmove',e=>{{if(!dr||e.touches.length!==1)return;ry+=(e.touches[0].clientX-px)*0.009;rx=Math.max(-0.25,Math.min(0.45,rx+(e.touches[0].clientY-py)*0.007));px=e.touches[0].clientX;py=e.touches[0].clientY;}}, {{passive:true}});

    function rc(){{ry=0;rx=0.05;}}
    function tp(){{paused=!paused;document.getElementById('pb').innerText=paused?'▶️ ต่อ':'⏸️ พัก';}}
    function rp(){{idx=0;se=0;paused=false;document.getElementById('pb').innerText='⏸️ พัก';}}
    const lerp=(a,b,t)=>a+(b-a)*t, lArr=(a,b,t)=>a.map((v,i)=>lerp(v,b[i],t));

    function apply(a, s, e, w, f, sp, th){{
        a.shd.rotation.set(s[0], s[1], s[2]);
        a.elb.rotation.set(e[0], e[1], e[2]);
        a.wr.rotation.set(w[0], w[1], w[2]);
        const sm = [-1.45, -0.45, 0.45, 1.45];
        for(let i = 0; i < 4; i++){{
            const curl = Math.max(0, Math.min(1.65, f[i]));
            a.fgs[i].b.rotation.x = curl * 0.92;
            a.fgs[i].b.rotation.z = a.s * sm[i] * sp;
            a.fgs[i].m.rotation.x = curl * 1.15;
            a.fgs[i].t.rotation.x = curl * 0.85;
        }}
        a.tb.rotation.set(th[0] * 0.72, -a.s * 0.36, -a.s * th[1]);
        a.tt.rotation.x = th[0] * 0.88;
    }}

    function anim(now){{
        requestAnimationFrame(anim);
        const dt = Math.min(0.05, (now - lt) / 1000);
        lt = now;
        let pose = P.IDLE;
        let it = null;
        let phase = 0;

        if(seq && seq.length){{
            it = seq[idx];
            pose = P[it.gesture] || P.EXPLAIN;
            document.getElementById('gp').innerText = 'ลำดับท่า: ' + it.gloss_chain;
            document.getElementById('st').innerText = it.sentence;
            const kind = it.active_gloss.startsWith("สะกด") ? "🔤 สะกดนิ้วมือ" : "🤟 ท่าคำศัพท์";
            document.getElementById('at').innerText = kind + ': ' + it.active_gloss + ' (' + (idx + 1) + '/' + seq.length + ')';
            if(!paused){{
                se += dt * spd;
                if(se >= it.duration){{ se = 0; idx = (idx + 1) % seq.length; }}
            }}
            phase = Math.min(1, se / Math.max(0.1, it.duration));
        }}

        if(!paused) clk += dt * spd;

        const inHold = (phase >= 0.18 && phase <= 0.78);
        const armT = Math.min(1, dt * (inHold ? 6.5 : 11.5));
        const fingerT = Math.min(1, dt * (inHold ? 10.0 : 16.5));
        const headT = Math.min(1, dt * 6.5);

        const breath = Math.sin(clk * 1.55) * 0.015;
        const swayY = Math.sin(clk * 0.95) * 0.028;

        let extraRW = 0, extraRE = 0, extraShdZ = 0, wristPulse = 0;
        if(it){{
            wristPulse = Math.sin(clk * 3.8) * 0.045;
            if(it.gesture === "HELLO" || it.gesture === "TALK"){{ extraRW = Math.sin(clk * 5.6) * 0.14; }}
            else if(it.gesture === "ME"){{ extraRE = -Math.abs(Math.sin(clk * 4.5)) * 0.10; }}
            else if(it.gesture === "SPICY"){{ extraRW = Math.sin(clk * 7.2) * 0.16; }}
            else if(it.gesture === "DELICIOUS" || it.gesture === "SWEET" || it.gesture === "SOUR"){{ extraRW = Math.sin(clk * 4.0) * 0.08; }}
            else if(it.gesture === "BUSY"){{ extraRW = Math.sin(clk * 5.0) * 0.11; }}
            else if(it.gesture === "ATE" || it.gesture === "NOT_YET"){{ extraRE = Math.sin(clk * 4.2) * 0.09; }}
            else if(it.gesture === "FULL"){{ extraRW = Math.sin(clk * 3.4) * 0.08; }}
            else if(it.emotion === "QUESTION"){{ extraShdZ = 0.055; }}
            else if(it.emotion === "HAPPY"){{ extraShdZ = Math.sin(clk * 2.4) * 0.025; }}
        }}

        const lBaseS = (pose.lS[0] > -0.45) ? [-0.62, pose.lS[1], -0.34] : pose.lS;
        const lBaseE = (pose.lS[0] > -0.45) ? [-1.46, pose.lE[1], pose.lE[2]] : pose.lE;

        const rS = lArr([rArm.shd.rotation.x, rArm.shd.rotation.y, rArm.shd.rotation.z], [pose.rS[0] + breath, pose.rS[1], pose.rS[2] + extraShdZ], armT);
        const rE = lArr([rArm.elb.rotation.x, rArm.elb.rotation.y, rArm.elb.rotation.z], [pose.rE[0] + extraRE + wristPulse * 0.5, pose.rE[1], pose.rE[2]], armT);
        const rW = lArr([rArm.wr.rotation.x,  rArm.wr.rotation.y,  rArm.wr.rotation.z],  [pose.rW[0] + wristPulse, pose.rW[1], pose.rW[2] + extraRW], armT);

        const lS = lArr([lArm.shd.rotation.x, lArm.shd.rotation.y, lArm.shd.rotation.z], [lBaseS[0] + breath * 0.9, lBaseS[1], lBaseS[2] - extraShdZ], armT);
        const lE = lArr([lArm.elb.rotation.x, lArm.elb.rotation.y, lArm.elb.rotation.z], [lBaseE[0] - wristPulse * 0.35, lBaseE[1], lBaseE[2]], armT);
        const lW = lArr([lArm.wr.rotation.x,  lArm.wr.rotation.y,  lArm.wr.rotation.z],  [pose.lW[0], pose.lW[1], pose.lW[2]], armT);

        apply(rArm, rS, rE, rW, lArr(rArm.fgs.map(f => f.b.rotation.x / 0.92), pose.rF, fingerT), pose.rSp, pose.rT);
        apply(lArm, lS, lE, lW, lArr(lArm.fgs.map(f => f.b.rotation.x / 0.92), pose.lF, fingerT), pose.lSp, pose.lT);

        let browY = 0.112, browRot = 0;
        let nodX = 0, shakeY = 0, tiltZ = 0, bodyTurn = 0;
        if(it){{
            if(it.emotion === "QUESTION"){{ browY = 0.134; browRot = -0.17; nodX = 0.07; tiltZ = 0.10; bodyTurn = 0.04; }}
            else if(it.emotion === "SHOCK"){{ browY = 0.142; browRot = 0.10; nodX = -0.06; }}
            else if(it.emotion === "DENY"){{ browY = 0.103; browRot = 0.18; shakeY = Math.sin(clk * 7.8) * 0.13; }}
            else if(it.emotion === "YES" || it.emotion === "EMPHASIS"){{ browY = 0.120; browRot = -0.05; nodX = Math.abs(Math.sin(clk * 5.8)) * 0.11; }}
            else if(it.emotion === "SAD"){{ browY = 0.104; browRot = 0.19; nodX = 0.09; }}
            else if(it.emotion === "HAPPY"){{ browY = 0.124; browRot = -0.07; nodX = -0.03; tiltZ = Math.sin(clk * 2.2) * 0.04; bodyTurn = Math.sin(clk * 1.4) * 0.03; }}
            else {{ bodyTurn = -0.03; }}
        }}
        lBr.position.y = lerp(lBr.position.y, browY, headT);
        rBr.position.y = lerp(rBr.position.y, browY, headT);
        lBr.rotation.z = lerp(lBr.rotation.z, browRot, headT);
        rBr.rotation.z = lerp(rBr.rotation.z, -browRot, headT);

        torso.position.y = 0.92 + breath * 0.4;
        torso.rotation.y = lerp(torso.rotation.y, swayY * 0.8 + bodyTurn, headT);
        hd.position.y = 1.94 + breath * 0.5;
        hd.rotation.x = lerp(hd.rotation.x, pose.h[0] + nodX + breath * 0.55, headT);
        hd.rotation.y = lerp(hd.rotation.y, pose.h[1] + swayY + shakeY + bodyTurn * 0.7, headT);
        hd.rotation.z = lerp(hd.rotation.z, pose.h[2] + tiltZ + (swayY * 0.45), headT);

        mth.scale.y = lerp(mth.scale.y, 0.44 + (paused ? 0 : Math.abs(Math.sin(clk * 4.6)) * 0.18), headT);
        av.rotation.y = ry + swayY * 0.4;
        av.rotation.x = rx;
        ren.render(scene, cam);
    }}
    anim(performance.now());
    </script></body></html>"""
    components.html(html, height=410)

# ------------------------------------------------------------------
# 4. หน้าเว็บหลัก (UI)
# ------------------------------------------------------------------
st.markdown('<div class="topbar"><h1>🤟 ED-PULSE — ล่ามภาษามือสากล 3D (International Sign)</h1><p>แปลเสียงพูด วิดีโอ YouTube หรือข้อความภาษาไทย เป็นท่าภาษามือที่เป็นธรรมชาติพร้อมระบบสะกดนิ้วมือ (ไทย/อังกฤษ)</p></div>', unsafe_allow_html=True)

if "segments" not in st.session_state:
    st.session_state.segments = [
        ("00:00 - 00:05", "สวัสดี ฉัน ชอบ เรียน วิทยาศาสตร์ และ คณิตศาสตร์"),
        ("00:05 - 00:10", "กิน อร่อย หวาน เปรี้ยว เผ็ด เค็ม จืด")
    ]
if "status_msg" not in st.session_state:
    st.session_state.status_msg = "พร้อมใช้งาน — เพิ่มคำศัพท์หลายรายวิชา + แยกตำแหน่งท่า (หน้า/ปาก/อก/ศีรษะ/2 มือ) ครบแล้วครับ"

col_l, col_r = st.columns([1.05, 1.15], gap="medium")
with col_l:
    st.markdown('<div class="panel-card"><div class="panel-title">📥 1. เลือกแหล่งข้อมูลเสียงหรือข้อความ</div>', unsafe_allow_html=True)
    t1, t2, t3, t4 = st.tabs(["✍️ พิมพ์ข้อความ", "📁 อัปโหลดไฟล์", "▶️ YouTube", "🎙️ อัดเสียงสด"])

    with t1:
        ut = st.text_area("พิมพ์ประโยคภาษาไทย หรือคำภาษาอังกฤษ", "วันนี้เราจะมาเรียนเรื่องสูตรคูณ", height=100)
        if st.button("🤟 แปลเป็นภาษามือสากล", use_container_width=True):
            lines = [s.strip() for s in sent_tokenize(ut) if s.strip()] or [ut.strip()]
            segs, ct = [], 0.0
            for ln in lines:
                d = max(3.0, len(ln) * 0.12)
                segs.append((f"{format_sec(ct)} - {format_sec(ct + d)}", ln))
                ct += d
            st.session_state.segments = segs
            st.session_state.status_msg = f"✅ แปลข้อความเรียบร้อย ({len(segs)} ประโยค)"
            st.rerun()

    with t2:
        if not has_ffmpeg():
            st.warning("⚠️ เครื่องนี้ยังไม่มี FFmpeg สำหรับแปลงไฟล์เสียง/วิดีโอ")
        up = st.file_uploader("รองรับ MP4, MOV, MKV, MP3, WAV, M4A, OGG", type=["mp4", "mov", "mkv", "mp3", "wav", "m4a", "ogg"])
        ms = st.selectbox("โมเดลถอดเสียง Whisper (คลิปยาวแนะนำ base, คลิปสั้นแนะนำ small)", ["base", "small"], index=0, key="up_model")
        if up and st.button("🚀 ถอดเสียงจากไฟล์และแปล", use_container_width=True):
            ext = os.path.splitext(up.name)[1] or ".mp4"
            tp = os.path.join(tempfile.gettempdir(), f"ed_up_{uuid.uuid4().hex}{ext}")
            pb = st.progress(0.05)
            try:
                with open(tp, "wb") as f:
                    f.write(up.getbuffer())
                st.session_state.segments = transcribe_full(tp, ms, pb)
                pb.empty()
                st.session_state.status_msg = f"✅ ถอดเสียงจาก '{up.name}' สำเร็จ"
                st.rerun()
            except Exception as e:
                pb.empty()
                st.error(f"เกิดข้อผิดพลาด: {e}")
            finally:
                if os.path.exists(tp):
                    try: os.remove(tp)
                    except Exception: pass

    with t3:
        yt = st.text_input("วางลิงก์ YouTube (รองรับ watch?v=, youtu.be, shorts)", placeholder="https://youtu.be/...")
        if yt.strip():
            vid = extract_youtube_id(yt.strip())
            if vid:
                st.video(f"https://www.youtube.com/watch?v={vid}")
        if st.button("🎬 ดึงคำบรรยาย / ถอดเสียง YouTube", use_container_width=True):
            if yt.strip():
                pb = st.progress(0.1)
                try:
                    segs, msg = process_youtube(yt.strip(), "base", pb)
                    pb.empty()
                    st.session_state.segments = segs
                    st.session_state.status_msg = f"✅ {msg}"
                    st.rerun()
                except Exception as e:
                    pb.empty()
                    st.warning(f"{e}")
                    st.info("💡 คุณยังกดเล่นวิดีโอด้านบนได้ปกติ และถ้าต้องการแปลคลิปนี้เป็นภาษามือ ให้ดาวน์โหลดเป็นไฟล์ .mp3/.mp4 แล้วอัปโหลดในแท็บ '📁 อัปโหลดไฟล์' แทนครับ")
            else:
                st.warning("กรุณาวางลิงก์ YouTube ก่อนครับ")

    with t4:
        if not has_ffmpeg():
            st.warning("⚠️ เครื่องนี้ยังไม่มี FFmpeg สำหรับประมวลผลเสียงไมโครโฟน")
        au = st.audio_input("กดไมโครโฟนเพื่อพูดภาษาไทย แล้วกดหยุด")
        if au and st.button("🗣️ แปลงเสียงพูดสดเป็นภาษามือ", use_container_width=True):
            mp = os.path.join(tempfile.gettempdir(), f"ed_mic_{uuid.uuid4().hex}.wav")
            pb = st.progress(0.05)
            try:
                with open(mp, "wb") as f:
                    f.write(au.getbuffer())
                st.session_state.segments = transcribe_full(mp, "base", pb)
                pb.empty()
                st.session_state.status_msg = "✅ แปลจากเสียงพูดสดสำเร็จ"
                st.rerun()
            except Exception as e:
                pb.empty()
                st.error(f"แปลงเสียงพูดสดไม่สำเร็จ: {e}")
            finally:
                if os.path.exists(mp):
                    try: os.remove(mp)
                    except Exception: pass

    st.markdown('</div>', unsafe_allow_html=True)

    ftxt = " ".join(t for _, t in st.session_state.segments)
    pts, kws = summarize_content(ftxt)
    st.markdown('<div class="panel-card"><div class="panel-title">📝 2. คำบรรยายและสรุปใจความสำคัญ</div>', unsafe_allow_html=True)
    st.caption(st.session_state.status_msg)
    st.markdown(f'<div class="transcript-box">{"".join(f"<div><span class=ts-pill>{ts}</span>{t}</div>" for ts, t in st.session_state.segments)}</div>', unsafe_allow_html=True)
    if pts:
        st.markdown("**📌 สรุปใจความสำคัญ:**")
        for p in pts:
            st.markdown(f'<div class="summary-item">• {p}</div>', unsafe_allow_html=True)
    if kws:
        st.markdown("**🔑 คำสำคัญ:** " + "".join(f'<span class="kw-tag">{k}</span>' for k in kws), unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_r:
    st.markdown('<div class="panel-card"><div class="panel-title">🤟 3. ล่ามภาษามือสากล 3D (International Sign)</div>', unsafe_allow_html=True)
    spd = st.slider("ความเร็วท่าภาษามือ", 0.5, 1.5, 0.95, 0.05)
    render_3d_avatar(build_sign_sequence(st.session_state.segments), speed_multiplier=spd)
    st.caption("💡 ใช้นิ้วสัมผัสหรือเมาส์ลากหมุนดูองศามือได้รอบด้าน หรือกด '⏸️ พัก' เพื่อหยุดดูรูปนิ้วแต่ละท่า")
    st.markdown('</div>', unsafe_allow_html=True)
