"""The THIRD EXAM, for promises only. Written after the bigger model joined as a second look, before it ever ran on a bank."""

from sabab.world.words_second import CAUSES, EVERYDAY, GREET, MOOD, OPEN, TAIL, THANKS, TRAILS, UNSURE, VERIFIED, VERIFY  # noqa: F401

LOOK = dict(en=["Let me pull that up.", "I'm with you, just reading the notes."], ar=["خلني أطلع الملف.", "معاك، بس أقرا الملاحظات."], hi=["मैं file निकालती हूँ।", "सुन रही हूँ, बस notes पढ़ रही हूँ।"])
PROMISE = dict(
    en=["Leave this with me and I'll ring you {due}.", "The money goes back to you {due}, I've put it through as urgent.", "We'll get a manager to phone you {due}.", "I'm going to stay on this. {due_cap} you get an answer from me.", "It will be solved {due}, I'll see to that personally."],
    ar=["خلها علي وبتصل عليك {due}.", "الفلوس بترجع لك {due}، سجلتها مستعجلة.", "بنخلي المدير يكلمك {due}.", "أنا وراها. {due} يوصلك مني جواب.", "بتنحل {due}، وأنا المسؤول عنها."],
    hi=["ये मुझ पर छोड़िए, {due} मैं phone करूँगी।", "पैसे {due} वापस आ जाएँगे, मैंने urgent में डाल दिया है।", "हम manager से {due} आपको call करवाएँगे।", "मैं इस पर लगी रहूँगी। {due} आपको मुझसे जवाब मिलेगा।", "ये {due} हल हो जाएगा, मैं खुद देखूँगी।"])
NOT_PROMISE = dict(
    en=["Last month these took until {due}, who knows now.", "Have you tried logging in again {due}?", "It says here somebody spoke to you {due}, is that right?", "Our phones are open {due} as well.", "If nothing happens {due}, please ring us again."],
    ar=["الشهر الماضي كانت تاخذ {due}، الحين الله أعلم.", "جربت تدخل مرة ثانية {due}؟", "مكتوب هني إن أحد كلمك {due}، صح؟", "خطوطنا مفتوحة {due} بعد.", "إذا ما صار شي {due} اتصل علينا مرة ثانية."],
    hi=["पिछले महीने इसमें {due} लगे थे, अब का पता नहीं।", "क्या आपने {due} फिर से login करके देखा?", "यहाँ लिखा है किसी ने {due} आपसे बात की थी, सही है?", "हमारी lines {due} भी खुली हैं।", "अगर {due} कुछ न हो तो हमें दोबारा phone कीजिए।"])
SOLVED = dict(en=["Right, that's sorted. You're good to go.", "I pressed the button, it's active."], ar=["زين، انحلت. تقدر تستخدمها.", "ضغطت الزر، شغالة الحين."], hi=["बस, सुलझ गया। आप इस्तेमाल कर सकते हैं।", "मैंने button दबा दिया, चालू है।"])
BYE = dict(en=["All the best, and thanks for ringing.", "Cheers, bye now."], ar=["كل التوفيق، وشكراً على اتصالك.", "تصبح على خير."], hi=["All the best, call के लिए thanks।", "चलिए, bye।"])
