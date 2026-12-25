"""Wording and causes of the DEV bank. I tune on this one. The sealed bank shares nothing with it.

Each cause: who it hits, what customers say (en, ar, hi), and the change the bank made that caused it.
Hinglish is written the way a speech service writes it: Hindi words in Devanagari, English words in Latin.
"""

CAUSES = [
    dict(id="chequebook", who={"city": "Ajman"}, label="Chequebook orders get lost",
         change="Chequebook printing for Ajman moved to a new print shop",
         en=["I ordered a chequebook {n} days ago and it never came.", "My chequebook request has disappeared, nobody can find the order.", "Where is my chequebook? I asked for it {n} days ago."],
         ar=["طلبت دفتر شيكات من {n} أيام وما وصلني شي.", "طلب دفتر الشيكات ضاع، محد يعرف وينه."],
         hi=["मैंने {n} दिन पहले chequebook order की थी, अभी तक नहीं मिली।", "मेरी chequebook की request गायब हो गई है।"]),
    dict(id="password", who={"phone": "iPhone"}, label="The app refuses the right password",
         change="New password rules in the iPhone app, version 6.9",
         en=["The app says my password is wrong but it is the right one.", "I am locked out of the app since the update, it refuses my password.", "It asks me for a new password every single time I open the app."],
         ar=["التطبيق يقول كلمة السر غلط وهي صح.", "من بعد ال update التطبيق ما يقبل ال password."],
         hi=["App बोलता है password गलत है, लेकिन password सही है।", "Update के बाद app मेरा password नहीं ले रहा।"]),
    dict(id="instalment", who={"segment": "salary"}, label="Loan instalment taken twice",
         change="Loan collection for salary accounts moved to a new nightly run",
         en=["You took my loan instalment twice this month.", "Two instalments left my account on the same day.", "My loan payment of {amt} dirhams was deducted two times."],
         ar=["خصمتوا قسط القرض مرتين هالشهر.", "القسط انسحب من حسابي مرتين في نفس اليوم."],
         hi=["मेरी loan की EMI इस महीने दो बार कट गई।", "एक ही दिन में दो बार instalment कट गया account से।"]),
    dict(id="appointment", who={"city": "Fujairah"}, label="Branch appointments cancelled at the door",
         change="Branch appointments in Fujairah moved to a new booking page",
         en=["I had an appointment at the branch and they told me it does not exist.", "They cancelled my branch appointment when I was already there.", "I booked a time at the branch and nobody knew about it."],
         ar=["كان عندي موعد في الفرع وقالوا ما في موعد باسمي.", "رحت الفرع على الموعد ولقيته ملغي."],
         hi=["Branch में मेरा appointment था, वहाँ बोले कि कोई booking नहीं है।", "मैं branch पहुँचा तो appointment cancel कर दिया।"]),
    dict(id="abroad", who={"card": "credit"}, label="Card refused outside the country",
         change="Stricter fraud rule for credit cards used abroad",
         en=["My card gets refused in every shop, I am travelling right now.", "I am abroad and the card does not work anywhere.", "The hotel could not charge my card, it was declined three times."],
         ar=["أنا مسافر والبطاقة تنرفض في كل مكان.", "البطاقة ما تشتغل برا الدولة، انرفضت في الفندق."],
         hi=["मैं बाहर travel कर रहा हूँ और card हर जगह decline हो रहा है।", "Hotel में card तीन बार decline हो गया।"]),
    dict(id="frozen", who={"segment": "business"}, label="Accounts blocked over an old ID copy",
         change="Business accounts with an old ID copy are now blocked automatically",
         en=["My account is blocked because of an ID copy I already sent.", "You froze my account and say my ID is old, but I renewed it.", "I cannot pay anyone, the account is frozen over some document."],
         ar=["حسابي موقوف بسبب صورة الهوية وأنا مرسلها.", "جمدتوا الحساب وتقولون الهوية قديمة."],
         hi=["मेरा account block है ID copy की वजह से, जबकि मैं भेज चुका हूँ।", "Account freeze कर दिया, बोलते हैं ID पुरानी है।"]),
    dict(id="chatbot", who={"lang": "ar"}, label="The chat helper doesn't understand Arabic",
         change="New chat helper switched on for Arabic",
         en=["The chat in the app does not understand Arabic at all.", "I write in Arabic and the chat answers something else."],
         ar=["المساعد في الشات ما يفهم عربي أبداً.", "أكتب بالعربي والشات يرد علي بكلام ثاني.", "الشات الجديد يعيد نفس الجواب وما يفهم سؤالي."],
         hi=["Chat Arabic नहीं समझता।"]),
    dict(id="settlement", who={"phone": "Android"}, label="Phone payments fail at the till",
         change="Tap-to-pay on Android switched to a new wallet service",
         en=["Paying with my phone stopped working at the till.", "Tap to pay fails in every shop since this week.", "My phone payment gets an error at the cashier."],
         ar=["الدفع بالجوال ما يشتغل عند الكاشير.", "ال tap بالموبايل يعطي error في كل محل."],
         hi=["Phone से payment counter पर fail हो रहा है।", "Tap to pay इस हफ्ते से काम नहीं कर रहा।"]),
    dict(id="online_off", who={"segment": "student"}, label="Online payments switched off",
         change="Online payments are now off by default on student cards",
         en=["I cannot pay online with my card any more.", "Every website refuses my card since this week.", "Online shopping stopped working on my card."],
         ar=["ما أقدر أدفع اونلاين بالبطاقة.", "كل المواقع ترفض البطاقة من هالأسبوع."],
         hi=["मेरा card online payment के लिए काम नहीं कर रहा।", "हर website पर card reject हो रहा है।"]),
    dict(id="manager", who={"segment": "premium"}, label="Personal banker never answers",
         change="Personal bankers for premium clients were regrouped into new teams",
         en=["My personal banker does not answer for {n} days now.", "I had a relationship manager and now nobody picks up.", "Nobody told me my banker changed, and the new one never replies."],
         ar=["مدير حسابي ما يرد علي من {n} أيام.", "كان عندي مدير علاقة والحين محد يرد."],
         hi=["मेरा relationship manager {n} दिन से जवाब नहीं दे रहा।", "Personal banker बदल गया और नया वाला phone नहीं उठाता।"]),
    dict(id="deposit", who={"city": "Al Ain"}, label="Cash put in the machine doesn't show up",
         change="Cash deposit machines in Al Ain got a new counting unit",
         en=["I put {amt} dirhams in the deposit machine and it is not in my account.", "The cash I deposited at the machine is missing.", "The machine took my money and the balance did not change."],
         ar=["حطيت {amt} درهم في جهاز الإيداع وما نزلت في الحساب.", "المكينة خذت الفلوس والرصيد نفسه."],
         hi=["Deposit machine में {amt} dirham डाले, account में नहीं आए।", "Machine ने पैसे ले लिए लेकिन balance नहीं बदला।"]),
    dict(id="alerts", who={"network": "Network A"}, label="Payment alerts stopped coming",
         change="Payment alerts for Network A numbers moved to a new message route",
         en=["I no longer get a message when my card is used.", "The payment alerts stopped, I saw a charge by accident.", "No text message comes after I pay, for {n} days now."],
         ar=["ما عادت توصلني رسالة لما أستخدم البطاقة.", "رسائل العمليات توقفت من {n} أيام."],
         hi=["Card use करने पर message आना बंद हो गया।", "{n} दिन से कोई payment alert नहीं आया।"]),
]

# Loud, and harmless. Many people call, nobody is unhappy.
TRAILS = [
    dict(id="logo", label="Questions about the new card design", change="New design for all cards announced",
         en=["I saw the new card design, can I get one?", "When do I get the card with the new design?"],
         ar=["شفت التصميم الجديد للبطاقة، أقدر أحصل عليها؟", "متى توصلني البطاقة بالشكل الجديد؟"], hi=["नया card design देखा, मुझे मिल सकता है क्या?", "नए design वाला card कब मिलेगा?"]),
    dict(id="holiday", label="Opening hours in the holiday", change="Holiday opening hours published",
         en=["Are the branches open during the holiday?", "What are your opening hours next week in the holiday?"],
         ar=["الفروع مفتوحة في الإجازة؟", "كم الدوام في إجازة العيد؟"], hi=["Holiday में branch खुली रहेगी क्या?", "छुट्टी में timing क्या है?"]),
    dict(id="offer", label="Questions about the cashback offer", change="Cashback offer launched for everyone",
         en=["How do I join the cashback offer?", "I got a message about cashback, does it count for me?"],
         ar=["كيف أشترك في عرض الكاش باك؟", "وصلتني رسالة عن الكاش باك، يشملني؟"], hi=["Cashback offer में कैसे join करूँ?", "Cashback का message आया, मेरे लिए है क्या?"]),
]

# What people always call about. kind: calm, or sore (scores low every week, so it explains no fall).
EVERYDAY = [
    dict(id="balance", kind="calm", en=["Can you check a payment of {amt} dirhams from yesterday?", "I want to know if a transfer arrived."], ar=["ممكن تشيك على دفعة {amt} درهم من أمس؟", "أبغى أعرف إذا الحوالة وصلت."], hi=["कल की {amt} dirham की payment check कर दीजिए।", "Transfer आ गया क्या, ये जानना था।"]),
    dict(id="address", kind="calm", en=["I moved house and need to change my address.", "Please update my address, I live somewhere else now."], ar=["نقلت بيت وأبغى أغير العنوان.", "أبغى أحدث عنواني."], hi=["मैंने घर बदला है, address update करना है।", "नया address डालना है account में।"]),
    dict(id="limit", kind="calm", en=["Can I raise the limit on my card?", "I need a higher card limit for a trip."], ar=["أقدر أرفع حد البطاقة؟", "أحتاج حد أعلى للبطاقة عشان السفر."], hi=["Card की limit बढ़ानी है।", "Trip के लिए ज़्यादा limit चाहिए।"]),
    dict(id="statement", kind="calm", en=["I need a statement for the last six months.", "Can you send me my account statement?"], ar=["أبغى كشف حساب لآخر ست شهور.", "ممكن ترسلون لي كشف الحساب؟"], hi=["पिछले छह महीने का statement चाहिए।", "Account statement भेज दीजिए।"]),
    dict(id="lost", kind="calm", en=["I lost my card, please stop it.", "My wallet is gone, block my card please."], ar=["ضاعت بطاقتي، وقفوها لو سمحت.", "محفظتي ضاعت، أبغى أوقف البطاقة."], hi=["मेरा card खो गया, block कर दीजिए।", "Wallet गुम हो गया, card बंद करना है।"]),
    dict(id="open", kind="calm", en=["I want to open an account for my daughter.", "What do I need to open a second account?"], ar=["أبغى أفتح حساب لبنتي.", "شو المطلوب عشان أفتح حساب ثاني؟"], hi=["बेटी के लिए account खोलना है।", "दूसरा account खोलने के लिए क्या चाहिए?"]),
    dict(id="loan", kind="calm", en=["How much can I borrow for a car?", "I would like to know the rate for a car loan."], ar=["كم أقدر آخذ قرض سيارة؟", "كم الفائدة على قرض السيارة؟"], hi=["Car के लिए कितना loan मिल सकता है?", "Car loan का rate क्या है?"]),
    dict(id="hold", kind="sore", label="Long waiting time on the phone", en=["I waited {n} minutes before someone picked up.", "Your waiting music played for {n} minutes, that is too long."], ar=["انتظرت {n} دقيقة لين رد علي أحد.", "الانتظار على الخط {n} دقيقة، وايد طويل."], hi=["{n} minute wait करने के बाद किसी ने phone उठाया।", "{n} minute तक music सुनता रहा, बहुत लंबा wait है।"]),
    dict(id="atm", kind="sore", label="Cash machine gave no cash", en=["The cash machine did not give the money but took it from my account.", "The ATM gave me nothing and I was charged."], ar=["الصراف ما عطاني الفلوس وانخصمت من الحساب.", "ال ATM ما طلع فلوس وانخصم المبلغ."], hi=["ATM से पैसे नहीं निकले लेकिन account से कट गए।", "ATM ने cash नहीं दिया और amount कट गया।"]),
    dict(id="merchant", kind="sore", label="A shop charged the card twice", en=["A shop charged me and I never bought anything there.", "There is a charge of {amt} dirhams I do not know."], ar=["في محل خصم علي وأنا ما اشتريت شي.", "في عملية {amt} درهم ما أعرفها."], hi=["एक shop ने charge किया, मैंने कुछ खरीदा ही नहीं।", "{amt} dirham का एक charge है जो मेरा नहीं है।"]),
]

OPEN = dict(en=["Hello.", "Hi, good morning.", "Yes, hello, listen.", ""], ar=["السلام عليكم.", "مرحبا، صباح الخير.", "هلا، اسمعني.", ""], hi=["Hello.", "हाँ, नमस्ते।", "जी सुनिए।", ""])
GREET = dict(en=["Good morning, you are speaking with {agent}. How can I help?", "Thank you for calling, this is {agent}. What can I do for you?"], ar=["صباح الخير، معاك {agent}. كيف أقدر أساعدك؟", "حياك الله، معاك {agent}. تفضل."], hi=["Good morning, मैं {agent} बोल रही हूँ। बताइए क्या help करूँ?", "Call करने के लिए धन्यवाद, मैं {agent}। बताइए।"])
VERIFY = dict(en=["May I have the last four digits of your card?", "Can you confirm your date of birth, please?"], ar=["ممكن آخر أربع أرقام من البطاقة؟", "ممكن تأكد لي تاريخ الميلاد؟"], hi=["Card के last four digits बताइए।", "Date of birth confirm कर दीजिए।"])
VERIFIED = dict(en=["Yes, it is {d4}.", "Sure. {d4}."], ar=["إي، {d4}.", "أكيد، {d4}."], hi=["जी, {d4}।", "हाँ, {d4}।"])
LOOK = dict(en=["Thank you. Let me look at this for you.", "One moment, I am opening your file."], ar=["شكراً. خلني أشوف الموضوع.", "لحظة، أفتح ملفك."], hi=["धन्यवाद, मैं देखती हूँ।", "एक minute, आपकी file खोल रही हूँ।"])
MOOD = dict(en=["No, this is not okay. I have called about this before.", "Honestly I am tired of this. Every time I hear something else.", "I am really angry now. Do you know how much time I lost?"], ar=["لا، هالشي ما يصير. اتصلت قبل عن نفس الموضوع.", "والله تعبت منكم. كل مرة كلام غير.", "أنا زعلان وايد. ضيعتوا وقتي."], hi=["नहीं, ये ठीक नहीं है। मैं पहले भी call कर चुका हूँ।", "सच में थक गया हूँ। हर बार अलग बात बोलते हैं।", "मुझे अब बहुत गुस्सा आ रहा है। कितना time waste हुआ।"])
PROMISE = dict(
    en=["I will call you back {due} myself.", "We will sort this out {due}, you have my word.", "Our team will send it to you {due}.", "You will hear from us {due}."],
    ar=["راح أتصل فيك {due} بنفسي.", "راح نحل الموضوع {due} إن شاء الله.", "الفريق بيرسلها لك {due}.", "بنرد عليك {due}."],
    hi=["मैं खुद आपको {due} call करूँगी।", "हम ये {due} ठीक कर देंगे।", "हमारी team आपको {due} भेज देगी।", "आपको {due} हमारी तरफ से जवाब मिलेगा।"])
NOT_PROMISE = dict(
    en=["Normally this takes {due}, but I cannot say for sure.", "You can visit the branch {due} if you like.", "If you send the form {due}, somebody can look at it.", "I am afraid I cannot promise anything here."],
    ar=["عادة ياخذ {due}، بس ما أقدر أأكد.", "تقدر تزور الفرع {due} لو تحب.", "إذا أرسلت النموذج {due} ممكن أحد يشوفه.", "للأسف ما أقدر أوعدك بشي."],
    hi=["Normally इसमें {due} लगता है, पर मैं पक्का नहीं बोल सकती।", "आप चाहें तो {due} branch जा सकते हैं।", "अगर आप form {due} भेजें तो कोई देख सकता है।", "माफ़ कीजिए, मैं कोई वादा नहीं कर सकती।"])
SOLVED = dict(en=["That is done now. You will see it in the app.", "All set, I have changed it for you."], ar=["تم الحين. بتشوفه في التطبيق.", "خلاص، غيرته لك."], hi=["हो गया, app में दिख जाएगा।", "कर दिया है, अब सब ठीक है।"])
THANKS = dict(en=["Great, thank you so much.", "Perfect, thanks."], ar=["ممتاز، شكراً جزيلاً.", "تمام، مشكور."], hi=["बहुत अच्छा, thank you।", "ठीक है, धन्यवाद।"])
UNSURE = dict(en=["Okay. I hope so.", "Fine. We will see."], ar=["طيب. إن شاء الله.", "زين. بنشوف."], hi=["ठीक है। देखते हैं।", "चलिए, उम्मीद है।"])
BYE = dict(en=["Have a good day.", "Goodbye."], ar=["مع السلامة.", "يومك سعيد."], hi=["आपका दिन अच्छा रहे।", "नमस्ते।"])
TAIL = dict(en=["", "", "I have been a customer for {n} years.", "Can you help me with that?"], ar=["", "", "أنا عميل عندكم من {n} سنين.", "ممكن تساعدني؟"], hi=["", "", "मैं {n} साल से customer हूँ।", "Please help कीजिए।"])
