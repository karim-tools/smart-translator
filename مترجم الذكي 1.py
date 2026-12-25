# -*- coding: utf-8 -*-
# ==============================================================================
#  تطبيق المترجم الذكي (Smart Translator)
#  (واجهة عصرية + معاني متعددة + صوت جاهز + نطق عربي + مايك + صور + شاشة افتتاحية)
# ==============================================================================
# أبرز المميزات:
#   1) شاشة افتتاحية أنيقة وصامتة (بدون موسيقى أو أغاني):
#      - تعرض شخصية الذكاء الاصطناعي المضيئة (welcome_intro.gif أو welcome_intro.mp4)
#        مقصوصة ونظيفة بدون أي نوافذ أو نصوص زيادة.
#      - تعمل مباشرة عبر Tkinter بدون الحاجة لمكتبات فيديو خارجية عند وضع welcome_intro.gif
#        بجانب البرنامج (ويمكن تشغيل welcome_intro.mp4 تلقائياً لو cv2 + pillow متوفرين).
#      - يظهر أسفلها كلمة  Welcome  بتنسيق أنيق ومتوهّج مع دخول تلقائي.
#   2) عرض كل المعاني والخيارات المتعددة للكلمة (Multiple Meanings):
#      - لما تكتب مثلاً "غالباً" بتظهرلك كل الترجمات المحتملة تحت بعض
#        (Often, Usually, Mostly, Probably, Frequently...) مع نوع الكلمة بالعربي.
#      - دوس على أي معنى منهم يتحدد فوراً كترجمة رئيسية + يتحدّث النطق العربي والصوت!
#   3) زرار سماعة صوتية حقيقي (🔊) جنب الترجمة وجنب الكلمة الأصلية + زر "بطيء".
#   4) وضع المبتدئين (النطق بالعربي): يظهر تحت أي كلمة أجنبية (مثلاً Hello -> هالو).
#   5) ميزة الميكروفون (🎤): تكلم عربي أو إنجليزي والبرنامج يحدد اللغة ويترجم تلقائي.
#   6) ميزة ترجمة الصور (📷): اختر أي صورة يستخرج النص منها ويترجمه.
#
# التثبيت الأساسي:              pip install deep-translator
# التثبيت للمايكروفون:          pip install SpeechRecognition pyaudio
# (اختياري للفيديو والصور):     pip install pillow opencv-python
# التشغيل (بدون شاشة سوداء):     pythonw "برنامج مترجم.py"
# ==============================================================================

import base64
import ctypes
import hashlib
import json
import math
import mimetypes
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
from tkinter import filedialog, ttk

from deep_translator import GoogleTranslator

# ------------------------------------------------------------------------------
# أولاً: الألوان والإعدادات العامة (Modern Slate Dark Theme)
# ------------------------------------------------------------------------------
THEME = {
    "bg":          "#0F172A",   # خلفية النافذة الرئيسية (كحلي داكن أنيق)
    "card":        "#1E293B",   # خلفية البطاقات الداخلية
    "card_hover":  "#273449",   # لون البطاقة عند مرور الماوس
    "input_bg":    "#0B1220",   # خلفية خانة الكتابة
    "border":      "#334155",   # لون الحدود والفواصل
    "text":        "#F8FAFC",   # النص الأساسي (أبيض ناصع)
    "muted":       "#94A3B8",   # النص الثانوي (رمادي مزرق)
    "accent":      "#38BDF8",   # اللون الأساسي المميز (سماوي)
    "accent_dark": "#0284C7",   # سماوي أغمق عند التمرير
    "green":       "#10B981",   # زر الترجمة / حالة جاهز
    "green_dark":  "#059669",
    "amber_bg":    "#2A2112",   # خلفية صندوق النطق بالعربي للمبتدئين
    "amber_bd":    "#784E16",   # إطار صندوق النطق
    "amber_fg":    "#FCD34D",   # نص النطق بالعربي (ذهبي واضح)
    "red":         "#EF4444",   # زر الإغلاق / حالة خطأ / تسجيل مايك
    "red_dark":    "#DC2626",
    "purple":      "#A855F7",   # بنفسجي متوهّج متناسق مع الشعار
    "purple_dark": "#7C3AED",
    "chip_bg":     "#162033",   # خلفية شرائح المعاني البديلة
    "chip_active": "#1D4ED8",   # خلفية المعنى المختار
    "btn_off":     "#334155",
}

FONT_FAMILY = "Segoe UI" if os.name == "nt" else "Arial"
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")

# قاموس اللغات: (كود جوجل، كود MyMemory، اسم مختصر للشارة، كود التعرف الصوتي، كود OCR)
LANGS = {
    "الإنجليزية": ("en", "en-GB", "إنجليزي", "en-US", "eng"),
    "الفرنسية":   ("fr", "fr-FR", "فرنسي",   "fr-FR", "fre"),
    "الألمانية":  ("de", "de-DE", "ألماني",  "de-DE", "ger"),
    "الإسبانية":  ("es", "es-ES", "إسباني",  "es-ES", "spa"),
    "التركية":    ("tr", "tr-TR", "تركي",    "tr-TR", "tur"),
    "الإيطالية":  ("it", "it-IT", "إيطالي",  "it-IT", "ita"),
}
AR = ("ar", "ar-SA", "عربي", "ar-EG", "ara")

# ترجمة أسماء أنواع الكلمات (Part of Speech) للعربي
POS_AR = {
    "noun": "اسم",
    "verb": "فعل",
    "adjective": "صفة",
    "adverb": "ظرف",
    "pronoun": "ضمير",
    "preposition": "حرف جر",
    "conjunction": "رابط",
    "interjection": "تعجب",
    "phrase": "عبارة",
    "abbreviation": "اختصار",
    "numeral": "عدد",
    "particle": "أداة",
    "article": "أداة تعريف",
}

TTS_CACHE_DIR = os.path.join(tempfile.gettempdir(), "smart_translator_tts")
os.makedirs(TTS_CACHE_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# ثانياً: التشغيل التلقائي مع ويندوز (Startup)
# ------------------------------------------------------------------------------
def add_to_startup():
    if os.name != "nt":
        return
    try:
        startup = os.path.join(
            os.environ["APPDATA"],
            r"Microsoft\Windows\Start Menu\Programs\Startup"
        )
        bat = os.path.join(startup, "translator_popup.bat")
        if not os.path.exists(bat):
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            with open(bat, "w", encoding="utf-8") as f:
                f.write(
                    f'@echo off\nchcp 65001 >nul\n'
                    f'start "" "{pythonw}" "{os.path.abspath(__file__)}"\n'
                )
    except Exception:
        pass


add_to_startup()


# ------------------------------------------------------------------------------
# ثالثاً: محرّك النطق بالعربي للمبتدئين (Arabic Phonetic Guide)
# ------------------------------------------------------------------------------
PHONETIC_DICT = {
    "hello": "هالو", "hi": "هاي", "hey": "هاي", "welcome": "ويلكم",
    "goodbye": "جود باي", "bye": "باي", "good morning": "جود مورنينج",
    "good afternoon": "جود آفترنون", "good evening": "جود إيفنينج",
    "good night": "جود نايت", "how are you": "هاو آر يو", "fine": "فاين",
    "thank you": "ثانك يو", "thanks": "ثانكس", "please": "بليز",
    "sorry": "سوري", "excuse me": "إكسكيوز مي", "yes": "ييس", "no": "نو",
    "okay": "أوكيه", "ok": "أوكيه", "great": "جريت", "nice": "نايس",
    "good": "جود", "bad": "باد", "what": "وات", "who": "هو", "where": "وير",
    "when": "وين", "why": "واي", "how": "هاو", "which": "ويتش",
    "often": "أوفن", "usually": "يوجوالي", "mostly": "موستلي",
    "probably": "بروببلي", "generally": "جينيرالي", "frequently": "فريكوينتلي",
    "largely": "لارجلي", "mostly": "موستلي", "almost": "أولموست",
    "likely": "لايكلي", "possibly": "بوسيبلي", "perhaps": "بيرهابس",
    "i": "آي", "you": "يو", "he": "هي", "she": "شي", "it": "إت",
    "we": "وي", "they": "ذي", "my": "ماي", "your": "يور", "his": "هيز",
    "her": "هير", "our": "آور", "their": "ذير", "this": "ذيس", "that": "ذات",
    "is": "إز", "are": "آر", "am": "آم", "was": "واز", "were": "وير",
    "be": "بي", "have": "هاف", "has": "هاز", "had": "هاد", "do": "دو",
    "does": "داز", "did": "ديد", "can": "كان", "could": "كود", "will": "ويل",
    "would": "وود", "should": "شود", "want": "وانت", "need": "نيد",
    "like": "لايك", "love": "لاف", "know": "نو", "think": "ثينك", "see": "سي",
    "look": "لوك", "go": "جو", "come": "كام", "get": "جيت", "give": "جيف",
    "take": "تيك", "make": "ميك", "eat": "إيت", "drink": "درينك", "sleep": "سليب",
    "read": "ريد", "write": "رايت", "speak": "سبيك", "listen": "ليسن",
    "learn": "ليرن", "work": "وورك", "play": "بلاي", "help": "هيلب",
    "open": "أوبن", "close": "كلوز", "start": "ستارت", "stop": "ستوب",
    "wait": "ويت", "buy": "باي", "pay": "باي", "call": "كول",
    "understand": "أندرستاند", "don't": "دونت", "i'm": "آيم",
    "you're": "يور", "it's": "إتس", "name": "نيم", "friend": "فريند",
    "family": "فاميلي", "mother": "ماذر", "father": "فاذر", "brother": "براذر",
    "sister": "سيستر", "child": "تشايلد", "people": "بيبل", "man": "مان",
    "woman": "وومان", "water": "ووتر", "food": "فود", "bread": "بريد",
    "coffee": "كوفي", "tea": "تي", "house": "هاوس", "home": "هوم",
    "room": "روم", "door": "دور", "school": "سكول", "book": "بوك",
    "pen": "بين", "phone": "فون", "computer": "كمبيوتر", "internet": "إنترنت",
    "money": "ماني", "price": "برايس", "time": "تايم", "day": "داي",
    "night": "نايت", "today": "توداي", "tomorrow": "تومورو",
    "yesterday": "يسترداي", "morning": "مورنينج", "week": "ويك",
    "month": "مانث", "year": "يير", "hour": "آور", "minute": "مينت",
    "car": "كار", "street": "ستريت", "city": "سيتي", "country": "كانتري",
    "world": "وورلد", "life": "لايف", "heart": "هارت", "happy": "هابي",
    "sad": "ساد", "big": "بيج", "small": "سمول", "new": "نيو", "old": "أولد",
    "hot": "هوت", "cold": "كولد", "beautiful": "بيوتيفول", "easy": "إيزي",
    "hard": "هارد", "fast": "فاست", "slow": "سلو", "right": "رايت",
    "left": "ليفت", "wrong": "رونج", "true": "ترو", "false": "فولس",
    "very": "فيري", "much": "ماتش", "many": "ميني", "more": "مور",
    "less": "ليس", "all": "أول", "some": "سام", "here": "هير", "there": "ذير",
    "now": "ناو", "later": "ليتر", "always": "أولويز", "never": "نيفر",
    "maybe": "ميبي", "because": "بيكوز", "and": "آند", "or": "أور",
    "but": "بات", "with": "ويذ", "without": "ويذاوت", "from": "فروم",
    "to": "تو", "in": "إن", "on": "أون", "at": "آت", "for": "فور",
    "of": "أوف", "about": "أباوت", "the": "ذا", "a": "آ", "an": "آن",
    "one": "وان", "two": "تو", "three": "ثري", "four": "فور", "five": "فايف",
    "six": "سيكس", "seven": "سيفن", "eight": "إيت", "nine": "ناين", "ten": "تين",
    "english": "إنجليش", "arabic": "أرابيك",
    "bonjour": "بونجور", "merci": "ميرسي", "bonsoir": "بونسوار",
    "salut": "سالو", "oui": "وي", "non": "نون", "hallo": "هالو",
    "danke": "دانكه", "bitte": "بيته", "hola": "أولا", "gracias": "جراثياس",
    "merhaba": "مرحبا", "ciao": "تشاو", "grazie": "جراتسيه",
}

ACCENT_MAP = str.maketrans({
    "é": "e", "è": "e", "ê": "e", "ë": "e", "á": "a", "à": "a", "â": "a",
    "ä": "a", "ã": "a", "í": "i", "ì": "i", "î": "i", "ï": "i", "ó": "o",
    "ò": "o", "ô": "o", "ö": "o", "õ": "o", "ú": "u", "ù": "u", "û": "u",
    "ü": "u", "ñ": "ny", "ç": "s", "ş": "sh", "ğ": "", "ı": "i", "ß": "ss",
})


def _transliterate_word_en(word: str) -> str:
    w = word.lower().strip()
    if not w:
        return ""
    if w in PHONETIC_DICT:
        return PHONETIC_DICT[w]

    w = w.translate(ACCENT_MAP)
    if not re.search(r"[a-z]", w):
        return word

    for pat, rep in ((r"^kn", "n"), (r"^wr", "r"), (r"^ps", "s"), (r"^wh", "w"), (r"^x", "z")):
        w = re.sub(pat, rep, w)

    if len(w) > 3 and w.endswith("e") and not w.endswith(("ee", "ie", "oe", "ye", "le")):
        if w[-2] not in "aeiou":
            w = w[:-1]

    multi = [
        ("tion", "شن"), ("sion", "جن"), ("tious", "شس"), ("cious", "شس"),
        ("ough", "و"), ("augh", "و"), ("ight", "ايت"), ("ould", "ود"),
        ("ture", "تشر"), ("ness", "نيس"), ("ment", "مينت"), ("ing", "ينج"),
        ("tch", "تش"), ("ch", "تش"), ("sh", "ش"), ("ph", "ف"), ("th", "ث"),
        ("wh", "و"), ("ck", "ك"), ("qu", "كو"), ("ng", "نج"),
        ("ee", "ي"), ("ea", "ي"), ("oo", "و"), ("ou", "او"), ("ow", "و"),
        ("ai", "اي"), ("ay", "اي"), ("ei", "اي"), ("ey", "ي"), ("oa", "و"),
        ("oi", "وي"), ("oy", "وي"), ("au", "و"), ("aw", "و"),
        ("ar", "ار"), ("or", "ور"), ("er", "ر"), ("ir", "ر"), ("ur", "ر"),
        ("gh", ""),
    ]
    char_map = {
        "a": "ا", "b": "ب", "c": "ك", "d": "د", "e": "ي", "f": "ف", "g": "ج",
        "h": "ه", "i": "ي", "j": "ج", "k": "ك", "l": "ل", "m": "م", "n": "ن",
        "o": "و", "p": "ب", "q": "ك", "r": "ر", "s": "س", "t": "ت", "u": "ا",
        "v": "ف", "w": "و", "x": "كس", "y": "ي", "z": "ز",
    }

    out = []
    i, n = 0, len(w)
    vowels = set("aeiouy")
    while i < n:
        matched = False
        for src, dst in multi:
            if w.startswith(src, i):
                out.append(dst)
                i += len(src)
                matched = True
                break
        if matched:
            continue
        ch = w[i]
        nxt = w[i + 1] if i + 1 < n else ""
        if ch == nxt and ch in "bcdfgklmnpqrstvz":
            i += 1
            continue
        if ch == "c" and nxt in ("e", "i", "y"):
            out.append("س")
        elif ch == "g" and nxt in ("e", "i", "y") and i > 0:
            out.append("ج")
        elif i == 0 and ch in ("a", "o", "u"):
            out.append("أ" if ch == "a" else ("أو" if ch == "o" else "آ"))
        elif i == 0 and ch in ("e", "i"):
            out.append("إي" if ch == "e" else "إ")
        elif ch == "u" and nxt and nxt not in vowels:
            out.append("ا" if i < n - 2 else "و")
        elif ch in char_map:
            out.append(char_map[ch])
        i += 1

    return "".join(out).replace("ايد", "يد").replace("اا", "ا").replace("يي", "ي").replace("وو", "و")


def get_arabic_pronunciation(text: str, lang_code: str = "en") -> str:
    if not text or ARABIC_RE.search(text):
        return ""
    cleaned = text.strip()
    lower = re.sub(r"[.!?,;:]+$", "", cleaned.lower()).strip()
    if lower in PHONETIC_DICT:
        return PHONETIC_DICT[lower]

    tokens = re.findall(r"[A-Za-zÀ-ÿğışŞĞçÇñÑß']+|[^\sA-Za-zÀ-ÿğışŞĞçÇñÑß']+", cleaned)
    word_count = sum(1 for t in tokens if re.search(r"[A-Za-zÀ-ÿ]", t))
    if word_count == 0 or word_count > 12:
        return ""

    words_only = lower.split()
    out_parts = []
    idx = 0
    while idx < len(words_only):
        found = False
        for span in (3, 2):
            if idx + span <= len(words_only):
                phrase = " ".join(re.sub(r"[.!?,;:]+$", "", x) for x in words_only[idx:idx + span])
                if phrase in PHONETIC_DICT:
                    out_parts.append(PHONETIC_DICT[phrase])
                    idx += span
                    found = True
                    break
        if not found:
            w = re.sub(r"^[(\"'«]+|[.,!?;:)\"'»]+$", "", words_only[idx])
            out_parts.append(_transliterate_word_en(w))
            idx += 1
    return " ".join(p for p in out_parts if p)


# ------------------------------------------------------------------------------
# رابعاً: محرّك الترجمة المتعددة المعاني (Primary + Dictionary Alternatives)
# ------------------------------------------------------------------------------
def fetch_google_rich_translation(text: str, src_lang: str, dst_lang: str):
    """
    يكلم Google Translate API مباشرة لاستخراج:
      1) الترجمة الأساسية (primary)
      2) قائمة بكل المعاني البديلة مع نوع الكلمة والمعنى المقابل لها (alternatives)
    """
    q = urllib.parse.quote(text)
    url = (
        f"https://translate.googleapis.com/translate_a/single"
        f"?client=gtx&sl={src_lang}&tl={dst_lang}&dt=t&dt=bd&dt=at&q={q}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))

    # 1) الترجمة الأساسية
    primary_parts = []
    if data and isinstance(data[0], list):
        for seg in data[0]:
            if seg and seg[0]:
                primary_parts.append(seg[0])
    primary = "".join(primary_parts).strip()

    # اللغة المكتشفة تلقائياً
    detected_src = data[2] if len(data) > 2 and isinstance(data[2], str) else src_lang

    # 2) المعاني البديلة من القاموس (data[1])
    alternatives = []
    seen = {primary.lower()} if primary else set()

    if len(data) > 1 and isinstance(data[1], list):
        for group in data[1]:
            if not isinstance(group, list) or len(group) < 2:
                continue
            pos_raw = str(group[0]).lower().strip()
            pos_label = POS_AR.get(pos_raw, pos_raw)
            entries = group[2] if len(group) > 2 and isinstance(group[2], list) else []
            if entries:
                for ent in entries:
                    if not isinstance(ent, list) or not ent:
                        continue
                    word = str(ent[0]).strip()
                    back = ""
                    if len(ent) > 1 and isinstance(ent[1], list):
                        back = "، ".join(str(x) for x in ent[1][:3])
                    if word and word.lower() not in seen:
                        seen.add(word.lower())
                        alternatives.append({
                            "text": word,
                            "pos": pos_label,
                            "hint": back,
                        })
            elif isinstance(group[1], list):
                for w in group[1]:
                    word = str(w).strip()
                    if word and word.lower() not in seen:
                        seen.add(word.lower())
                        alternatives.append({
                            "text": word,
                            "pos": pos_label,
                            "hint": "",
                        })

    # 3) ترجمات بديلة للجمل القصيرة من data[5]
    if len(alternatives) < 3 and len(data) > 5 and isinstance(data[5], list):
        for seg in data[5]:
            if isinstance(seg, list) and len(seg) > 2 and isinstance(seg[2], list):
                for alt in seg[2]:
                    if isinstance(alt, list) and alt:
                        word = str(alt[0]).strip()
                        if word and word.lower() not in seen:
                            seen.add(word.lower())
                            alternatives.append({
                                "text": word,
                                "pos": "بديل",
                                "hint": "",
                            })

    return primary, detected_src, alternatives[:10]


# ------------------------------------------------------------------------------
# خامساً: محرّك النطق الصوتي الجاهز (Built-in Multi-Backend TTS Engine)
# يعمل مباشرة بدون الحاجة لتثبيت مكتبات صوت خارجية على ويندوز!
# الترتيب التلقائي:
#   1) Google Translate TTS + مشغّل ويندوز المدمج winmm (صوت واضح جداً بدون مكتبات)
#   2) مكتبة gTTS (إن كانت مثبتة)
#   3) محرّك الصوت الأوفلاين المدمج في ويندوز (System.Speech SAPI)
# ------------------------------------------------------------------------------
class SpeechEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._alias = "translator_tts_audio"

    def stop(self):
        if os.name == "nt":
            try:
                winmm = ctypes.windll.winmm
                winmm.mciSendStringW(f"stop {self._alias}", None, 0, None)
                winmm.mciSendStringW(f"close {self._alias}", None, 0, None)
            except Exception:
                pass

    def _download_google_tts(self, text: str, lang: str, slow: bool):
        speed = "0.24" if slow else "1"
        digest = hashlib.md5(f"{lang}|{speed}|{text}".encode("utf-8")).hexdigest()
        mp3_path = os.path.join(TTS_CACHE_DIR, f"{digest}.mp3")
        if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 500:
            return mp3_path

        q = urllib.parse.quote(text[:200])
        urls = [
            f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl={lang}&ttsspeed={speed}&q={q}",
            f"https://translate.googleapis.com/translate_tts?ie=UTF-8&client=gtx&tl={lang}&ttsspeed={speed}&q={q}",
        ]
        for url in urls:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"},
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = resp.read()
                if data and len(data) > 500:
                    with open(mp3_path, "wb") as f:
                        f.write(data)
                    return mp3_path
            except Exception:
                continue
        return None

    def _play_mp3_windows(self, path: str) -> bool:
        if os.name != "nt":
            return False
        winmm = ctypes.windll.winmm
        winmm.mciSendStringW(f"close {self._alias}", None, 0, None)
        res = winmm.mciSendStringW(f'open "{path}" type mpegvideo alias {self._alias}', None, 0, None)
        if res != 0:
            return False
        winmm.mciSendStringW(f"play {self._alias} wait", None, 0, None)
        winmm.mciSendStringW(f"close {self._alias}", None, 0, None)
        return True

    def _play_mp3_fallback_powershell(self, path: str) -> bool:
        if os.name != "nt":
            return False
        safe_path = path.replace("'", "''")
        ps_cmd = (
            f"Add-Type -AssemblyName PresentationCore; "
            f"$p = New-Object System.Windows.Media.MediaPlayer; "
            f"$p.Open([Uri]'{safe_path}'); "
            f"$p.Play(); "
            f"Start-Sleep -Milliseconds 300; "
            f"while ($p.Position -lt $p.NaturalDuration.TimeSpan -and $p.NaturalDuration.HasTimeSpan) "
            f"{{ Start-Sleep -Milliseconds 120 }}; "
            f"$p.Close();"
        )
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            startupinfo=si, timeout=25, check=False,
        )
        return res.returncode == 0

    def _speak_sapi_offline(self, text: str, slow: bool) -> bool:
        if os.name != "nt":
            return False
        safe = text.replace("'", "''").replace("\n", " ")[:300]
        rate = -3 if slow else 0
        ps_cmd = (
            f"Add-Type -AssemblyName System.Speech; "
            f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {rate}; "
            f"$s.Speak('{safe}');"
        )
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            startupinfo=startupinfo,
            timeout=18,
            check=False,
        )
        return res.returncode == 0

    def speak_async(self, text: str, lang: str = "en", slow: bool = False,
                    on_start=None, on_done=None, on_error=None):
        text = (text or "").strip()
        if not text:
            return

        def _run():
            with self._lock:
                self.stop()
                if on_start:
                    on_start()
                ok = False
                err_msg = ""

                # 1) Google TTS + مشغل ويندوز المدمج
                try:
                    mp3 = self._download_google_tts(text, lang, slow)
                    if mp3:
                        ok = self._play_mp3_windows(mp3)
                        if not ok:
                            ok = self._play_mp3_fallback_powershell(mp3)
                except Exception as e:
                    err_msg = str(e)[:60]

                # 2) مكتبة gTTS الاختيارية
                if not ok:
                    try:
                        from gtts import gTTS
                        digest = hashlib.md5(f"gtts|{lang}|{slow}|{text}".encode("utf-8")).hexdigest()
                        mp3 = os.path.join(TTS_CACHE_DIR, f"{digest}.mp3")
                        if not os.path.exists(mp3):
                            gTTS(text=text[:200], lang=lang, slow=slow).save(mp3)
                        ok = self._play_mp3_windows(mp3) or self._play_mp3_fallback_powershell(mp3)
                    except Exception as e:
                        if not err_msg:
                            err_msg = str(e)[:60]

                # 3) صوت ويندوز الأوفلاين المدمج (System.Speech)
                if not ok:
                    try:
                        ok = self._speak_sapi_offline(text, slow)
                    except Exception as e:
                        if not err_msg:
                            err_msg = str(e)[:60]

                if ok:
                    if on_done:
                        on_done()
                elif on_error:
                    on_error(err_msg or "تعذر تشغيل الصوت")

        threading.Thread(target=_run, daemon=True).start()


speech = SpeechEngine()


# ------------------------------------------------------------------------------
# سادساً: الميكروفون ورفع الصور (STT & OCR)
# ------------------------------------------------------------------------------
def _record_wav_windows_mci(wav_path: str, seconds: float = 5.0) -> bool:
    """تسجيل صوت WAV عبر winmm المدمج في ويندوز بدون الحاجة لمكتبة PyAudio."""
    if os.name != "nt":
        return False
    winmm = ctypes.windll.winmm
    alias = "translator_mic_rec"
    try:
        winmm.mciSendStringW(f"close {alias}", None, 0, None)
        res = winmm.mciSendStringW(f"open new type waveaudio alias {alias}", None, 0, None)
        if res != 0:
            return False
        winmm.mciSendStringW(
            f"set {alias} time format ms bitspersample 16 channels 1 samplespersec 16000",
            None, 0, None
        )
        res = winmm.mciSendStringW(f"record {alias}", None, 0, None)
        if res != 0:
            winmm.mciSendStringW(f"close {alias}", None, 0, None)
            return False
        time.sleep(seconds)
        winmm.mciSendStringW(f"stop {alias}", None, 0, None)
        winmm.mciSendStringW(f'save {alias} "{wav_path}"', None, 0, None)
        winmm.mciSendStringW(f"close {alias}", None, 0, None)
        return os.path.exists(wav_path) and os.path.getsize(wav_path) > 4000
    except Exception:
        try:
            winmm.mciSendStringW(f"close {alias}", None, 0, None)
        except Exception:
            pass
        return False


def recognize_speech_auto(target_name: str, mic_mode: str = "auto"):
    """
    يدعم الاستماع للعربي والإنجليزي (مع اختيار الوضع: auto / ar / en):
      - auto: يختبر العربي (ar-EG) واللغة الأجنبية معاً ويختار الأدق.
      - ar:   يسمع عربي فقط (مضمون 100% للكلمات العربية مثل "مرحبا").
      - en:   يسمع اللغة المختارة فقط (إنجليزي أو غيرها).
    يستخدم PyAudio لو مثبت، أو تسجيل winmm المدمج في ويندوز لو PyAudio غير مثبت.
    """
    try:
        import speech_recognition as sr
    except ImportError:
        raise RuntimeError(
            "مكتبة التعرف على الصوت (عربي + إنجليزي) غير مثبتة.\n"
            "في CMD شغّل:\npip install SpeechRecognition\n"
            "(واختياري للمايك التلقائي الأسرع: pip install pyaudio)"
        )

    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.85

    audio = None
    tmp_wav = None

    # 1) المحاولة الأساسية عبر PyAudio إن وُجد
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=7, phrase_time_limit=12)
    except sr.WaitTimeoutError:
        raise RuntimeError("مفيش صوت اتسمع — حاول تتكلم أوضح بعد ما تدوس المايك.")
    except (AttributeError, OSError):
        # 2) بديل بدون PyAudio: تسجيل مباشر عبر winmm المدمج في ويندوز
        if os.name == "nt":
            tmp_wav = os.path.join(TTS_CACHE_DIR, "mic_capture.wav")
            if _record_wav_windows_mci(tmp_wav, seconds=4.5):
                try:
                    with sr.AudioFile(tmp_wav) as src_file:
                        audio = recognizer.record(src_file)
                except Exception:
                    audio = None
        if audio is None:
            raise RuntimeError(
                "تعذر فتح الميكروفون. تأكد إنه متوصل ومسموح للتطبيقات.\n"
                "أو ثبّت PyAudio عبر: pip install pyaudio"
            )
    finally:
        if tmp_wav and os.path.exists(tmp_wav):
            try:
                os.remove(tmp_wav)
            except Exception:
                pass

    target_stt = LANGS.get(target_name, LANGS["الإنجليزية"])[3]
    ar_stt = AR[3]  # ar-EG

    def _try_lang(lang_code: str):
        try:
            resp = recognizer.recognize_google(audio, language=lang_code, show_all=True)
            if isinstance(resp, dict) and resp.get("alternative"):
                best = resp["alternative"][0]
                text = best.get("transcript", "").strip()
                has_conf = "confidence" in best
                conf = float(best.get("confidence", 0.0)) if has_conf else 0.55
                if text:
                    return text, conf, has_conf
        except Exception:
            pass
        return "", 0.0, False

    # وضع إجباري: عربي فقط
    if mic_mode == "ar":
        ar_text, _, _ = _try_lang(ar_stt)
        if not ar_text:
            ar_text, _, _ = _try_lang("ar-SA")
        if ar_text:
            return ar_text
        raise RuntimeError("مقدرتش أفهم الكلام العربي — جرّب تتكلم أوضح أو في مكان أهدى.")

    # وضع إجباري: إنجليزي / اللغة المختارة فقط
    if mic_mode == "en":
        fg_text, _, _ = _try_lang(target_stt)
        if fg_text:
            return fg_text
        raise RuntimeError("مقدرتش أفهم الكلام — جرّب تتكلم أوضح أو بدّل وضع المايك لعربي.")

    # الوضع التلقائي (عربي + إنجليزي معاً بالتوازي)
    results = {}

    def _run_ar():
        t, c, hc = _try_lang(ar_stt)
        if not t:
            t, c, hc = _try_lang("ar-SA")
        results["ar"] = (t, c, hc)

    def _run_fg():
        results["fg"] = _try_lang(target_stt)

    t1 = threading.Thread(target=_run_ar, daemon=True)
    t2 = threading.Thread(target=_run_fg, daemon=True)
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    ar_text, ar_conf, ar_hc = results.get("ar", ("", 0.0, False))
    fg_text, fg_conf, fg_hc = results.get("fg", ("", 0.0, False))

    if ar_text and not fg_text:
        return ar_text
    if fg_text and not ar_text:
        return fg_text
    if ar_text and fg_text:
        # إذا كان هناك ثقة صريحة للاثنين: نعطي أولوية خفيفة للعربي عند التقارب لمنع كتابة العربي بحروف إنجليزية
        if ar_hc and fg_hc:
            return ar_text if ar_conf >= (fg_conf - 0.08) else fg_text
        if ar_hc and not fg_hc:
            return ar_text
        if fg_hc and not ar_hc:
            return fg_text
        return ar_text if ar_conf >= fg_conf else fg_text

    raise RuntimeError("مقدرتش أفهم الكلام — جرّب تتكلم أوضح أو اختار لغة المايك (عربي / EN).")


def _prepare_image_base64(image_path: str) -> str:
    mime, _ = mimetypes.guess_type(image_path)
    if not mime or not mime.startswith("image/"):
        mime = "image/jpeg"
    try:
        from PIL import Image
        import io
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            if max(img.size) > 1600:
                img.thumbnail((1600, 1600))
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=85)
            raw_bytes = buf.getvalue()
            mime = "image/jpeg"
    except Exception:
        with open(image_path, "rb") as f:
            raw_bytes = f.read()
    return f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('ascii')}"


def extract_text_from_image(image_path: str, target_name: str) -> str:
    target_ocr = LANGS.get(target_name, LANGS["الإنجليزية"])[4]
    try:
        import pytesseract
        from PIL import Image
        with Image.open(image_path) as img:
            txt = pytesseract.image_to_string(img, lang=f"ara+{target_ocr}").strip()
            if txt:
                return txt
    except Exception:
        pass

    data_url = _prepare_image_base64(image_path)

    def _call_ocr(lang_code: str) -> str:
        payload = urllib.parse.urlencode({
            "apikey": "helloworld",
            "language": lang_code,
            "isOverlayRequired": "false",
            "OCREngine": "2" if lang_code == "eng" else "1",
            "base64Image": data_url,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.ocr.space/parse/image", data=payload,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if data.get("IsErroredOnProcessing"):
            return ""
        results = data.get("ParsedResults") or []
        return "\n".join(r.get("ParsedText", "").strip() for r in results if r.get("ParsedText", "").strip())

    txt_fg, txt_ar = "", ""
    try:
        txt_fg = _call_ocr(target_ocr)
    except Exception:
        pass
    try:
        txt_ar = _call_ocr("ara")
    except Exception:
        pass

    if ARABIC_RE.search(txt_ar) and len(ARABIC_RE.findall(txt_ar)) >= 2:
        if len(ARABIC_RE.findall(txt_ar)) >= len(re.findall(r"[A-Za-z]", txt_fg)):
            return txt_ar
    if txt_fg:
        return txt_fg
    if txt_ar:
        return txt_ar
    raise RuntimeError("ملقتش نص واضح جوه الصورة — جرّب صورة أوضح.")


# ------------------------------------------------------------------------------
# سابعاً: الشاشة الافتتاحية الأنيقة الصامتة (Welcome Splash Screen)
# ------------------------------------------------------------------------------
class WelcomeSplashScreen(tk.Toplevel):
    """
    شاشة افتتاحية هادئة وصامتة تماماً (بدون موسيقى أو أغاني وبدون اسم):
      - تعرض فيديو/حركة شخصية الذكاء الاصطناعي المضيئة فقط (welcome_intro.gif أو welcome_intro.mp4).
      - تدعم تشغيل ملف GIF مباشرة عبر Tkinter بدون أي مكتبات خارجية!
      - تكتب كلمة  Welcome  من الأسفل بخط أنيق وتوهّج أخضر زمردي ناعم.
    """
    def __init__(self, master, on_finish):
        super().__init__(master)
        self.on_finish = on_finish
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.bg_hex = "#040A08"
        self.configure(bg=self.bg_hex)

        self.w, self.h = 310, 495
        sx = (self.winfo_screenwidth() - self.w) // 2
        sy = (self.winfo_screenheight() - self.h) // 2
        self.geometry(f"{self.w}x{self.h}+{sx}+{sy}")

        self.canvas = tk.Canvas(
            self, width=self.w, height=self.h,
            bg=self.bg_hex, highlightthickness=1, highlightbackground="#065F46"
        )
        self.canvas.pack(fill="both", expand=True)

        self._frame = 0
        self._duration_sec = 8.6
        self._start_time = None
        self._video_fps = 30.0
        self._video_frame_count = 0
        self._closed = False
        self._after_id = None
        self._video_cap = None
        self._photo_ref = None
        self._gif_frames = []
        self._gif_fps = 10.0

        # زر تخطي صغير وأنيق أعلى اليمين
        skip_btn = tk.Button(
            self, text="✕", command=self.finish,
            bg="#06140F", fg="#6EE7B7", activebackground="#065F46",
            activeforeground="#FFFFFF", bd=0, cursor="hand2",
            font=(FONT_FAMILY, 9, "bold"), padx=7, pady=2
        )
        skip_btn.place(x=self.w - 34, y=8)

        # تحميل ملف GIF (بدون مكتبات خارجية) أو MP4 (لو cv2 + pillow موجودين)
        self._try_load_media()
        self._start_time = time.monotonic()
        self._tick()

    def _try_load_media(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # المحاولة 1: تشغيل welcome_intro.gif مباشرة عبر Tkinter (بدون أي مكتبات خارجية!)
        for gname in ("welcome_intro.gif", "intro.gif"):
            gp = os.path.join(script_dir, gname)
            if os.path.exists(gp):
                frames = []
                i = 0
                while i < 180:
                    try:
                        img = tk.PhotoImage(file=gp, format=f"gif -index {i}")
                        frames.append(img)
                        i += 1
                    except tk.TclError:
                        break
                if frames:
                    self._gif_frames = frames
                    self._gif_fps = 10.0
                    self._duration_sec = max(4.5, len(frames) / self._gif_fps)
                    return

        # المحاولة 2: تشغيل welcome_intro.mp4 إن وُجدت مكتبتا opencv-python و pillow
        for vname in ("welcome_intro.mp4", "intro.mp4"):
            vp = os.path.join(script_dir, vname)
            if os.path.exists(vp):
                try:
                    import cv2
                    from PIL import Image, ImageTk  # noqa: F401
                    cap = cv2.VideoCapture(vp)
                    if cap.isOpened():
                        self._video_cap = cap
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                        self._video_fps = fps if fps and fps > 1 else 30.0
                        self._video_frame_count = int(total) if total and total > 0 else 0
                        if self._video_frame_count > 0:
                            self._duration_sec = max(4.5, self._video_frame_count / self._video_fps)
                        return
                except Exception:
                    pass

    def _draw_welcome_title(self, progress: float):
        """كتابة كلمة Welcome بخط أنيق وتوهّج زمردي ناعم من الأسفل."""
        c = self.canvas
        cx = self.w // 2
        base_y = 420

        # خط ضوئي رفيع متحرك فوق الكلمة
        line_half = int(78 * min(1.0, progress * 1.8))
        c.create_line(cx - line_half, base_y - 30, cx + line_half, base_y - 30, fill="#10B981", width=1.2)

        # وميض ناعم للكلمة
        shimmer = (math.sin(self._frame * 0.14) + 1) / 2
        font_name = "Georgia" if os.name == "nt" else "Times"
        welcome_font = (font_name, 26, "italic bold")

        # طبقات التوهج الناعم باللون الأخضر الزمردي
        c.create_text(cx + 1, base_y + 2, text="Welcome", fill="#064E3B", font=welcome_font)
        c.create_text(cx - 1, base_y - 1, text="Welcome", fill="#065F46", font=welcome_font)
        main_fg = "#ECFDF5" if shimmer > 0.45 else "#D1FAE5"
        c.create_text(cx, base_y, text="Welcome", fill=main_fg, font=welcome_font)

        # شريط تقدم نحيف جداً وأنيق بالأسفل
        bar_w = 160
        x0 = cx - bar_w // 2
        y0 = base_y + 38
        c.create_rectangle(x0, y0, x0 + bar_w, y0 + 2, fill="#0B221A", outline="")
        fill_w = int(bar_w * min(1.0, progress))
        if fill_w > 0:
            c.create_rectangle(x0, y0, x0 + fill_w, y0 + 2, fill="#34D399", outline="")

    def _draw_fallback_mascot(self, elapsed: float):
        """رسم بديل أنيق إذا لم يُوضع ملف الفيديو/GIF بجانب البرنامج."""
        c = self.canvas
        cx, cy = self.w // 2, 235
        pulse = math.sin(elapsed * 2.5) * 6
        c.create_oval(cx - 72 - pulse, cy - 72 - pulse, cx + 72 + pulse, cy + 72 + pulse,
                      outline="#065F46", width=2)
        c.create_oval(cx - 54, cy - 54, cx + 54, cy + 54, fill="#0B291F", outline="#34D399", width=3)
        c.create_oval(cx - 24, cy - 16, cx - 8, cy, fill="#ECFDF5", outline="")
        c.create_oval(cx + 8, cy - 16, cx + 24, cy, fill="#ECFDF5", outline="")
        c.create_arc(cx - 22, cy - 2, cx + 22, cy + 28, start=200, extent=140,
                     style="arc", outline="#A7F3D0", width=3)

    def _tick(self):
        if self._closed:
            return
        self._frame += 1
        elapsed = time.monotonic() - (self._start_time or time.monotonic())
        progress = min(1.0, elapsed / float(self._duration_sec))
        self.canvas.delete("all")

        drew_media = False

        # 1) عرض إطار GIF إن وُجد (بدون مكتبات خارجية)
        if self._gif_frames:
            idx = int(elapsed * self._gif_fps) % len(self._gif_frames)
            self.canvas.create_image(self.w // 2, 198, image=self._gif_frames[idx])
            drew_media = True

        # 2) أو عرض إطار MP4 عبر OpenCV
        elif self._video_cap is not None:
            try:
                import cv2
                from PIL import Image, ImageTk
                target_idx = int(elapsed * self._video_fps)
                if self._video_frame_count > 0:
                    target_idx = min(target_idx, self._video_frame_count - 1)
                cur_idx = int(self._video_cap.get(cv2.CAP_PROP_POS_FRAMES))
                if target_idx > cur_idx + 1:
                    self._video_cap.set(cv2.CAP_PROP_POS_FRAMES, target_idx)
                ret, frame = self._video_cap.read()
                if ret:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(frame)
                    img = img.resize((190, 359), Image.Resampling.BILINEAR)
                    self._photo_ref = ImageTk.PhotoImage(img)
                    self.canvas.create_image(self.w // 2, 198, image=self._photo_ref)
                    drew_media = True
            except Exception:
                self._video_cap = None

        if not drew_media:
            self._draw_fallback_mascot(elapsed)

        self._draw_welcome_title(progress)

        if elapsed >= self._duration_sec:
            self.finish()
        else:
            self._after_id = self.after(25, self._tick)

    def finish(self):
        if self._closed:
            return
        self._closed = True
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
        if self._video_cap is not None:
            try:
                self._video_cap.release()
            except Exception:
                pass
        self.destroy()
        if callable(self.on_finish):
            self.on_finish()


# ------------------------------------------------------------------------------
# ثامناً: مكونات رسومية مخصّصة (Canvas Vector Icons)
# ------------------------------------------------------------------------------
def draw_globe_logo(canvas: tk.Canvas, size: int = 22):
    canvas.delete("all")
    pad = 2
    x0, y0, x1, y1 = pad, pad, size - pad, size - pad
    cx, cy = size / 2, size / 2
    canvas.create_oval(x0, y0, x1, y1, fill="#0284C7", outline=THEME["accent"], width=1.4)
    canvas.create_oval(cx - size * 0.2, y0, cx + size * 0.2, y1, outline="#BAE6FD", width=1)
    canvas.create_line(x0 + 1, cy, x1 - 1, cy, fill="#BAE6FD", width=1)
    canvas.create_line(x0 + 3, cy - size * 0.2, x1 - 3, cy - size * 0.2, fill="#7DD3FC", width=0.8)
    canvas.create_line(x0 + 3, cy + size * 0.2, x1 - 3, cy + size * 0.2, fill="#7DD3FC", width=0.8)


class SpeakerButton(tk.Canvas):
    def __init__(self, parent, command=None, size=36, bg_parent=None,
                 base_color="#0EA5E9", hover_color="#38BDF8",
                 active_color="#10B981", icon_color="#FFFFFF", **kwargs):
        self.size = size
        self.command = command
        self.base_color = base_color
        self.hover_color = hover_color
        self.active_color = active_color
        self.icon_color = icon_color
        self._hovered = False
        self._playing = False
        self._wave_step = 0
        self._anim_job = None
        super().__init__(
            parent, width=size, height=size,
            bg=bg_parent or THEME["card"], highlightthickness=0, cursor="hand2", **kwargs
        )
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self.command() if callable(self.command) else None)
        self.draw()

    def _set_hover(self, val: bool):
        self._hovered = val
        self.draw()

    def draw(self):
        self.delete("all")
        s = self.size
        fill = self.active_color if self._playing else (self.hover_color if self._hovered else self.base_color)
        self.create_oval(2, 2, s - 2, s - 2, fill=fill, outline="")
        cx, cy, sc = s / 2, s / 2, s / 36.0
        pts = [
            cx - 9 * sc, cy - 3.5 * sc, cx - 4.5 * sc, cy - 3.5 * sc,
            cx + 0.5 * sc, cy - 8 * sc, cx + 0.5 * sc, cy + 8 * sc,
            cx - 4.5 * sc, cy + 3.5 * sc, cx - 9 * sc, cy + 3.5 * sc,
        ]
        self.create_polygon(pts, fill=self.icon_color, outline="")
        if (not self._playing) or (self._wave_step in (1, 2, 3)):
            r1 = 5.5 * sc
            self.create_arc(cx - 1 * sc - r1 * 0.4, cy - r1, cx + 1 * sc + r1 * 0.9, cy + r1,
                            start=-50, extent=100, style="arc", outline=self.icon_color, width=max(1.4, 1.8 * sc))
        if (not self._playing) or (self._wave_step in (2, 3)):
            r2 = 9.0 * sc
            self.create_arc(cx - 1 * sc - r2 * 0.3, cy - r2, cx + 1 * sc + r2 * 0.95, cy + r2,
                            start=-50, extent=100, style="arc", outline=self.icon_color, width=max(1.4, 1.6 * sc))

    def set_playing(self, playing: bool):
        self._playing = playing
        if playing:
            self._wave_step = 0
            self._animate()
        else:
            if self._anim_job:
                self.after_cancel(self._anim_job)
                self._anim_job = None
            self.draw()

    def _animate(self):
        if not self._playing:
            return
        self._wave_step = (self._wave_step + 1) % 4
        self.draw()
        self._anim_job = self.after(180, self._animate)


class MicButton(tk.Canvas):
    def __init__(self, parent, command=None, size=29, bg_parent=None, **kwargs):
        self.size = size
        self.command = command
        self._hovered = False
        self._recording = False
        self._pulse = False
        self._anim_job = None
        super().__init__(
            parent, width=size, height=size,
            bg=bg_parent or THEME["input_bg"], highlightthickness=0, cursor="hand2", **kwargs
        )
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self.command() if callable(self.command) else None)
        self.draw()

    def _set_hover(self, val: bool):
        self._hovered = val
        self.draw()

    def draw(self):
        self.delete("all")
        s = self.size
        cx, cy = s / 2, s / 2
        if self._recording:
            if self._pulse:
                self.create_oval(1, 1, s - 1, s - 1, fill="", outline="#FCA5A5", width=2)
            fill = THEME["red"]
        else:
            fill = "#1E293B" if not self._hovered else "#334155"
        self.create_oval(3, 3, s - 3, s - 3, fill=fill, outline="")
        k = s / 30.0
        ic = "#FFFFFF" if self._recording else THEME["accent"]
        self.create_oval(cx - 3.2 * k, cy - 7.5 * k, cx + 3.2 * k, cy + 0.8 * k, fill=ic, outline="")
        self.create_rectangle(cx - 3.2 * k, cy - 3.8 * k, cx + 3.2 * k, cy - 1.2 * k, fill=ic, outline="")
        self.create_arc(cx - 5.8 * k, cy - 4.5 * k, cx + 5.8 * k, cy + 4.2 * k,
                        start=180, extent=180, style="arc", outline=ic, width=max(1.3, 1.5 * k))
        self.create_line(cx, cy + 4.0 * k, cx, cy + 7.2 * k, fill=ic, width=max(1.3, 1.5 * k))
        self.create_line(cx - 3.2 * k, cy + 7.2 * k, cx + 3.2 * k, cy + 7.2 * k, fill=ic, width=max(1.3, 1.5 * k))

    def set_recording(self, recording: bool):
        self._recording = recording
        if recording:
            self._pulse = True
            self._animate()
        else:
            if self._anim_job:
                self.after_cancel(self._anim_job)
                self._anim_job = None
            self.draw()

    def _animate(self):
        if not self._recording:
            return
        self._pulse = not self._pulse
        self.draw()
        self._anim_job = self.after(320, self._animate)


class AttachImageButton(tk.Canvas):
    def __init__(self, parent, command=None, size=29, bg_parent=None, **kwargs):
        self.size = size
        self.command = command
        self._hovered = False
        self._busy = False
        super().__init__(
            parent, width=size, height=size,
            bg=bg_parent or THEME["input_bg"], highlightthickness=0, cursor="hand2", **kwargs
        )
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self.command() if callable(self.command) else None)
        self.draw()

    def _set_hover(self, val: bool):
        self._hovered = val
        self.draw()

    def set_busy(self, busy: bool):
        self._busy = busy
        self.draw()

    def draw(self):
        self.delete("all")
        s = self.size
        cx, cy = s / 2, s / 2
        fill = THEME["purple"] if self._busy else ("#1E293B" if not self._hovered else "#334155")
        self.create_oval(3, 3, s - 3, s - 3, fill=fill, outline="")
        k = s / 30.0
        ic = "#FFFFFF" if self._busy else "#C4B5FD"
        self.create_rectangle(cx - 6.8 * k, cy - 3.6 * k, cx + 6.8 * k, cy + 5.2 * k, outline=ic, width=1.4 * k)
        self.create_polygon(
            cx - 3.0 * k, cy - 3.6 * k, cx - 1.8 * k, cy - 6.0 * k,
            cx + 1.8 * k, cy - 6.0 * k, cx + 3.0 * k, cy - 3.6 * k,
            fill="", outline=ic, width=1.3 * k
        )
        self.create_oval(cx - 2.6 * k, cy - 1.8 * k, cx + 2.6 * k, cy + 3.4 * k, outline=ic, width=1.3 * k)


# ------------------------------------------------------------------------------
# تاسعاً: بناء النافذة الرئيسية للمترجم
# ------------------------------------------------------------------------------
root = tk.Tk()
root.overrideredirect(True)
root.attributes("-topmost", True)
root.configure(bg=THEME["border"], padx=1, pady=1)

# إخفاء النافذة الرئيسية لحظياً لحد ما الشاشة الافتتاحية تخلص
root.withdraw()

shell = tk.Frame(root, bg=THEME["bg"], padx=12, pady=10)
shell.pack(fill="both", expand=True)

# متغيرات الحالة
last_text = ""
current_source_text = ""
current_source_lang = "ar"
current_result_text = ""
current_result_lang = "en"
current_alternatives = []
is_listening = False
is_ocr_busy = False
auto_clip_enabled = tk.BooleanVar(value=True)
beginner_mode = tk.BooleanVar(value=True)
slow_mode = tk.BooleanVar(value=False)
topmost_enabled = tk.BooleanVar(value=True)
lang_var = tk.StringVar(value="الإنجليزية")
mic_mode_var = tk.StringVar(value="auto")  # auto | ar | en

style = ttk.Style()
try:
    style.theme_use("clam")
except Exception:
    pass
style.configure(
    "Modern.TCombobox",
    fieldbackground=THEME["card"], background=THEME["card"],
    foreground=THEME["text"], arrowcolor=THEME["accent"],
    bordercolor=THEME["border"], lightcolor=THEME["border"],
    darkcolor=THEME["border"], padding=4,
)
style.map(
    "Modern.TCombobox",
    fieldbackground=[("readonly", THEME["card"])],
    foreground=[("readonly", THEME["text"])],
    background=[("readonly", THEME["card_hover"])],
)

# --- الصف الأول: الهيدر ---
header = tk.Frame(shell, bg=THEME["bg"])
header.pack(fill="x", pady=(0, 8))

logo_canvas = tk.Canvas(header, width=22, height=22, bg=THEME["bg"], highlightthickness=0)
logo_canvas.pack(side="left", padx=(0, 6))
draw_globe_logo(logo_canvas, 22)

title_lbl = tk.Label(
    header, text="المترجم الذكي", bg=THEME["bg"], fg=THEME["text"],
    font=(FONT_FAMILY, 9, "bold")
)
title_lbl.pack(side="left")

status_dot = tk.Canvas(header, width=10, height=10, bg=THEME["bg"], highlightthickness=0)
status_dot.pack(side="left", padx=(7, 3))
dot_id = status_dot.create_oval(1, 1, 9, 9, fill=THEME["green"], outline="")

status_lbl = tk.Label(header, text="جاهز", bg=THEME["bg"], fg=THEME["muted"], font=(FONT_FAMILY, 8))
status_lbl.pack(side="left")


def set_status(text: str, color: str):
    status_lbl.config(text=text)
    status_dot.itemconfig(dot_id, fill=color)


close_btn = tk.Button(
    header, text="✕", command=lambda: (speech.stop(), root.destroy()),
    bg=THEME["card"], fg=THEME["muted"], activebackground=THEME["red"],
    activeforeground="white", bd=0, width=3, cursor="hand2",
    font=(FONT_FAMILY, 9, "bold"), pady=2
)
close_btn.pack(side="right", padx=(4, 0))
close_btn.bind("<Enter>", lambda _e: close_btn.config(bg=THEME["red"], fg="white"))
close_btn.bind("<Leave>", lambda _e: close_btn.config(bg=THEME["card"], fg=THEME["muted"]))

pin_btn = tk.Button(
    header, text="📌", bg=THEME["accent_dark"], fg="white", bd=0, width=3,
    cursor="hand2", font=(FONT_FAMILY, 8), pady=2
)
pin_btn.pack(side="right", padx=(4, 0))


def toggle_topmost():
    new_val = not topmost_enabled.get()
    topmost_enabled.set(new_val)
    root.attributes("-topmost", new_val)
    pin_btn.config(bg=THEME["accent_dark"] if new_val else THEME["btn_off"])


pin_btn.config(command=toggle_topmost)

# --- الصف الثاني: اختيار اللغة وشارة الاتجاه ---
lang_bar = tk.Frame(shell, bg=THEME["bg"])
lang_bar.pack(fill="x", pady=(0, 6))

dir_badge = tk.Label(
    lang_bar, text="عربي ⇄ إنجليزي", bg=THEME["card"], fg=THEME["accent"],
    font=(FONT_FAMILY, 8, "bold"), padx=8, pady=3
)
dir_badge.pack(side="left")

MIC_MODES = [
    ("auto", "مايك: ع+EN", "#0F766E"),
    ("ar",   "مايك: عربي", "#B45309"),
    ("en",   "مايك: EN",   "#1D4ED8"),
]

def _get_mic_mode_info(mode):
    for m, lbl, col in MIC_MODES:
        if m == mode:
            return lbl, col
    return MIC_MODES[0][1], MIC_MODES[0][2]

mic_mode_btn = tk.Button(
    lang_bar, text="مايك: ع+EN", bg="#0F766E", fg="white",
    bd=0, cursor="hand2", font=(FONT_FAMILY, 8, "bold"), padx=7, pady=3
)
mic_mode_btn.pack(side="left", padx=(6, 0))

def cycle_mic_mode():
    cur = mic_mode_var.get()
    order = [m for m, _, _ in MIC_MODES]
    nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "auto"
    mic_mode_var.set(nxt)
    lbl, col = _get_mic_mode_info(nxt)
    mic_mode_btn.config(text=lbl, bg=col)

mic_mode_btn.config(command=cycle_mic_mode)

lang_box = ttk.Combobox(
    lang_bar, textvariable=lang_var, values=list(LANGS.keys()),
    state="readonly", width=11, style="Modern.TCombobox", font=(FONT_FAMILY, 9)
)
lang_box.pack(side="right")

tk.Label(lang_bar, text="إلى:", bg=THEME["bg"], fg=THEME["muted"], font=(FONT_FAMILY, 9)).pack(side="right", padx=(0, 5))


def update_direction_badge(_e=None):
    short = LANGS.get(lang_var.get(), ("en", "en-GB", "إنجليزي", "en-US", "eng"))[2]
    dir_badge.config(text=f"عربي ⇄ {short}")


lang_box.bind("<<ComboboxSelected>>", update_direction_badge)

# --- الصف الثالث: خانة الكتابة + مايكروفون + صورة + مسح + ترجم ---
input_card = tk.Frame(
    shell, bg=THEME["input_bg"],
    highlightbackground=THEME["border"], highlightthickness=1
)
input_card.pack(fill="x", pady=(0, 8))

entry = tk.Entry(
    input_card, bg=THEME["input_bg"], fg=THEME["text"],
    insertbackground=THEME["accent"], bd=0, font=(FONT_FAMILY, 11), width=18
)
entry.pack(side="left", fill="x", expand=True, padx=(8, 2), pady=7)
entry.bind("<Button-1>", lambda _e: entry.focus_force())

PLACEHOLDER = "اكتب أو اتكلم أو ارفع صورة..."
_has_placeholder = False


def show_placeholder(_e=None):
    global _has_placeholder
    if not entry.get():
        _has_placeholder = True
        entry.config(fg="#64748B")
        entry.insert(0, PLACEHOLDER)


def clear_placeholder(_e=None):
    global _has_placeholder
    if _has_placeholder:
        _has_placeholder = False
        entry.delete(0, "end")
        entry.config(fg=THEME["text"])


def set_entry_text(value: str):
    global _has_placeholder
    _has_placeholder = False
    entry.delete(0, "end")
    entry.config(fg=THEME["text"])
    entry.insert(0, value)


entry.bind("<FocusIn>", clear_placeholder)
entry.bind("<FocusOut>", show_placeholder)
show_placeholder()


def clear_input():
    global _has_placeholder
    _has_placeholder = False
    entry.delete(0, "end")
    entry.config(fg=THEME["text"])
    entry.focus_force()


tk.Button(
    input_card, text="×", command=clear_input,
    bg=THEME["input_bg"], fg="#64748B", activebackground=THEME["input_bg"],
    activeforeground=THEME["text"], bd=0, cursor="hand2",
    font=(FONT_FAMILY, 12, "bold"), padx=2
).pack(side="left")

mic_btn = MicButton(input_card, size=29, bg_parent=THEME["input_bg"])
mic_btn.pack(side="left", padx=(2, 1))

img_btn = AttachImageButton(input_card, size=29, bg_parent=THEME["input_bg"])
img_btn.pack(side="left", padx=(1, 4))

translate_btn = tk.Button(
    input_card, text="ترجم", bg=THEME["green"], fg="white",
    activebackground=THEME["green_dark"], activeforeground="white",
    bd=0, cursor="hand2", font=(FONT_FAMILY, 9, "bold"), padx=11, pady=6
)
translate_btn.pack(side="right")
translate_btn.bind("<Enter>", lambda _e: translate_btn.config(bg=THEME["green_dark"]))
translate_btn.bind("<Leave>", lambda _e: translate_btn.config(bg=THEME["green"]))

# --- الصف الرابع: بطاقة النتيجة الرئيسية + النطق بالعربي + المعاني المتعددة ---
result_card = tk.Frame(
    shell, bg=THEME["card"], padx=10, pady=10,
    highlightbackground=THEME["border"], highlightthickness=1
)
result_card.pack(fill="x", pady=(0, 8))

orig_row = tk.Frame(result_card, bg=THEME["card"])
orig_row.pack(fill="x")

original_lbl = tk.Label(
    orig_row, text="انسخ كلمة، اكتب، اضغط المايك 🎤 أو ارفع صورة 📷",
    bg=THEME["card"], fg=THEME["muted"],
    font=(FONT_FAMILY, 9), wraplength=275, justify="left", anchor="w"
)
original_lbl.pack(side="left", fill="x", expand=True)

orig_speaker = SpeakerButton(
    orig_row, size=26, bg_parent=THEME["card"],
    base_color="#334155", hover_color="#475569", active_color=THEME["accent_dark"]
)
orig_speaker.pack(side="right", padx=(6, 0))

tk.Frame(result_card, bg=THEME["border"], height=1).pack(fill="x", pady=7)

res_row = tk.Frame(result_card, bg=THEME["card"])
res_row.pack(fill="x")

result_lbl = tk.Label(
    res_row, text="...", bg=THEME["card"], fg=THEME["text"],
    font=(FONT_FAMILY, 15, "bold"), wraplength=265, justify="left", anchor="w"
)
result_lbl.pack(side="left", fill="x", expand=True)

res_speaker = SpeakerButton(
    res_row, size=40, bg_parent=THEME["card"],
    base_color="#0284C7", hover_color="#38BDF8", active_color=THEME["green"]
)
res_speaker.pack(side="right", padx=(8, 0))

# صندوق النطق بالعربي للمبتدئين
phonetic_box = tk.Frame(
    result_card, bg=THEME["amber_bg"],
    highlightbackground=THEME["amber_bd"], highlightthickness=1, padx=8, pady=5
)
phonetic_tag = tk.Label(
    phonetic_box, text="النطق:", bg=THEME["amber_bg"], fg="#D97706",
    font=(FONT_FAMILY, 8, "bold")
)
phonetic_tag.pack(side="right", padx=(6, 0))
phonetic_lbl = tk.Label(
    phonetic_box, text="", bg=THEME["amber_bg"], fg=THEME["amber_fg"],
    font=(FONT_FAMILY, 12, "bold"), wraplength=260, justify="right"
)
phonetic_lbl.pack(side="right")

# --- قسم المعاني والخيارات المتعددة (يظهر تلقائياً لما الكلمة ليها أكتر من معنى!) ---
alts_frame = tk.Frame(result_card, bg=THEME["card"])
alts_header = tk.Label(
    alts_frame, text="معاني وخيارات أخرى (اضغط للاختيار):",
    bg=THEME["card"], fg=THEME["muted"], font=(FONT_FAMILY, 8, "bold"), anchor="e"
)
alts_list_container = tk.Frame(alts_frame, bg=THEME["card"])


def resize_to_fit():
    root.update_idletasks()
    new_h = max(root.winfo_reqheight(), 265)
    root.geometry(f"{root.winfo_width()}x{new_h}")


def select_alternative(chosen_text: str):
    """عند الضغط على أي معنى بديل: يتحوّل فوراً للترجمة الرئيسية ويتحدّث النطق والصوت."""
    global current_result_text
    current_result_text = chosen_text
    result_lbl.config(
        text=chosen_text,
        fg=THEME["text"],
        font=(FONT_FAMILY, 15 if len(chosen_text) < 60 else 12, "bold"),
    )
    refresh_phonetic_display()
    render_alternatives(current_alternatives, active_text=chosen_text)
    resize_to_fit()


def render_alternatives(alts: list, active_text: str = ""):
    for child in alts_list_container.winfo_children():
        child.destroy()

    if not alts:
        alts_frame.pack_forget()
        return

    alts_header.pack(fill="x", pady=(0, 4))
    alts_list_container.pack(fill="x")

    for item in alts[:8]:
        word = item["text"]
        pos = item.get("pos", "")
        hint = item.get("hint", "")
        is_active = (word.lower() == active_text.lower())

        row_bg = THEME["chip_active"] if is_active else THEME["chip_bg"]
        row = tk.Frame(
            alts_list_container, bg=row_bg, cursor="hand2",
            highlightbackground=THEME["accent"] if is_active else THEME["border"],
            highlightthickness=1, padx=7, pady=3
        )
        row.pack(fill="x", pady=2)

        lbl_word = tk.Label(
            row, text=word, bg=row_bg,
            fg="#FFFFFF" if is_active else THEME["text"],
            font=(FONT_FAMILY, 9, "bold"), cursor="hand2", anchor="w"
        )
        lbl_word.pack(side="left")

        right_text = ""
        if hint and pos:
            right_text = f"{hint}  [{pos}]"
        elif hint:
            right_text = hint
        elif pos:
            right_text = f"[{pos}]"

        lbl_hint = None
        if right_text:
            lbl_hint = tk.Label(
                row, text=right_text[:34], bg=row_bg,
                fg="#BFDBFE" if is_active else THEME["muted"],
                font=(FONT_FAMILY, 8), cursor="hand2", anchor="e"
            )
            lbl_hint.pack(side="right", padx=(6, 0))

        def _bind_row(widget, w_text=word, r=row, lw=lbl_word, lh=lbl_hint, act=is_active):
            widget.bind("<Button-1>", lambda _e: select_alternative(w_text))
            if not act:
                def _enter(_e):
                    r.config(bg=THEME["card_hover"])
                    lw.config(bg=THEME["card_hover"])
                    if lh:
                        lh.config(bg=THEME["card_hover"])

                def _leave(_e):
                    r.config(bg=THEME["chip_bg"])
                    lw.config(bg=THEME["chip_bg"])
                    if lh:
                        lh.config(bg=THEME["chip_bg"])

                widget.bind("<Enter>", _enter)
                widget.bind("<Leave>", _leave)

        _bind_row(row)
        _bind_row(lbl_word)
        if lbl_hint:
            _bind_row(lbl_hint)

    alts_frame.pack(fill="x", pady=(8, 0))


def speak_text_with_button(btn: SpeakerButton, text: str, lang_code: str):
    if not text or text == "..." or text.startswith(("خطأ:", "تنبيه:")):
        return
    speech.speak_async(
        text=text, lang=lang_code, slow=slow_mode.get(),
        on_start=lambda: root.after(0, lambda: (btn.set_playing(True), set_status("بينطق...", THEME["accent"]))),
        on_done=lambda: root.after(0, lambda: (btn.set_playing(False), set_status("جاهز", THEME["green"]))),
        on_error=lambda _m: root.after(0, lambda: (btn.set_playing(False), set_status("مشكلة صوت", THEME["red"]))),
    )


res_speaker.command = lambda: speak_text_with_button(res_speaker, current_result_text, current_result_lang)
orig_speaker.command = lambda: speak_text_with_button(orig_speaker, current_source_text, current_source_lang)

# --- الصف الخامس: شريط الأدوات السفلي ---
footer = tk.Frame(shell, bg=THEME["bg"])
footer.pack(fill="x")


def copy_translation():
    global last_text
    t = current_result_text
    if t and not t.startswith(("خطأ:", "تنبيه:")):
        last_text = t
        root.clipboard_clear()
        root.clipboard_append(t)
        copy_btn.config(text="✓ تم النسخ", bg=THEME["green"])
        root.after(1200, lambda: copy_btn.config(text="نسخ", bg=THEME["accent_dark"]))


copy_btn = tk.Button(
    footer, text="نسخ", command=copy_translation,
    bg=THEME["accent_dark"], fg="white", bd=0, cursor="hand2",
    font=(FONT_FAMILY, 8, "bold"), padx=10, pady=4
)
copy_btn.pack(side="right")


def make_pill_toggle(parent, text, var, on_color, callback=None):
    btn = tk.Button(
        parent, text=text, bd=0, cursor="hand2", font=(FONT_FAMILY, 8),
        padx=7, pady=4,
        bg=on_color if var.get() else THEME["btn_off"],
        fg="white" if var.get() else THEME["muted"],
    )

    def _toggle():
        v = not var.get()
        var.set(v)
        btn.config(bg=on_color if v else THEME["btn_off"], fg="white" if v else THEME["muted"])
        if callback:
            callback(v)

    btn.config(command=_toggle)
    return btn


make_pill_toggle(footer, "تلقائي", auto_clip_enabled, "#0F766E").pack(side="left", padx=(0, 4))
make_pill_toggle(
    footer, "نطق عربي", beginner_mode, "#B45309",
    lambda _v: (refresh_phonetic_display(), resize_to_fit())
).pack(side="left", padx=(0, 4))
make_pill_toggle(footer, "بطيء", slow_mode, "#4F46E5").pack(side="left")


def refresh_phonetic_display():
    if not beginner_mode.get():
        phonetic_box.pack_forget()
        return
    if current_result_text and not ARABIC_RE.search(current_result_text) and not current_result_text.startswith(("خطأ:", "تنبيه:")):
        ph = get_arabic_pronunciation(current_result_text, current_result_lang)
        if ph:
            phonetic_tag.config(text="النطق:")
            phonetic_lbl.config(text=ph)
            phonetic_box.pack(fill="x", pady=(8, 0), before=alts_frame if alts_frame.winfo_manager() else None)
            return
    if current_source_text and not ARABIC_RE.search(current_source_text):
        ph = get_arabic_pronunciation(current_source_text, current_source_lang)
        if ph:
            phonetic_tag.config(text="نطق الأصل:")
            phonetic_lbl.config(text=ph)
            phonetic_box.pack(fill="x", pady=(8, 0), before=alts_frame if alts_frame.winfo_manager() else None)
            return
    phonetic_box.pack_forget()


# ------------------------------------------------------------------------------
# عاشراً: تشغيل الميكروفون ورفع الصور
# ------------------------------------------------------------------------------
def on_mic_click():
    global is_listening
    if is_listening:
        return
    is_listening = True
    mic_btn.set_recording(True)
    set_status("اتكلم الآن...", THEME["red"])
    original_lbl.config(text="🎤 جاري الاستماع... اتكلم عربي أو إنجليزي")
    result_lbl.config(text="...", fg=THEME["muted"])
    phonetic_box.pack_forget()
    alts_frame.pack_forget()
    resize_to_fit()
    target_name = lang_var.get()
    mode = mic_mode_var.get()
    mode_hint = {"auto": "عربي أو إنجليزي", "ar": "عربي فقط", "en": f"{LANGS.get(target_name, ('','','إنجليزي'))[2]} فقط"}.get(mode, "عربي أو إنجليزي")
    original_lbl.config(text=f"🎤 جاري الاستماع ({mode_hint})...")

    def _worker():
        try:
            spoken = recognize_speech_auto(target_name, mic_mode=mode)
        except Exception as e:
            err_msg = str(e)

            def _show_err():
                global is_listening
                is_listening = False
                mic_btn.set_recording(False)
                set_status("تنبيه", THEME["amber_fg"])
                original_lbl.config(text="🎤 الميكروفون")
                result_lbl.config(text="تنبيه: " + err_msg, fg=THEME["amber_fg"], font=(FONT_FAMILY, 10, "bold"))
                resize_to_fit()

            root.after(0, _show_err)
            return

        def _after_spoken():
            global is_listening
            is_listening = False
            mic_btn.set_recording(False)
            result_lbl.config(font=(FONT_FAMILY, 15, "bold"))
            set_entry_text(spoken)
            threading.Thread(target=work, args=(spoken, target_name), daemon=True).start()

        root.after(0, _after_spoken)

    threading.Thread(target=_worker, daemon=True).start()


def on_image_click():
    global is_ocr_busy
    if is_ocr_busy:
        return
    was_top = bool(topmost_enabled.get())
    if was_top:
        root.attributes("-topmost", False)
    path = filedialog.askopenfilename(
        title="اختر صورة لترجمتها",
        filetypes=[("ملفات الصور", "*.png *.jpg *.jpeg *.bmp *.webp *.gif"), ("كل الملفات", "*.*")],
    )
    if was_top:
        root.attributes("-topmost", True)
    if not path:
        return

    filename = os.path.basename(path)
    is_ocr_busy = True
    img_btn.set_busy(True)
    set_status("بيقرأ الصورة...", THEME["purple"])
    original_lbl.config(text=f"📷 جاري استخراج النص من: {filename}")
    result_lbl.config(text="...", fg=THEME["muted"], font=(FONT_FAMILY, 15, "bold"))
    phonetic_box.pack_forget()
    alts_frame.pack_forget()
    resize_to_fit()
    target_name = lang_var.get()

    def _worker():
        try:
            extracted = extract_text_from_image(path, target_name)
        except Exception as e:
            err_msg = str(e)

            def _show_err():
                global is_ocr_busy
                is_ocr_busy = False
                img_btn.set_busy(False)
                set_status("تنبيه", THEME["amber_fg"])
                original_lbl.config(text=f"📷 {filename}")
                result_lbl.config(text="تنبيه: " + err_msg, fg=THEME["amber_fg"], font=(FONT_FAMILY, 10, "bold"))
                resize_to_fit()

            root.after(0, _show_err)
            return

        def _after_ocr():
            global is_ocr_busy
            is_ocr_busy = False
            img_btn.set_busy(False)
            result_lbl.config(font=(FONT_FAMILY, 15, "bold"))
            preview = extracted.replace("\n", " ")[:480]
            set_entry_text(preview)
            threading.Thread(target=work, args=(preview, target_name), daemon=True).start()

        root.after(0, _after_ocr)

    threading.Thread(target=_worker, daemon=True).start()


mic_btn.command = on_mic_click
img_btn.command = on_image_click

# ------------------------------------------------------------------------------
# حادي عشر: مكان النافذة وسحبها بالماوس
# ------------------------------------------------------------------------------
root.update_idletasks()
win_w = 380
win_h = max(root.winfo_reqheight(), 265)
x_pos = max(0, root.winfo_screenwidth() - win_w - 24)
y_pos = max(0, root.winfo_screenheight() - win_h - 60)
root.geometry(f"{win_w}x{win_h}+{x_pos}+{y_pos}")

drag = {"x": 0, "y": 0}
for w in (header, logo_canvas, title_lbl, status_lbl, lang_bar, result_card, orig_row, res_row, original_lbl, result_lbl, footer):
    w.bind("<ButtonPress-1>", lambda e: drag.update(x=e.x_root - root.winfo_x(), y=e.y_root - root.winfo_y()))
    w.bind("<B1-Motion>", lambda e: root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}"))


# ------------------------------------------------------------------------------
# ثاني عشر: الترجمة الأساسية + المعاني البديلة والـ Cache
# ------------------------------------------------------------------------------
cache = {}


def translate_rich(text: str, target: str = None):
    key = (text, target)
    if key in cache:
        return cache[key]

    is_ar = bool(ARABIC_RE.search(text))
    if is_ar:
        dst = LANGS[target or "الإنجليزية"]
        src_g, src_m, src_short = AR[0], AR[1], AR[2]
        badge = f"{src_short} ➔ {dst[2]}"
        out_src_lang, out_dst_lang = src_g, dst[0]
    else:
        dst = AR
        src_g = "auto"
        src_m = LANGS["الإنجليزية"][1]
        badge = f"تلقائي ➔ {dst[2]}"
        out_src_lang, out_dst_lang = "en", "ar"

    errors = []
    # المحاولة 1: Google Translate الغني (يجيب الترجمة + كل المعاني البديلة!)
    try:
        primary, detected, alts = fetch_google_rich_translation(text, src_g, dst[0])
        if primary:
            if src_g == "auto" and detected:
                out_src_lang = detected
            res = (primary, out_src_lang, out_dst_lang, badge, alts)
            cache[key] = res
            return res
    except Exception as e:
        errors.append(str(e)[:60])

    # المحاولة 2: deep_translator GoogleTranslator
    try:
        r = GoogleTranslator(source=src_g, target=dst[0]).translate(text)
        if r:
            res = (r, out_src_lang, out_dst_lang, badge, [])
            cache[key] = res
            return res
    except Exception as e:
        errors.append(str(e)[:60])

    # المحاولة 3: MyMemory (Fallback)
    try:
        from deep_translator import MyMemoryTranslator
        r = MyMemoryTranslator(source=src_m, target=dst[1]).translate(text)
        if r:
            res = (r, out_src_lang, out_dst_lang, badge, [])
            cache[key] = res
            return res
    except Exception as e:
        errors.append(str(e)[:60])

    raise Exception(" | ".join(errors) or "no result")


def work(text: str, target: str = None):
    root.after(0, lambda: set_status("بيترجم...", THEME["amber_fg"]))
    try:
        translated, s_lang, d_lang, badge, alts = translate_rich(text, target)
        err = False
    except Exception as e:
        translated = "خطأ: " + str(e)[:120]
        s_lang = "ar" if ARABIC_RE.search(text) else "en"
        d_lang = "en"
        badge = "تعذر الاتصال"
        alts = []
        err = True

    def show():
        global current_source_text, current_source_lang, current_result_text, current_result_lang, current_alternatives
        current_source_text = text
        current_source_lang = s_lang
        current_result_text = translated
        current_result_lang = d_lang
        current_alternatives = alts

        original_lbl.config(text=text)
        result_lbl.config(
            text=translated,
            fg=THEME["red"] if err else THEME["text"],
            font=(FONT_FAMILY, 15 if len(translated) < 60 else 12, "bold"),
        )
        dir_badge.config(text=badge)
        set_status("خطأ" if err else "جاهز", THEME["red"] if err else THEME["green"])
        render_alternatives(alts, active_text=translated)
        refresh_phonetic_display()
        resize_to_fit()

    root.after(0, show)


def translate_typed(_event=None):
    if _has_placeholder:
        return
    text = entry.get().strip()
    if text:
        threading.Thread(target=work, args=(text, lang_var.get()), daemon=True).start()


translate_btn.config(command=translate_typed)
entry.bind("<Return>", translate_typed)


# ------------------------------------------------------------------------------
# ثالث عشر: مراقبة الحافظة وتشغيل الشاشة الافتتاحية ثم المترجم
# ------------------------------------------------------------------------------
def check_clipboard():
    global last_text
    if auto_clip_enabled.get() and not is_listening and not is_ocr_busy:
        try:
            text = root.clipboard_get().strip()
        except tk.TclError:
            text = ""
        if text and text != last_text and len(text) < 500:
            last_text = text
            threading.Thread(target=work, args=(text,), daemon=True).start()
    root.after(500, check_clipboard)


def launch_main_app():
    root.deiconify()
    root.lift()
    root.attributes("-topmost", topmost_enabled.get())
    check_clipboard()


# تشغيل شاشة Welcome الصامتة بشخصية الذكاء الاصطناعي ثم فتح المترجم
WelcomeSplashScreen(root, on_finish=launch_main_app)
root.mainloop()