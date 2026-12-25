"""Wording and causes of the SEALED bank. Written before tuning, not read while tuning, run once at the end.

Other causes, other false trails, other sentences than the dev bank.
"""

CAUSES = [
    dict(id="courier", who={"city": "Sharjah"}, label="New cards don't arrive",
         change="Card delivery in Sharjah moved to a new courier",
         en=["I have been waiting {n} days for my card and nothing has come.", "My new card was supposed to be here last week. It still isn't.", "Nobody delivered my card. The tracking link shows nothing."],
         ar=["صار لي {n} يوم أنتظر البطاقة وما وصلت.", "البطاقة الجديدة لين الحين ما وصلتني، والمفروض وصلت الأسبوع اللي طاف."],
         hi=["मैं {n} दिन से अपने card का wait कर रहा हूँ, अभी तक नहीं आया।", "नया card पिछले हफ्ते आना था, अभी तक delivery नहीं हुई।"]),
    dict(id="code", who={"network": "Network B"}, label="The login code never comes",
         change="Text messages to Network B numbers go through a new provider",
         en=["The code you send me to log in never arrives.", "I press send code again and again and I get no message.", "I can't pay because the one-time code does not reach my phone."],
         ar=["الرمز اللي ترسلونه للدخول ما يوصلني.", "أضغط إرسال ال OTP وما يوصل شي على الجوال."],
         hi=["Login के लिए OTP आता ही नहीं है।", "बार बार code भेजने को बोलता हूँ, फिर भी OTP phone पर नहीं पहुँचता।"]),
    dict(id="salary_late", who={"segment": "salary"}, label="Salary shows up late",
         change="Salary payments are now processed at noon instead of at night",
         en=["My salary is not in my account and everyone else at work already has it.", "Payday was this morning and there is still no salary.", "My pay used to be there when I woke up. Now it is missing."],
         ar=["الراتب ما نزل وكل زملائي استلموا.", "اليوم يوم الراتب ولين الحين ما نزل شي."],
         hi=["मेरी salary अभी तक नहीं आई, office में सबको मिल गई।", "आज payday है और account में salary नहीं दिख रही।"]),
    dict(id="face", who={"phone": "Android"}, label="The app closes at the face scan",
         change="App version 7.2 released for Android",
         en=["The app shuts down when it wants to scan my face.", "I look into the camera, the screen goes black and I am out of the app.", "Face scan crashes, so I cannot get into my account."],
         ar=["التطبيق يسكر أول ما يوصل بصمة الوجه.", "أفتح الكاميرا عشان ال face scan والتطبيق يطلعني برا."],
         hi=["Face scan पर आते ही app बंद हो जाता है।", "Camera खुलता है, screen black होती है और app crash हो जाता है।"]),
    dict(id="refund", who={"card": "credit"}, label="Refunds are stuck",
         change="Refunds on credit cards now need a second signature",
         en=["The shop sent my refund {n} days ago and you still have not put it on my card.", "I am waiting for {amt} dirhams back and nobody can tell me where they are.", "My refund is stuck with you, the airline showed me the proof."],
         ar=["المحل رجع لي الفلوس من {n} يوم وأنتم ما نزلتوها على البطاقة.", "أنتظر استرجاع {amt} درهم ومحد يعرف وينها."],
         hi=["Shop ने {n} दिन पहले refund कर दिया, आपने card में अभी तक नहीं डाला।", "मेरा {amt} dirham का refund अटका हुआ है, कोई बता नहीं रहा कहाँ है।"]),
    dict(id="menu", who={"lang": "ar"}, label="The phone menu goes in circles",
         change="New phone menu for Arabic callers",
         en=["I press the number for a person and the menu starts again.", "Your phone menu goes round in circles in Arabic."],
         ar=["القائمة الصوتية تلف وتدور وما توصلني لأي موظف.", "أضغط رقم الموظف وترجع القائمة من البداية.", "اتصلت أربع مرات والرد الآلي يعيد نفس الخيارات."],
         hi=["Phone menu घूम घूम कर वहीं आ जाता है।"]),
    dict(id="papers", who={"segment": "business"}, label="Supplier payments held for papers",
         change="Extra invoice check added for business transfers",
         en=["My payment to a supplier is on hold because you want more papers.", "You ask for an invoice for every transfer, my supplier is still not paid.", "The transfer for my shop has been held for {n} days."],
         ar=["حوالة المورد معلقة لأنكم تبون أوراق زيادة.", "كل تحويل للشركة تطلبون له فاتورة، والمورد ما استلم."],
         hi=["Supplier की payment hold पर है क्योंकि आपको और papers चाहिए।", "हर transfer पर invoice माँगते हैं, supplier को पैसे नहीं मिले।"]),
    dict(id="fee", who={"segment": "student"}, label="Students charged a low balance fee",
         change="The minimum balance fee now also applies to student accounts",
         en=["You took {amt} dirhams because my balance is low, I am a student.", "There is a new fee on my student account that was never there.", "Why do I pay a penalty for having little money in the account?"],
         ar=["خصمتوا {amt} درهم لأن رصيدي قليل وأنا طالب.", "في رسوم جديدة على حساب الطلبة ما كانت موجودة."],
         hi=["Balance कम होने पर {amt} dirham काट लिए, मैं student हूँ।", "Student account पर ये नई fee कहाँ से आ गई?"]),
    dict(id="swallow", who={"city": "Al Ain"}, label="Cash machines keep the card",
         change="Cash machines in Al Ain got new software",
         en=["The machine swallowed my card and did not give it back.", "Your cash machine kept my card this morning.", "My card is stuck inside the ATM, the screen just froze."],
         ar=["المكينة بلعت بطاقتي وما رجعتها.", "الصراف سحب البطاقة والشاشة علقت."],
         hi=["Machine ने मेरा card अंदर ही रख लिया, वापस नहीं दिया।", "ATM में card फँस गया और screen freeze हो गई।"]),
    dict(id="india", who={"lang": "hi"}, label="Money sent home takes days",
         change="Transfers to India go through a new partner bank",
         en=["The money I sent to India {n} days ago has not reached my mother.", "My transfer to India used to take an hour. Now it takes days."],
         ar=["الحوالة للهند صار لها {n} أيام وما وصلت."],
         hi=["मैंने {n} दिन पहले India पैसे भेजे, घर पर अभी तक नहीं पहुँचे।", "India transfer पहले एक घंटे में होता था, अब कई दिन लग रहे हैं।", "माँ को पैसे भेजे थे, उनके account में अब तक नहीं आए।"]),
    dict(id="points", who={"segment": "premium"}, label="Reward points disappeared",
         change="Reward points of premium clients moved to a new system",
         en=["All my reward points are gone, I had {amt} thousand.", "My points balance shows zero since this week.", "I wanted to book a flight with my points and they vanished."],
         ar=["كل نقاط المكافآت اختفت، كان عندي {amt} ألف.", "رصيد النقاط صفر من هالأسبوع."],
         hi=["मेरे सारे reward points गायब हैं, {amt} हज़ार थे।", "Points का balance zero दिखा रहा है।"]),
    dict(id="letter", who={"city": "Ras Al Khaimah"}, label="Bank letters take weeks",
         change="Letters for Ras Al Khaimah are now printed in the head office",
         en=["I need a letter from the bank for my visa and it takes weeks now.", "I asked for a salary certificate {n} days ago, the visa office is waiting.", "The branch says it can no longer print my bank letter."],
         ar=["أحتاج رسالة من البنك للفيزا وصار لها أسابيع.", "طلبت شهادة من {n} يوم والفرع يقول ما نقدر نطبعها."],
         hi=["Visa के लिए bank letter चाहिए, हफ्तों से नहीं मिला।", "मैंने {n} दिन पहले certificate माँगा था, branch बोलती है print नहीं कर सकते।"]),
]

TRAILS = [
    dict(id="newlook", label="Questions about the app's new look", change="The app has a new look for everyone",
         en=["The app looks different today, where did the transfer button go?", "I opened the app and everything has new colours. Where do I find my cards now?"],
         ar=["شكل التطبيق تغير، وين زر التحويل؟", "التطبيق صار بألوان جديدة، وين ألقى البطاقات؟"], hi=["App का look बदल गया, transfer का button कहाँ गया?", "App में सब नया दिख रहा है, cards कहाँ मिलेंगे?"]),
    dict(id="ramadan", label="Ramadan opening hours", change="Ramadan opening hours published",
         en=["Until what time are you open in Ramadan?", "Do the branches close earlier in Ramadan?"],
         ar=["لين الساعة كم تفتحون في رمضان؟", "الفروع تسكر بدري في رمضان؟"], hi=["Ramadan में branch कितने बजे तक खुली है?", "Ramadan में branch जल्दी बंद होती है क्या?"]),
    dict(id="gold", label="Questions about buying gold", change="Customers can now buy gold in the app",
         en=["I read that I can buy gold with you now. How does it work?", "What is the smallest amount of gold I can buy?"],
         ar=["سمعت إني أقدر أشتري ذهب من عندكم، كيف؟", "كم أقل كمية ذهب أقدر أشتريها؟"], hi=["सुना है अब आपसे gold खरीद सकते हैं, कैसे?", "कम से कम कितना gold ले सकते हैं?"]),
]

EVERYDAY = [
    dict(id="balance", kind="calm", en=["Did {amt} dirhams from my brother come in?", "Could you tell me what is left on my account?"], ar=["وصلت {amt} درهم من أخوي؟", "كم باقي في حسابي لو سمحت؟"], hi=["भाई के {amt} dirham आ गए क्या?", "Account में कितना बचा है, बता दीजिए।"]),
    dict(id="number", kind="calm", en=["I have a new phone number, please change it.", "How do I replace my old mobile number with you?"], ar=["عندي رقم جديد، غيروه لو سمحت.", "كيف أبدل رقم الجوال القديم؟"], hi=["मेरा phone number बदल गया है, update कर दीजिए।", "पुराना mobile number हटाना है।"]),
    dict(id="pin", kind="calm", en=["I forgot my PIN, how do I get a new one?", "I would like to choose another PIN."], ar=["نسيت الرقم السري، كيف أطلع واحد جديد؟", "أبغى أغير ال PIN."], hi=["PIN भूल गया, नया कैसे मिलेगा?", "मुझे अपना PIN बदलना है।"]),
    dict(id="standing", kind="calm", en=["I want to pay my rent automatically every month.", "Can you set up a monthly payment to my landlord?"], ar=["أبغى الإيجار يندفع كل شهر تلقائي.", "ممكن تسوون دفعة شهرية لصاحب البيت؟"], hi=["Rent हर महीने automatic pay करना है।", "Landlord के लिए monthly payment set करनी है।"]),
    dict(id="stolen", kind="calm", en=["Someone took my purse, please close my card right away.", "I can't find my card anywhere, can you stop it?"], ar=["انسرقت شنطتي، سكروا البطاقة الحين.", "مب لاقي البطاقة، ممكن توقفونها؟"], hi=["मेरा purse चोरी हो गया, card तुरंत बंद कीजिए।", "Card मिल नहीं रहा, उसे stop कर दीजिए।"]),
    dict(id="joint", kind="calm", en=["Can my wife and I share one account?", "I would like to add my husband to the account."], ar=["نقدر أنا وزوجتي نفتح حساب مشترك؟", "أبغى أضيف زوجي على الحساب."], hi=["क्या मैं और मेरी wife एक account share कर सकते हैं?", "Husband को account में add करना है।"]),
    dict(id="house", kind="calm", en=["We want to buy a flat, who can explain home loans to me?", "What down payment do I need for a house?"], ar=["نبي نشتري شقة، منو يشرح لي التمويل العقاري؟", "كم الدفعة الأولى للبيت؟"], hi=["हम flat लेना चाहते हैं, home loan कौन समझाएगा?", "घर के लिए down payment कितना चाहिए?"]),
    dict(id="hold", kind="sore", label="Long waiting time on the phone", en=["Do you know I have been in the queue for {n} minutes?", "It took {n} minutes to reach a human being."], ar=["تدري إني في الانتظار من {n} دقيقة؟", "خذت {n} دقيقة عشان أكلم إنسان."], hi=["पता है मैं {n} minute से line में हूँ?", "किसी इंसान से बात करने में {n} minute लग गए।"]),
    dict(id="rude", kind="sore", label="Someone at the branch was rude", en=["The man at the counter was very rude to me.", "Your colleague at the branch laughed at my question."], ar=["الموظف في الفرع كان وايد فظ معاي.", "زميلكم في الفرع ضحك على سؤالي."], hi=["Counter वाले आदमी ने बहुत बदतमीज़ी की।", "Branch में आपके colleague ने मेरा मज़ाक उड़ाया।"]),
    dict(id="subscription", kind="sore", label="A subscription that keeps charging", en=["A gym keeps charging me although I cancelled.", "I ended a subscription and it still takes {amt} dirhams every month."], ar=["النادي لين الحين يخصم وأنا لغيت الاشتراك.", "لغيت اشتراك وبعده يسحب {amt} درهم كل شهر."], hi=["Gym अभी भी पैसे काट रहा है, मैंने cancel कर दिया था।", "Subscription बंद कर दिया, फिर भी हर महीने {amt} dirham कटते हैं।"]),
]

OPEN = dict(en=["Hello, can you hear me?", "Good afternoon.", "Hi there.", ""], ar=["ألو، تسمعني؟", "مساء الخير.", "هلا والله.", ""], hi=["Hello, आवाज़ आ रही है?", "नमस्कार जी।", "हाँ जी, सुनिए।", ""])
GREET = dict(en=["Welcome to Nakhla Bank, my name is {agent}. What brings you here today?", "Nakhla Bank, {agent} speaking. Tell me, please."], ar=["أهلاً بك في بنك نخلة، أنا {agent}. كيف أخدمك؟", "بنك نخلة، {agent} معاك. آمرني."], hi=["Nakhla Bank में आपका स्वागत है, मैं {agent}। कहिए।", "Nakhla Bank से {agent}, बोलिए मैं सुन रही हूँ।"])
VERIFY = dict(en=["For your safety, what are the last four digits on the account?", "Could you tell me your birthday, please?"], ar=["للأمان، شو آخر أربع أرقام من الحساب؟", "متى تاريخ ميلادك لو سمحت؟"], hi=["Security के लिए account के आखिरी चार digits बताइए।", "अपना birthday बता दीजिए please।"])
VERIFIED = dict(en=["It ends with {d4}.", "{d4}, that's it."], ar=["آخره {d4}.", "{d4}، هذا هو."], hi=["आखिर में {d4} है।", "{d4}, यही है।"])
LOOK = dict(en=["Okay, I can see your account now.", "Give me a second while I check."], ar=["تمام، الحين أشوف حسابك.", "عطني ثانية أتأكد."], hi=["ठीक है, आपका account मेरे सामने है।", "एक second, check कर रही हूँ।"])
MOOD = dict(en=["That is what your colleague told me last time too, and nothing happened.", "I can't believe this. I had to leave work to make this call.", "Stop. This is the third time I explain the same thing."], ar=["نفس الكلام قاله زميلك المرة اللي فاتت وما صار شي.", "مب معقول. طلعت من الدوام عشان هالمكالمة.", "لحظة. هاي ثالث مرة أشرح نفس السالفة."], hi=["पिछली बार भी आपके colleague ने यही बोला था, कुछ नहीं हुआ।", "यकीन नहीं होता। इस call के लिए office से निकलना पड़ा।", "रुकिए। मैं तीसरी बार वही बात समझा रहा हूँ।"])
PROMISE = dict(
    en=["Somebody from my team is going to ring you {due}.", "I am making sure it is fixed {due}.", "{due_cap} you will have it in your hands, I'm arranging it now.", "I'll message you {due} with the answer."],
    ar=["واحد من فريقي بيكلمك {due}.", "أنا متكفل إنه ينحل {due}.", "بيكون عندك {due}، أنا أرتبه الحين.", "برسل لك الجواب {due}."],
    hi=["मेरी team से कोई आपको {due} phone करेगा।", "मैं देख लूँगी कि ये {due} ठीक हो जाए।", "{due} ये आपके पास होगा, मैं अभी arrange करती हूँ।", "मैं {due} आपको message करके बताऊँगी।"])
NOT_PROMISE = dict(
    en=["Most customers get this {due}, it depends on the courier and other things.", "You could try again {due}, maybe it works then.", "The system is slow {due}, that is all I know.", "I wish I could give you a date, but I don't have one."],
    ar=["أغلب العملاء يوصلهم {due}، يعتمد على الظروف.", "جرب مرة ثانية {due}، يمكن يشتغل.", "النظام بطيء {due}، هذا اللي أعرفه.", "ودي أعطيك موعد بس ما عندي."],
    hi=["ज़्यादातर customers को ये {due} मिल जाता है, depend करता है।", "आप {due} फिर से try कीजिए, शायद चल जाए।", "System {due} slow है, मुझे बस इतना पता है।", "काश मैं कोई date दे पाती, पर मेरे पास नहीं है।"])
SOLVED = dict(en=["I have just taken care of it, have a look.", "Finished. It is active from now on."], ar=["توني خلصته لك، شيك عليه.", "انتهينا، مفعل من الحين."], hi=["मैंने अभी कर दिया, देख लीजिए।", "काम हो गया, अभी से active है।"])
THANKS = dict(en=["Lovely, that was quick.", "Oh wonderful, you made my day."], ar=["ما قصرت، الله يعطيك العافية.", "حلو، سريع والله."], hi=["अरे वाह, इतनी जल्दी हो गया।", "बहुत बढ़िया, शुक्रिया।"])
UNSURE = dict(en=["I will believe it when I see it.", "Alright then, I'll wait."], ar=["بصدق لما أشوف.", "خلاص، بنتظر."], hi=["जब होगा तब मानूँगा।", "अच्छा, इंतज़ार करता हूँ।"])
BYE = dict(en=["Thank you for calling Nakhla Bank.", "Take care, bye."], ar=["شكراً لاتصالك ببنك نخلة.", "في أمان الله."], hi=["Nakhla Bank को call करने के लिए शुक्रिया।", "अपना ध्यान रखिए, bye।"])
TAIL = dict(en=["", "", "I need this solved, please.", "It's really important to me."], ar=["", "", "أبغى حل لو سمحت.", "الموضوع مهم بالنسبة لي."], hi=["", "", "इसे solve कीजिए please।", "ये मेरे लिए बहुत ज़रूरी है।"])
