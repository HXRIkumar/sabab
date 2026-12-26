"""The SECOND EXAM. The first exam showed that the reader listed too many promises. Before I looked at which ones, I wrote
these lines, new for every turn of the call except the problem itself, and stored their fingerprint. Run once, after the fix.
"""

from sabab.world.words_sealed import CAUSES, EVERYDAY, TRAILS  # noqa: F401  the problems stay, everything around them is new

OPEN = dict(en=["Hey, good evening.", "Is this customer service?", "Yes, hi, I hope you can help.", ""], ar=["يا هلا.", "هذا خدمة العملاء؟", "السلام عليكم ورحمة الله.", ""], hi=["Good evening जी।", "Customer service है क्या?", "हाँ hello, मदद चाहिए थी।", ""])
GREET = dict(en=["Hello and thanks for waiting, {agent} here.", "You've reached Nakhla Bank. I'm {agent}, go ahead."], ar=["هلا فيك، {agent} من بنك نخلة.", "شكراً على انتظارك، معك {agent}، كيف أساعد؟"], hi=["Hello, इंतज़ार के लिए शुक्रिया, मैं {agent}।", "Nakhla Bank, {agent} बात कर रही हूँ, बताइए क्या हुआ।"])
VERIFY = dict(en=["Which four numbers does your card end with?", "And your date of birth is?"], ar=["البطاقة تنتهي بأي أربع أرقام؟", "وتاريخ ميلادك؟"], hi=["Card किन चार numbers पर खत्म होता है?", "और आपकी जन्म तारीख?"])
VERIFIED = dict(en=["Let me see... {d4}.", "That would be {d4}."], ar=["لحظة... {d4}.", "الأرقام {d4}."], hi=["एक second... {d4}।", "वो {d4} है।"])
LOOK = dict(en=["Right, I have it on my screen.", "Bear with me, the system is loading."], ar=["زين، طلع عندي على الشاشة.", "اصبر علي شوي، النظام يحمل."], hi=["हाँ, screen पर आ गया।", "ज़रा रुकिए, system load हो रहा है।"])
MOOD = dict(en=["Do you have any idea how annoying this is?", "I've had enough. Two calls last week, and here we are again.", "That's not an answer. I'm really disappointed in you.", "Seriously? My neighbour told me to leave this bank and he was right."],
            ar=["تدري شكثر هالشي يقهر؟", "كافي. مكالمتين الأسبوع الماضي ورجعنا لنفس النقطة.", "هذا مب جواب. خيبتوا ظني.", "جد؟ جاري قال لي اترك هالبنك وكان معاه حق."],
            hi=["पता है ये कितना परेशान करने वाला है?", "बस, अब बहुत हो गया। पिछले हफ्ते दो call, और फिर वहीं के वहीं।", "ये कोई जवाब नहीं है। बहुत निराश किया आपने।", "सच में? पड़ोसी ने कहा था ये bank छोड़ दो, सही कहा था।"])
PROMISE = dict(
    en=["Okay, I'm taking this on. Expect a call from me {due}.", "I'll have it sorted for you {due}.", "Our specialist is going to look into it and get back to you {due}.", "We're refunding this, it reaches you {due}.", "You have my word, {due} this is behind you.", "I will chase the team and let you know {due}."],
    ar=["طيب، أنا ماسك الموضوع وبكلمك {due}.", "بخلصها لك {due}.", "المختص عندنا بيراجعها ويرد عليك {due}.", "بنرجع لك المبلغ {due}.", "وعد مني، {due} تكون منتهية.", "راح أتابع مع الفريق وأخبرك {due}."],
    hi=["ठीक है, ये मैं देखती हूँ। {due} मेरा call आएगा।", "मैं {due} इसे निपटा दूँगी।", "हमारे specialist देखकर {due} आपको बताएँगे।", "हम पैसे लौटा रहे हैं, {due} आपको मिल जाएँगे।", "मेरा वादा है, {due} ये हो जाएगा।", "मैं team के पीछे लगूँगी और {due} आपको खबर दूँगी।"])
NOT_PROMISE = dict(
    en=["In my experience it shows up {due}, but don't hold me to it.", "The other department works on these {due}, I have no influence there.", "Would you like to come by {due}?", "You were supposed to get it {due}, that's what I see here.", "Some people had this fixed {due}, others are still waiting.", "Nobody here can tell you when, I'm sorry."],
    ar=["حسب خبرتي يطلع {due}، بس لا تعتمد علي.", "القسم الثاني يشتغل عليها {due}، ما لي يد فيها.", "تحب تمر علينا {due}؟", "كان المفروض توصلك {due}، هذا اللي أشوفه.", "ناس انحلت مشكلتهم {due} وناس لين الحين تنتظر.", "محد هنا يقدر يقول لك متى، آسفة."],
    hi=["मेरे अनुभव में ये {due} आ जाता है, पर मुझ पर मत जाइए।", "दूसरा department इन पर {due} काम करता है, मेरे हाथ में नहीं।", "क्या आप {due} आना चाहेंगे?", "ये आपको {due} मिलना चाहिए था, मुझे यही दिख रहा है।", "कुछ लोगों का {due} ठीक हुआ, कुछ अभी wait कर रहे हैं।", "कब होगा, ये यहाँ कोई नहीं बता सकता, sorry।"])
SOLVED = dict(en=["There, I switched it over while we talked.", "It's already taken care of. Anything else?", "Good news, that went through."], ar=["بس، بدلته وإحنا نتكلم.", "انتهى الموضوع. شي ثاني؟", "أبشر، مشت العملية."], hi=["लीजिए, बात करते करते बदल दिया।", "ये तो हो चुका है। और कुछ?", "अच्छी खबर, काम पूरा हुआ।"])
THANKS = dict(en=["Wow, okay, thanks a lot!", "You're a star, thank you."], ar=["يا سلام، مشكورة وايد.", "كفو، شكراً."], hi=["वाह, बहुत बहुत शुक्रिया!", "आप तो कमाल हैं, thanks।"])
UNSURE = dict(en=["If you say so.", "Right. I'm writing that down."], ar=["دامك تقول.", "زين، بكتبها عندي."], hi=["आप कहते हैं तो ठीक।", "अच्छा, लिख लेता हूँ।"])
BYE = dict(en=["Nakhla Bank wishes you a nice evening.", "Speak soon, bye bye."], ar=["بنك نخلة يتمنى لك مساء سعيد.", "إلى اللقاء."], hi=["Nakhla Bank की तरफ से शुभ संध्या।", "फिर मिलेंगे, bye bye।"])
TAIL = dict(en=["", "", "What is going on there?", "My wife is asking me every day."], ar=["", "", "شو السالفة؟", "زوجتي تسألني كل يوم."], hi=["", "", "ये हो क्या रहा है?", "घर वाले रोज़ पूछते हैं।"])
