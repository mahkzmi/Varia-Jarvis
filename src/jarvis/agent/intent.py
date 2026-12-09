"""Conservative multilingual intent detection for the initial MVP."""
import re

INTENTS = {
    "irrigation_advice": [r"when.*irrigat", r"how much water", r"irrigation advice", r"آبیاری.*(کی|چه وقت|چقدر)", r"کی.*آبیاری", r"چه مقدار آب", r"برنامه آبیاری"],
    "etc": [r"etc", r"crop evapotranspiration", r"مصرف آب گیاه", r"تبخیر.?تعرق گیاه"],
    "soil_status": [r"soil moisture", r"depletion", r"رطوبت خاک", r"تخلیه رطوبتی", r"وضعیت خاک"],
    "profile_update": [r"my farm", r"farm profile", r"مشخصات مزرعه", r"مزرعه من", r"ثبت مزرعه"],
    "help": [r"^help$", r"^سلام$", r"^hi$", r"^hello$", r"راهنما", r"چه کار", r"کمک"],
}

def detect_intent(text: str) -> str:
    normalized = text.lower().strip()
    for intent, patterns in INTENTS.items():
        if any(re.search(p, normalized) for p in patterns):
            return intent
    return "unknown"
