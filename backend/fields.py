"""Profile field registry: type, the clarifying question (EN/HI) and how it is shown."""

FIELDS = {
    "age": {"type": "int", "q_en": "How old are you (or the person applying)?", "q_hi": "आपकी (या आवेदक की) उम्र कितनी है?"},
    "state": {"type": "state", "q_en": "Which state do you live in?", "q_hi": "आप किस राज्य में रहते हैं?"},
    "occupation": {"type": "occupation", "q_en": "What do you do: student, farmer, worker, street vendor or something else?",
                   "q_hi": "आप क्या करते हैं: छात्र, किसान, मजदूर, फेरी-विक्रेता या कुछ और?"},
    "income_annual": {"type": "money", "q_en": "What is your family's total income per year (approx.)?", "q_hi": "आपके परिवार की कुल सालाना आय लगभग कितनी है?"},
    "category": {"type": "category", "q_en": "Which category do you belong to: General, OBC, SC, ST or EWS? (optional, only used for category-based schemes)",
                 "q_hi": "आप किस वर्ग से हैं: सामान्य, OBC, SC, ST या EWS? (वैकल्पिक, केवल वर्ग-आधारित योजनाओं के लिए)"},
    "gender": {"type": "gender", "q_en": "Are you male or female?", "q_hi": "आप पुरुष हैं या महिला?"},
    "education_level": {"type": "education", "q_en": "What are you studying: school, undergraduate (UG) or postgraduate (PG)?",
                        "q_hi": "आप क्या पढ़ रहे हैं: स्कूल, स्नातक (UG) या स्नातकोत्तर (PG)?"},
    "class12_percent": {"type": "percent", "q_en": "What percentage did you score in Class 12?", "q_hi": "कक्षा 12 में आपके कितने प्रतिशत अंक आए थे?"},
    "owns_land": {"type": "bool", "q_en": "Does your family own farm land in your name? (yes / no)", "q_hi": "क्या आपके नाम पर खेती की जमीन है? (हाँ / नहीं)"},
    "is_widow": {"type": "bool", "q_en": "Are you a widow? (yes / no)", "q_hi": "क्या आप विधवा हैं? (हाँ / नहीं)"},
    "is_bpl": {"type": "bool", "q_en": "Does your family have a BPL card / is it a below-poverty-line household? (yes / no)",
               "q_hi": "क्या आपके परिवार के पास BPL कार्ड है / परिवार गरीबी रेखा से नीचे है? (हाँ / नहीं)"},
    "is_pregnant": {"type": "bool", "q_en": "Are you currently pregnant or breastfeeding? (yes / no)", "q_hi": "क्या आप गर्भवती हैं या स्तनपान करा रही हैं? (हाँ / नहीं)"},
    "has_girl_child_under10": {"type": "bool", "q_en": "Do you have a daughter below 10 years? (yes / no)", "q_hi": "क्या आपकी 10 साल से कम उम्र की बेटी है? (हाँ / नहीं)"},
    "income_tax_payer": {"type": "bool", "q_en": "Do you (or the applicant) pay income tax? (yes / no)", "q_hi": "क्या आप (या आवेदक) आयकर देते हैं? (हाँ / नहीं)"},
    "epfo_esi_member": {"type": "bool", "q_en": "Are you a member of EPFO / ESIC (PF or ESI)? (yes / no)", "q_hi": "क्या आप EPFO / ESIC (PF या ESI) के सदस्य हैं? (हाँ / नहीं)"},
    "has_bank_account": {"type": "bool", "q_en": "Do you have a bank account in your name? (yes / no)", "q_hi": "क्या आपके नाम पर बैंक खाता है? (हाँ / नहीं)"},
}

# Friendly labels for the profile card
LABELS = {
    "age": ("Age", "उम्र"), "state": ("State", "राज्य"), "occupation": ("Occupation", "पेशा"),
    "income_annual": ("Family income / yr", "पारिवारिक आय / वर्ष"), "category": ("Category", "वर्ग"),
    "gender": ("Gender", "लिंग"), "education_level": ("Education level", "शिक्षा स्तर"),
    "class12_percent": ("Class 12 %", "कक्षा 12 %"), "owns_land": ("Owns farm land", "खेती की जमीन"),
    "is_widow": ("Widow", "विधवा"), "is_bpl": ("BPL household", "बीपीएल परिवार"),
    "is_pregnant": ("Pregnant / lactating", "गर्भवती / स्तनपान"), "has_girl_child_under10": ("Daughter under 10", "10 से कम की बेटी"),
    "income_tax_payer": ("Pays income tax", "आयकर देते हैं"), "epfo_esi_member": ("EPFO / ESIC member", "EPFO / ESIC सदस्य"),
    "has_bank_account": ("Has bank account", "बैंक खाता"),
}

STATES = {
    "Andhra Pradesh": ["andhra pradesh", "आंध्र प्रदेश", "आंध्रप्रदेश"], "Arunachal Pradesh": ["arunachal", "अरुणाचल"],
    "Assam": ["assam", "असम"], "Bihar": ["bihar", "बिहार"], "Chhattisgarh": ["chhattisgarh", "chattisgarh", "छत्तीसगढ़", "छत्तीसगढ"],
    "Goa": ["goa", "गोवा"], "Gujarat": ["gujarat", "गुजरात"], "Haryana": ["haryana", "हरियाणा"],
    "Himachal Pradesh": ["himachal", "हिमाचल"], "Jharkhand": ["jharkhand", "झारखंड"], "Karnataka": ["karnataka", "कर्नाटक"],
    "Kerala": ["kerala", "केरल"], "Madhya Pradesh": ["madhya pradesh", "madhyapradesh", "मध्य प्रदेश", "मध्यप्रदेश", "\\bmp\\b", "एमपी"],
    "Maharashtra": ["maharashtra", "महाराष्ट्र"], "Manipur": ["manipur", "मणिपुर"], "Meghalaya": ["meghalaya", "मेघालय"],
    "Mizoram": ["mizoram", "मिजोरम"], "Nagaland": ["nagaland", "नागालैंड"], "Odisha": ["odisha", "orissa", "ओडिशा", "उड़ीसा"],
    "Punjab": ["punjab", "पंजाब"], "Rajasthan": ["rajasthan", "राजस्थान"], "Sikkim": ["sikkim", "सिक्किम"],
    "Tamil Nadu": ["tamil nadu", "tamilnadu", "तमिलनाडु", "तमिल नाडु"], "Telangana": ["telangana", "तेलंगाना"],
    "Tripura": ["tripura", "त्रिपुरा"], "Uttar Pradesh": ["uttar pradesh", "उत्तर प्रदेश", "उत्तरप्रदेश", "\\bup\\b"],
    "Uttarakhand": ["uttarakhand", "उत्तराखंड"], "West Bengal": ["west bengal", "पश्चिम बंगाल", "बंगाल"],
    "Delhi": ["delhi", "दिल्ली"], "Jammu and Kashmir": ["jammu", "kashmir", "जम्मू", "कश्मीर"], "Ladakh": ["ladakh", "लद्दाख"],
    "Chandigarh": ["chandigarh", "चंडीगढ़"], "Puducherry": ["puducherry", "pondicherry", "पुडुचेरी"],
}
