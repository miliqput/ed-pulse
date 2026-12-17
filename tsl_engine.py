import re
from pythainlp.tokenize import word_tokenize

# ==============================================================================
# 1. คลังคำศัพท์ภาษามือไทย (TSL Dictionary) + พิกัดท่าทาง (pose) สำหรับโมเดล Avatar
#    pose keys: left_arm, right_arm, left_hand, right_hand, motion, expr
# ==============================================================================
TSL_DICT = {
    # --- ทักทาย & สื่อสารพื้นฐาน ---
    "สวัสดี": {"gloss": "HELLO", "category": "greeting", "sign_hint": "ผู้ใหญ่=ไหว้ | เพื่อน=แตะหน้าผากแล้วหงายออก", "nms": "ยิ้ม", "pose": "greet"},
    "ขอบคุณ": {"gloss": "THANK_YOU", "category": "greeting", "sign_hint": "มือเดียววางกลางอกแล้วหงายออก", "nms": "ยิ้ม", "pose": "thank"},
    "ขอบคุณมาก": {"gloss": "THANK_YOU_VERY_MUCH", "category": "greeting", "sign_hint": "สองมือวางกลางอกแล้วหงายออก", "nms": "ยิ้มซาบซึ้ง", "pose": "thank_big"},
    "ขอโทษ": {"gloss": "SORRY", "category": "greeting", "sign_hint": "ถูวนหลังมือบนฝ่ามือซ้ายระดับอก", "nms": "หน้าเศร้า/รู้สึกผิด", "pose": "sorry"},
    "สบายดี": {"gloss": "FINE", "category": "greeting", "sign_hint": "สองมือปัดขึ้นจากอกแล้วชูนิ้วโป้ง", "nms": "ยิ้ม", "pose": "thumb_up"},
    "ใช่": {"gloss": "YES", "category": "greeting", "sign_hint": "กำมือพยักข้อมือลง 2-3 ครั้ง", "nms": "พยักหน้า", "pose": "nod"},
    "ไม่ใช่": {"gloss": "NO", "category": "greeting", "sign_hint": "สะบัดมือปฏิเสธ", "nms": "ส่ายหน้า", "pose": "negate"},
    "ไม่เป็นไร": {"gloss": "NEVER_MIND", "category": "greeting", "sign_hint": "สองมือชนปลายนิ้วไปมา 2-3 ครั้ง", "nms": "ยิ้ม", "pose": "wave_calm"},

    # --- แนะนำตัวเอง & ภาษามือ ---
    "ชื่อ": {"gloss": "NAME", "category": "intro", "sign_hint": "2 นิ้วไขว้แตะกันด้านหน้า", "nms": "ปกติ", "pose": "chest_center"},
    "นามสกุล": {"gloss": "SURNAME", "category": "intro", "sign_hint": "ท่าชื่อ + ปัดบริเวณอกขวา", "nms": "ปกติ", "pose": "chest_center"},
    "ภาษามือ": {"gloss": "SIGN_LANGUAGE", "category": "intro", "sign_hint": "สองมือหมุนปั้นสลับกันตรงกลาง", "nms": "ปกติ", "pose": "rotate_both"},
    "คนหูหนวก": {"gloss": "DEAF", "category": "intro", "sign_hint": "แตะหูแล้วมาแตะที่ปาก", "nms": "ปกติ", "pose": "touch_ear_mouth"},
    "คนได้ยิน": {"gloss": "HEARING", "category": "intro", "sign_hint": "ลากออกจากข้างปากแล้วชูโป้ง", "nms": "ปกติ", "pose": "touch_mouth"},

    # --- อาการป่วย & สุขภาพ ---
    "ไม่สบาย": {"gloss": "SICK", "category": "health", "sign_hint": "หลังมือแตะหน้าผากเหมือนวัดไข้", "nms": "หน้าไม่สบาย", "pose": "touch_forehead"},
    "ป่วย": {"gloss": "SICK", "category": "health", "sign_hint": "หลังมือแตะหน้าผากเหมือนวัดไข้", "nms": "หน้าไม่สบาย", "pose": "touch_forehead"},
    "น้ำมูก": {"gloss": "RUNNY_NOSE", "category": "health", "sign_hint": "ลูบระหว่างจมูกกับปาก", "nms": "หน้าไม่สบาย", "pose": "touch_nose"},
    "เจ็บคอ": {"gloss": "SORE_THROAT", "category": "health", "sign_hint": "ชี้คอ + นิ้วชี้ถูสีกัน", "nms": "หน้าเจ็บ", "pose": "touch_neck"},
    "ได้กลิ่น": {"gloss": "SMELL", "category": "health", "sign_hint": "แตะจมูกแล้วสูดหายใจ", "nms": "พยักหน้า", "pose": "touch_nose"},
    "ไม่ได้กลิ่น": {"gloss": "NO_SMELL", "category": "health", "sign_hint": "แตะจมูกแล้วสะบัดข้อมือ", "nms": "ส่ายหน้า", "pose": "touch_nose_neg"},
    "ได้รสชาติ": {"gloss": "TASTE", "category": "health", "sign_hint": "ชี้ปาก + ชูนิ้วโป้ง", "nms": "ยิ้ม", "pose": "touch_mouth"},
    "ไม่ได้รสชาติ": {"gloss": "TASTELESS", "category": "health", "sign_hint": "ชี้ปาก + สะบัดมือ", "nms": "ส่ายหน้า", "pose": "negate"},

    # --- เวลา & วันเดือนปี ---
    "เวลา": {"gloss": "TIME", "category": "time", "sign_hint": "แตะที่ข้อมือเหมือนนาฬิกา", "nms": "ปกติ", "pose": "wrist_tap"},
    "เช้า": {"gloss": "MORNING", "category": "time", "sign_hint": "แขนพาดขอบฟ้า + อีกแขนตั้งขึ้นเฉียง", "nms": "ปกติ", "pose": "time_forward"},
    "กลางวัน": {"gloss": "NOON", "category": "time", "sign_hint": "แขนตั้งตรงระดับสูง", "nms": "ปกติ", "pose": "raise_high"},
    "บ่าย": {"gloss": "AFTERNOON", "category": "time", "sign_hint": "ฝ่ามือเอียงลงซ้าย", "nms": "ปกติ", "pose": "time_forward"},
    "เย็น": {"gloss": "EVENING", "category": "time", "sign_hint": "พระอาทิตย์เริ่มลงต่ำ", "nms": "ปกติ", "pose": "time_forward"},
    "กลางคืน": {"gloss": "NIGHT", "category": "time", "sign_hint": "ฝ่ามือปิดบริเวณตา", "nms": "ปกติ", "pose": "touch_forehead"},
    "วันนี้": {"gloss": "TODAY", "category": "time", "sign_hint": "สองมือหงายขยับขึ้นลงตรงหน้า", "nms": "ปกติ", "pose": "time_now"},
    "ตอนนี้": {"gloss": "NOW", "category": "time", "sign_hint": "สองมือหงายขยับขึ้นลงตรงหน้า", "nms": "ปกติ", "pose": "time_now"},
    "พรุ่งนี้": {"gloss": "TOMORROW", "category": "time", "sign_hint": "ฝ่ามือข้างหู ปัดไปด้านหน้า", "nms": "ปกติ", "pose": "time_forward"},
    "เมื่อวาน": {"gloss": "YESTERDAY", "category": "time", "sign_hint": "ฝ่ามือข้างหู ปัดไปด้านหลัง", "nms": "ปกติ", "pose": "time_back"},
    "วันจันทร์": {"gloss": "MONDAY", "category": "time", "sign_hint": "ชูนิ้วก้อยตวัดเข้าหาตัว (J)", "nms": "ปกติ", "pose": "chest_right"},
    "วันอังคาร": {"gloss": "TUESDAY", "category": "time", "sign_hint": "ท่าอักษร อ (A)", "nms": "ปกติ", "pose": "chest_right"},
    "วันพุธ": {"gloss": "WEDNESDAY", "category": "time", "sign_hint": "ท่าอักษร พ (P)", "nms": "ปกติ", "pose": "chest_right"},
    "วันพฤหัสบดี": {"gloss": "THURSDAY", "category": "time", "sign_hint": "ท่าวันพุธวางชิดอีกมือ", "nms": "ปกติ", "pose": "chest_center"},
    "วันศุกร์": {"gloss": "FRIDAY", "category": "time", "sign_hint": "ท่าอักษร ศ (S1)", "nms": "ปกติ", "pose": "chest_right"},
    "วันเสาร์": {"gloss": "SATURDAY", "category": "time", "sign_hint": "นิ้วชี้แตะข้างคิ้วแล้วงอ", "nms": "ปกติ", "pose": "touch_forehead"},
    "วันอาทิตย์": {"gloss": "SUNDAY", "category": "time", "sign_hint": "นิ้วชี้แตะข้างปากแล้วงอ", "nms": "ปกติ", "pose": "touch_mouth"},

    # --- คำถาม ---
    "อะไร": {"gloss": "WHAT", "category": "question", "sign_hint": "นิ้วโป้ง+กลางสะบัดด้านหน้า", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},
    "ใคร": {"gloss": "WHO", "category": "question", "sign_hint": "นิ้วชี้วนรอบใบหน้า", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},
    "ทำไม": {"gloss": "WHY", "category": "question", "sign_hint": "แตะหัวแล้วลงมาเป็นตัว Y", "nms": "เลิกคิ้ว/สงสัย", "pose": "touch_forehead"},
    "ที่ไหน": {"gloss": "WHERE", "category": "question", "sign_hint": "นิ้วชี้ส่ายซ้ายขวา", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},
    "เท่าไหร่": {"gloss": "HOW_MUCH", "category": "question", "sign_hint": "รูดนิ้วโป้งไล่จากก้อยไปชี้", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},
    "อย่างไร": {"gloss": "HOW", "category": "question", "sign_hint": "กำปั้นชนกันแล้วพลิกออก", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},
    "เมื่อไหร่": {"gloss": "WHEN", "category": "question", "sign_hint": "ชี้หมุนเวลา + ทำหน้าสงสัย", "nms": "เลิกคิ้ว/สงสัย", "pose": "question"},

    # --- บุคคล & สรรพนาม ---
    "ฉัน": {"gloss": "I", "category": "pronoun", "sign_hint": "ชี้ที่หน้าอกตัวเอง", "nms": "ปกติ", "pose": "point_self"},
    "ผม": {"gloss": "I", "category": "pronoun", "sign_hint": "ชี้ที่หน้าอกตัวเอง", "nms": "ปกติ", "pose": "point_self"},
    "เรา": {"gloss": "WE", "category": "pronoun", "sign_hint": "กวาดมือเป็นวงรวมตัวเอง", "nms": "ปกติ", "pose": "point_self"},
    "คุณ": {"gloss": "YOU", "category": "pronoun", "sign_hint": "ชี้ไปด้านหน้า (คู่สนทนา)", "nms": "ปกติ", "pose": "point_front"},
    "เธอ": {"gloss": "YOU", "category": "pronoun", "sign_hint": "ชี้ไปด้านหน้า (คู่สนทนา)", "nms": "ปกติ", "pose": "point_front"},
    "เขา": {"gloss": "HE_SHE", "category": "pronoun", "sign_hint": "ชี้ไปด้านข้าง", "nms": "ปกติ", "pose": "point_side"},
    "พ่อ": {"gloss": "FATHER", "category": "person", "sign_hint": "นิ้วโป้งแตะข้างหน้าผาก", "nms": "ปกติ", "pose": "touch_forehead"},
    "แม่": {"gloss": "MOTHER", "category": "person", "sign_hint": "นิ้วโป้งแตะข้างแก้ม/คาง", "nms": "ปกติ", "pose": "touch_mouth"},
    "ครู": {"gloss": "TEACHER", "category": "role", "sign_hint": "สองฝ่ามือตั้งระดับศีรษะขยับลงหน้า", "nms": "ปกติ", "pose": "raise_high"},
    "อาจารย์": {"gloss": "TEACHER", "category": "role", "sign_hint": "สองฝ่ามือตั้งระดับศีรษะขยับลงหน้า", "nms": "ปกติ", "pose": "raise_high"},
    "นักเรียน": {"gloss": "STUDENT", "category": "role", "sign_hint": "ท่าเปิดสมุด + ท่าคน", "nms": "ปกติ", "pose": "chest_center"},

    # --- ความรู้สึก & อารมณ์ ---
    "เข้าใจ": {"gloss": "UNDERSTAND", "category": "feeling", "sign_hint": "นิ้วชี้ดีดขึ้นข้างศีรษะ", "nms": "พยักหน้า", "pose": "touch_forehead"},
    "ชอบ": {"gloss": "LIKE", "category": "feeling", "sign_hint": "ดึงนิ้วออกจากกลางอก", "nms": "ยิ้ม", "pose": "heart"},
    "ไม่ชอบ": {"gloss": "DISLIKE", "category": "feeling", "sign_hint": "ท่าชอบแล้วปัดทิ้ง", "nms": "ส่ายหน้า", "pose": "negate"},
    "รัก": {"gloss": "LOVE", "category": "feeling", "sign_hint": "สองมือไขว้กอดกลางอก", "nms": "ยิ้มอบอุ่น", "pose": "heart"},
    "คิดถึง": {"gloss": "MISS", "category": "feeling", "sign_hint": "แตะระหว่างศีรษะกับหัวใจ", "nms": "ซึ้ง", "pose": "heart"},
    "เหงา": {"gloss": "LONELY", "category": "feeling", "sign_hint": "นิ้วชี้ลากลงข้างแก้ม", "nms": "หน้าเศร้า", "pose": "touch_mouth"},
    "เสียใจ": {"gloss": "SAD", "category": "feeling", "sign_hint": "สองมือลูบลงหน้าอก", "nms": "หน้าเศร้า", "pose": "sorry"},
    "มีความสุข": {"gloss": "HAPPY", "category": "feeling", "sign_hint": "ฝ่ามือลูบขึ้นที่อก", "nms": "ยิ้มกว้าง", "pose": "happy"},
    "ดีใจ": {"gloss": "GLAD", "category": "feeling", "sign_hint": "ชูสองมือขึ้นด้วยรอยยิ้ม", "nms": "ยิ้มกว้าง", "pose": "happy"},
    "หิว": {"gloss": "HUNGRY", "category": "feeling", "sign_hint": "มือตัว C ลากลงหน้าอกถึงท้อง", "nms": "หน้าเศร้า", "pose": "chest_center"},

    # --- สี ---
    "สีขาว": {"gloss": "WHITE", "category": "color", "sign_hint": "นิ้วชี้ปัดลงที่ไหล่", "nms": "ปกติ", "pose": "touch_shoulder"},
    "สีแดง": {"gloss": "RED", "category": "color", "sign_hint": "แตะใต้จมูก/ปาก", "nms": "ปกติ", "pose": "touch_mouth"},
    "สีดำ": {"gloss": "BLACK", "category": "color", "sign_hint": "นิ้วชี้ปัดที่คิ้ว", "nms": "ปกติ", "pose": "touch_forehead"},
    "สีเหลือง": {"gloss": "YELLOW", "category": "color", "sign_hint": "ตัว L สั่นข้อมือ", "nms": "ปกติ", "pose": "chest_right"},
    "สีฟ้า": {"gloss": "LIGHT_BLUE", "category": "color", "sign_hint": "ตัว F สั่นข้อมือ", "nms": "ปกติ", "pose": "chest_right"},
    "สีเขียว": {"gloss": "GREEN", "category": "color", "sign_hint": "ตัว K1 สั่นข้อมือ", "nms": "ปกติ", "pose": "chest_right"},
    "สีชมพู": {"gloss": "PINK", "category": "color", "sign_hint": "ตัว CH สั่นข้อมือ", "nms": "ปกติ", "pose": "chest_right"},

    # --- รสชาติ & อาหาร ---
    "หวาน": {"gloss": "SWEET", "category": "taste", "sign_hint": "2 นิ้ววาดข้างปาก", "nms": "ยิ้ม", "pose": "touch_mouth"},
    "เปรี้ยว": {"gloss": "SOUR", "category": "taste", "sign_hint": "นิ้วชี้บิดข้างแก้ม", "nms": "หน้าเปรี้ยว", "pose": "touch_mouth"},
    "ขม": {"gloss": "BITTER", "category": "taste", "sign_hint": "ชี้ปาก+หน้าขม", "nms": "หน้าเศร้า", "pose": "touch_mouth"},
    "เค็ม": {"gloss": "SALTY", "category": "taste", "sign_hint": "แตะปากด้วยโป้ง+ชี้", "nms": "ปกติ", "pose": "touch_mouth"},
    "เผ็ด": {"gloss": "SPICY", "category": "taste", "sign_hint": "พัดมือหน้าปาก", "nms": "หน้าร้อน", "pose": "touch_mouth"},
    "อร่อย": {"gloss": "DELICIOUS", "category": "taste", "sign_hint": "ลากจากปากแล้วปัดชูนิ้วโป้ง", "nms": "ยิ้ม", "pose": "thumb_up"},
    "ไม่อร่อย": {"gloss": "NOT_DELICIOUS", "category": "taste", "sign_hint": "ลากจากปากแล้วปัดชูก้อย", "nms": "ส่ายหน้า", "pose": "negate"},

    # --- สถานที่ & การซื้อขาย ---
    "บ้าน": {"gloss": "HOME", "category": "place", "sign_hint": "สองมือทำหลังคา", "nms": "ปกติ", "pose": "roof"},
    "โรงเรียน": {"gloss": "SCHOOL", "category": "place", "sign_hint": "ปรบมือ 2 ครั้ง", "nms": "ปกติ", "pose": "chest_center"},
    "โรงพยาบาล": {"gloss": "HOSPITAL", "category": "place", "sign_hint": "ทำเครื่องหมายกากบาทที่ต้นแขน", "nms": "ปกติ", "pose": "touch_shoulder"},
    "ซื้อ": {"gloss": "BUY", "category": "commerce", "sign_hint": "วางบนมือแล้วหยิบออก", "nms": "ปกติ", "pose": "chest_center"},
    "ขาย": {"gloss": "SELL", "category": "commerce", "sign_hint": "ชูนิ้วยื่นสลับไปหน้า", "nms": "ปกติ", "pose": "point_front"},
    "ให้": {"gloss": "GIVE", "category": "verb_dir", "sign_hint": "ยื่นมือจากผู้ให้ไปผู้รับ", "nms": "ปกติ", "pose": "point_front"},

    # --- ปฏิเสธ ---
    "ไม่": {"gloss": "NOT", "category": "negation", "sign_hint": "สะบัดมือปฏิเสธ", "nms": "ส่ายหน้า", "pose": "negate"},
    "ไม่ได้": {"gloss": "CANNOT", "category": "negation", "sign_hint": "สะบัดมือ/ชี้ลง", "nms": "ส่ายหน้า", "pose": "negate"},
    "ไม่มี": {"gloss": "NONE", "category": "negation", "sign_hint": "สะบัดสองมือว่างเปล่า", "nms": "ส่ายหน้า", "pose": "negate"},
}

FINGERSPELL_MAP = {
    "ก": "K", "ข": "K1", "ค": "K2", "ฆ": "K3", "ง": "NG",
    "จ": "J", "ฉ": "CH", "ช": "CH1", "ซ": "S3", "ฌ": "CH2", "ญ": "Y1",
    "ฎ": "D1", "ฏ": "T5", "ฐ": "T2", "ฑ": "T4", "ฒ": "T3", "ณ": "N1",
    "ด": "D", "ต": "T", "ถ": "T1", "ท": "TH", "ธ": "TH1", "น": "N",
    "บ": "B", "ป": "P1", "ผ": "P2", "ฝ": "F1", "พ": "P", "ฟ": "F", "ภ": "P3", "ม": "M",
    "ย": "Y", "ร": "R", "ล": "L", "ว": "W",
    "ศ": "S1", "ษ": "S2", "ส": "S", "ห": "H", "ฬ": "L1", "อ": "O", "ฮ": "H1",
    "ะ": "ข้อบนนิ้วชี้", "า": "ข้อล่างนิ้วชี้", "ั": "กลางฝ่ามือ", "ำ": "ปลายนิ้วโป้ง",
    "ิ": "งอ4นิ้ว", "ี": "งอ4นิ้ว+ชูชี้", "ึ": "งอ4นิ้ว+โป้งออก", "ื": "งอ4นิ้ว+ชูชี้กลาง",
    "ุ": "ข้อบนนิ้วกลาง", "ู": "ข้อล่างนิ้วกลาง", "เ": "ข้อบนนิ้วนาง", "แ": "ข้อล่างนิ้วนาง",
    "โ": "รูปตัวO", "ใ": "O+ก้อยม้วน", "ไ": "O+ชี้ตรง",
    "่": "สะบัดนิ้วชี้", "้": "สะบัดนิ้วกลาง", "๊": "สะบัดนิ้วนาง", "๋": "สะบัดนิ้วก้อย",
    "็": "ข้อล่างนิ้วโป้ง", "์": "แตะก้อยปัดขึ้น", "ๆ": "สะบัดนิ้วโป้ง"
}

STOPWORDS = {
    "ครับ", "ค่ะ", "คะ", "นะ", "นะคะ", "นะครับ", "เลย", "ก็", "ที่", "ซึ่ง",
    "อัน", "ว่า", "การ", "ความ", "แล้ว", "อยู่", "เป็น", "จะ", "และ", "หรือ",
    "จัง", "มาก", "ๆ", "เถอะ", "สิ", "ล่ะ", "น่ะ", "ของ", "กับ", "ใน"
}

TIME_WORDS = {w for w, v in TSL_DICT.items() if v["category"] == "time"}
QUESTION_WORDS = {w for w, v in TSL_DICT.items() if v["category"] == "question"} | {"ไหม", "มั้ย", "หรือยัง", "รึเปล่า"}
NEGATION_WORDS = {w for w, v in TSL_DICT.items() if v["category"] == "negation"}

def convert_thai_to_tsl_gloss(text: str) -> dict:
    clean_text = re.sub(r"[^\u0E00-\u0E7Fa-zA-Z0-9\s]", "", text).strip()
    tokens = [t.strip() for t in word_tokenize(clean_text, keep_whitespace=False) if t.strip()]

    time_part, core_part, neg_part, q_part = [], [], [], []
    nms_flags = set()

    for tok in tokens:
        if tok in {"ไหม", "มั้ย", "รึเปล่า", "หรือยัง"}:
            nms_flags.add("เลิกคิ้วขึ้น (ประโยคคำถาม)")
            continue
        if tok in STOPWORDS and tok not in {"ให้"}:
            continue

        if tok in TIME_WORDS:
            time_part.append(tok)
        elif tok in QUESTION_WORDS:
            q_part.append(tok)
            nms_flags.add("เลิกคิ้ว/ทำหน้าสงสัย")
        elif tok in NEGATION_WORDS:
            neg_part.append(tok)
            nms_flags.add("ส่ายหน้า (ปฏิเสธ)")
        else:
            core_part.append(tok)

    ordered_tokens = time_part + core_part + neg_part + q_part

    result_steps = []
    for tok in ordered_tokens:
        if tok in TSL_DICT:
            info = TSL_DICT[tok]
            result_steps.append({
                "word": tok,
                "mode": "SIGN",
                "gloss": info["gloss"],
                "hint": info["sign_hint"],
                "nms": info["nms"],
                "pose": info["pose"]
            })
        else:
            spell = [FINGERSPELL_MAP.get(ch, ch) for ch in tok if ch in FINGERSPELL_MAP or ch.isalnum()]
            result_steps.append({
                "word": tok,
                "mode": "FINGERSPELL",
                "gloss": "-".join(spell) if spell else tok,
                "hint": f"สะกดนิ้วมือ: {' → '.join(spell)}",
                "nms": "ปกติ",
                "pose": "fingerspell"
            })

    return {
        "original": text,
        "gloss_sequence": " + ".join([f"[{s['word']}]" for s in result_steps]),
        "nms": ", ".join(nms_flags) if nms_flags else "ปกติ",
        "steps": result_steps
    }
