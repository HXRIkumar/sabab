"""Everything the voice may say on a call back. Fixed wording: the model never writes a sentence for a customer.

The idea comes from my voice agent Kist: code decides what is said, a model only helps to understand the answer.
"""

HELLO = {
    "en": "Hello {name}. This is the assistant of Nakhla Bank. I'm a computer voice, and this call is recorded. Is now a good moment?",
    "ar": "مرحباً {name}. معك المساعد الآلي من بنك نخلة، والمكالمة مسجلة. هل الوقت مناسب؟",
    "hi": "नमस्ते {name}। मैं Nakhla Bank की computer आवाज़ हूँ, और ये call record हो रही है। क्या अभी बात कर सकते हैं?",
}
ASK = {
    "en": "You called us because {what}. We found the reason, and we changed it. Is it working for you now?",
    "ar": "اتصلت بنا لأن {what}. عرفنا السبب وغيرناه. هل انحلت المشكلة عندك؟",
    "hi": "आपने हमें call किया था क्योंकि {what}। हमने वजह ढूँढ ली और ठीक कर दी। क्या अब सब सही है?",
}
CLOSE = {
    "en": "Thank you. Then I'll close this now. Sorry that it took a call to find it.",
    "ar": "شكراً لك. سأغلق الموضوع الآن. نعتذر عن الإزعاج.",
    "hi": "धन्यवाद। मैं इसे अब बंद कर देती हूँ। तकलीफ़ के लिए माफ़ी।",
}
REOPEN = {
    "en": "Thank you for telling me. I'm opening it again right now, and a person will call you today. You don't have to explain it again.",
    "ar": "شكراً لأنك أخبرتني. سأفتح الموضوع من جديد الآن، وسيتصل بك موظف اليوم. لا تحتاج أن تشرح مرة ثانية.",
    "hi": "बताने के लिए धन्यवाद। मैं इसे अभी फिर से खोल रही हूँ, और आज एक इंसान आपको call करेगा। आपको दोबारा समझाना नहीं पड़ेगा।",
}
LATER = {
    "en": "Of course. I'll try again tomorrow. Goodbye.",
    "ar": "أكيد. سأتصل غداً. مع السلامة.",
    "hi": "ज़रूर। मैं कल फिर call करूँगी। नमस्ते।",
}
AGAIN = {
    "en": "Sorry, I want to be sure. Is the problem gone? Please say yes or no.",
    "ar": "عذراً، أريد أن أتأكد. هل انتهت المشكلة؟ نعم أو لا.",
    "hi": "माफ़ कीजिए, मैं पक्का करना चाहती हूँ। क्या problem खत्म हो गई? हाँ या नहीं।",
}
PERSON = {
    "en": "I'll pass you to a person. They already have your case in front of them.",
    "ar": "سأحولك إلى موظف، وملفك أمامه.",
    "hi": "मैं आपको एक इंसान से जोड़ती हूँ। आपकी file उनके सामने है।",
}
