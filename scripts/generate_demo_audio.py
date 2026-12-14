"""Generate offline audio for a synthetic sample using static text only.

Running this build-time script contacts Google's gTTS service. It must never be
imported or called by the application at request time.
"""
from pathlib import Path

from gtts import gTTS


OUTPUT = Path(__file__).resolve().parents[1] / "web" / "audio"
SAMPLE_LINES = {
    "hi": {
        "recruitment_fee": "आपने बताया कि आपने नौकरी पाने के लिए भर्ती शुल्क दिया। यह बात दस्तावेज़ से सत्यापित नहीं है। अपनी रसीदें रखें और MOHRE से संपर्क करें।",
        "salary_mismatch": "दस्तावेज़ में वेतन की रकमों का मेल नहीं है। अपने अनुबंध और वेतन पर्चियों की तुलना करें।",
        "gratuity": "ग्रेच्युटी का अनुमान मूल वेतन 2500 दिरहम के आधार पर है। यह केवल अनुमान है।",
    },
    "ur": {
        "recruitment_fee": "آپ نے بتایا کہ آپ نے ملازمت حاصل کرنے کے لیے بھرتی کی فیس ادا کی۔ اس بات کی دستاویز سے تصدیق نہیں ہوئی۔ اپنی رسیدیں محفوظ رکھیں اور MOHRE سے رابطہ کریں۔",
        "salary_mismatch": "دستاویز میں تنخواہ کی رقمیں آپس میں نہیں ملتیں۔ اپنے معاہدے اور تنخواہ کی رسیدوں کا موازنہ کریں۔",
        "gratuity": "گریجویٹی کا اندازہ بنیادی تنخواہ 2500 درہم کی بنیاد پر ہے۔ یہ صرف ایک اندازہ ہے۔",
    },
}


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for lang, entries in SAMPLE_LINES.items():
        tld = "com" if lang == "hi" else "com.pk"
        for key, text in entries.items():
            gTTS(text=text, lang=lang, tld=tld, slow=False).save(str(OUTPUT / f"{lang}-{key}.mp3"))
    print(f"Generated {sum(map(len, SAMPLE_LINES.values()))} static sample MP3 files in {OUTPUT}.")


if __name__ == "__main__":
    main()
