/* Browser-only speech helpers. Only locally installed voices are eligible. */
(function (root) {
  const VOICE_LANG = { en: "en-IN", hi: "hi-IN", ur: "ur-PK" };
  const MESSAGES = {
    en: { unavailable: "Speech playback is not available in this browser.", missing: "No locally installed English voice is available." },
    hi: { unavailable: "इस ब्राउज़र में आवाज़ चलाने की सुविधा उपलब्ध नहीं है।", missing: "इस डिवाइस में हिन्दी की स्थानीय आवाज़ उपलब्ध नहीं है।" },
    ur: { unavailable: "اس براؤزر میں آواز چلانے کی سہولت دستیاب نہیں ہے۔", missing: "اس ڈیوائس میں اردو کی مقامی آواز دستیاب نہیں ہے۔" },
  };
  function chooseVoice(voices, lang) {
    const code = VOICE_LANG[lang] || VOICE_LANG.en;
    const voice = (voices || []).find(item => item.localService === true && String(item.lang || "").toLowerCase().replace("_", "-").startsWith(code.toLowerCase()));
    return { lang: code, voice: voice || null };
  }
  function speak(text, lang, unavailable, onend) {
    if (!root.speechSynthesis || typeof root.SpeechSynthesisUtterance !== "function") {
      unavailable((MESSAGES[lang] || MESSAGES.en).unavailable);
      return false;
    }
    const choice = chooseVoice(root.speechSynthesis.getVoices(), lang);
    if (!choice.voice) {
      unavailable((MESSAGES[lang] || MESSAGES.en).missing);
      return false;
    }
    const utterance = new root.SpeechSynthesisUtterance(text);
    utterance.lang = choice.lang;
    utterance.voice = choice.voice;
    utterance.onend = onend || null;
    root.speechSynthesis.speak(utterance);
    return true;
  }
  const api = { chooseVoice, speak };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.WorkRightVoice = api;
})(typeof window !== "undefined" ? window : globalThis);
