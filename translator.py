"""Har qanday tildan O'zbek tiliga tarjima (Deep-Translator orqali)"""

from typing import List
from speech_to_text import Segment
from deep_translator import GoogleTranslator

class Translator:
    def __init__(self):
        print("✅ Tarjima (Google) tayyor!")

    def translate_to_uzbek(self, text: str, source_lang: str) -> str:
        """Har qanday tildan o'zbek tiliga tarjima"""
        if not text.strip():
            return ""

        try:
            # Google Translate orqali to'g'ridan-to'g'ri tarjima
            # source_lang avtomatik aniqlanadi (auto)
            translated = GoogleTranslator(source='auto', target='uz').translate(text)
            return translated
        except Exception as e:
            print(f"⚠️ Tarjima xatosi: {e}")
            return text

    def translate_segments(self, segments: List[Segment]) -> List[dict]:
        """Barcha segmentlarni tarjima qilish"""
        print("\n🌐 Tarjima qilinmoqda...")
        translated = []

        for i, seg in enumerate(segments):
            uzbek_text = self.translate_to_uzbek(seg.text, seg.language)
            print(f"  [{seg.language}] {seg.text} -> [uz] {uzbek_text}")

            translated.append({
                "start": seg.start,
                "end": seg.end,
                "original_text": seg.text,
                "uzbek_text": uzbek_text,
                "speaker": seg.speaker,
                "language": seg.language
            })

        return translated
