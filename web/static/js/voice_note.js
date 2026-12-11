// BioPrep-Voice 語音操作紀錄小元件空殼 (對應任務卡 4-3)
window.startVoiceNote = function (targetInputId) {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    alert("此瀏覽器尚未支援 Web Speech API，請改用 Chrome 或直接手動輸入紀錄。");
    return;
  }
  const rec = new SpeechRecognition();
  rec.lang = "zh-TW";
  rec.onresult = function (event) {
    const transcript = event.results[0][0].transcript;
    const el = document.getElementById(targetInputId);
    if (el && confirm("辨識結果：「" + transcript + "」\n確認寫入操作紀錄？（語音結果需人工核對）")) {
      el.value = (el.value ? el.value + "；" : "") + transcript;
    }
  };
  rec.start();
};
