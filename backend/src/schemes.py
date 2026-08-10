import logging

logger = logging.getLogger("agent")

# Hand-built database of official Indian government welfare schemes.
# Verified and updated based on official guidelines as of August 2026.
SCHEMES_DB = {
    "pmjdy": {
        "id": "pmjdy",
        "name_en": "Pradhan Mantri Jan Dhan Yojana",
        "name_hi": "प्रधानमंत्री जन धन योजना",
        "description_en": "A national mission for financial inclusion to ensure access to financial services like savings accounts, remittances, credit, insurance, and pensions.",
        "description_hi": "वित्तीय समावेशन के लिए एक राष्ट्रीय मिशन जो बचत खाते, प्रेषण, ऋण, बीमा और पेंशन जैसी वित्तीय सेवाओं तक पहुंच सुनिश्चित करता है।",
        "benefits_en": "Zero balance savings account, free RuPay debit card, built-in ₹2 Lakh accidental insurance, and an overdraft facility of up to ₹10,000.",
        "benefits_hi": "शून्य शेष (ज़ीरो बैलेंस) बचत खाता, मुफ़्त रुपे डेबिट कार्ड, ₹2 लाख का दुर्घटना बीमा, और ₹10,000 तक की ओवरड्राफ्ट सुविधा।",
        "data_as_of": "August 2026",
        "source": "https://www.pmjdy.gov.in",
        "required_keys": ["age", "has_other_savings_account"],
        "criteria": {
            "min_age": 10,
            "max_age": None,
            "gender": None,
            "must_not_have_other_savings": True
        },
        "documents_en": [
            "Aadhaar Card (preferred)",
            "Passport Size Photograph",
            "Active Mobile Number"
        ],
        "documents_hi": [
            "आधार कार्ड (पसंदीदा)",
            "पासपोर्ट साइज फोटो",
            "सक्रिय मोबाइल नंबर"
        ],
        "alternative_documents_en": [
            "PAN Card",
            "Voter ID",
            "Driving Licence",
            "NREGA Job Card"
        ],
        "alternative_documents_hi": [
            "पैन कार्ड",
            "वोटर आईडी (मतदाता पहचान पत्र)",
            "ड्राइविंग लाइसेंस",
            "मनरेगा जॉब कार्ड"
        ]
    },
    "apy": {
        "id": "apy",
        "name_en": "Atal Pension Yojana",
        "name_hi": "अटल पेंशन योजना",
        "description_en": "A pension scheme aimed at creating a social security system for workers in the unorganized sector.",
        "description_hi": "असंगठित क्षेत्र के श्रमिकों के लिए सामाजिक सुरक्षा प्रणाली बनाने के उद्देश्य से शुरू की गई एक पेंशन योजना।",
        "benefits_en": "Guaranteed minimum monthly pension of ₹1,000, ₹2,000, ₹3,000, ₹4,000 or ₹5,000 after the age of 60, depending on contributions.",
        "benefits_hi": "60 वर्ष की आयु के बाद योगदान के आधार पर ₹1,000, ₹2,000, ₹3,000, ₹4,000 या ₹5,000 की गारंटीकृत न्यूनतम मासिक पेंशन।",
        "data_as_of": "August 2026",
        "source": "https://www.myscheme.gov.in",
        "required_keys": ["age", "is_taxpayer"],
        "criteria": {
            "min_age": 18,
            "max_age": 40,
            "gender": None,
            "must_not_be_taxpayer": True
        },
        "documents_en": [
            "Aadhaar Card",
            "Savings Bank Account Details",
            "Active Mobile Number"
        ],
        "documents_hi": [
            "आधार कार्ड",
            "बचत बैंक खाता विवरण",
            "सक्रिय मोबाइल नंबर"
        ]
    },
    "ssy": {
        "id": "ssy",
        "name_en": "Sukanya Samriddhi Yojana",
        "name_hi": "सुकन्या समृद्धि योजना",
        "description_en": "A small deposit savings scheme targeted at the parents of girl children to build a fund for their higher education and marriage.",
        "description_hi": "बालिकाओं के माता-पिता के लिए उनकी उच्च शिक्षा और विवाह के लिए धन जुटाने के उद्देश्य से शुरू की गई एक छोटी बचत योजना।",
        "benefits_en": "High government interest rate (~8.2%), complete tax exemption under Section 80C, and a guaranteed fund for the girl child at age 21.",
        "benefits_hi": "उच्च सरकारी ब्याज दर (~8.2%), आयकर धारा 80C के तहत पूरी टैक्स छूट, और 21 वर्ष की आयु में बालिका के लिए एक सुरक्षित कोष।",
        "data_as_of": "August 2026",
        "source": "https://www.myscheme.gov.in",
        "required_keys": ["age", "gender"],
        "criteria": {
            "min_age": 0,
            "max_age": 10,
            "gender": "female"
        },
        "documents_en": [
            "Birth Certificate of the girl child",
            "Aadhaar Card of the parent or guardian",
            "PAN Card of the parent or guardian",
            "Address Proof (Electricity bill, Ration card, etc.)",
            "Passport Size Photograph of the child and parent"
        ],
        "documents_hi": [
            "बालिका का जन्म प्रमाण पत्र",
            "माता-पिता या अभिभावक का आधार कार्ड",
            "माता-पिता या अभिभावक का पैन कार्ड",
            "पते का प्रमाण (बिजली बिल, राशन कार्ड, आदि)",
            "बच्चे और माता-पिता का पासपोर्ट साइज फोटो"
        ]
    },
    "pmsby": {
        "id": "pmsby",
        "name_en": "Pradhan Mantri Suraksha Bima Yojana",
        "name_hi": "प्रधानमंत्री सुरक्षा बीमा योजना",
        "description_en": "An accidental insurance scheme offering one-year accidental death and disability cover, renewable annually.",
        "description_hi": "एक दुर्घटना बीमा योजना जो एक वर्ष की अवधि के लिए दुर्घटना मृत्यु और विकलांगता कवर प्रदान करती है, जिसे प्रतिवर्ष नवीनीकृत किया जाता है।",
        "benefits_en": "₹2 Lakh coverage for accidental death or total permanent disability, and ₹1 Lakh for partial permanent disability, for a premium of just ₹20 per year.",
        "benefits_hi": "दुर्घटना में मृत्यु या पूर्ण विकलांगता के लिए ₹2 लाख का कवर, और आंशिक विकलांगता के लिए ₹1 लाख का कवर, केवल ₹20 प्रति वर्ष के प्रीमियम पर।",
        "data_as_of": "August 2026",
        "source": "https://www.myscheme.gov.in",
        "required_keys": ["age", "has_bank_account"],
        "criteria": {
            "min_age": 18,
            "max_age": 70,
            "gender": None,
            "must_have_bank_account": True
        },
        "documents_en": [
            "Aadhaar Card",
            "Savings Bank Account Details",
            "Auto-Debit Consent Form (from your bank)"
        ],
        "documents_hi": [
            "आधार कार्ड",
            "बचत बैंक खाता विवरण",
            "ऑटो-डेबिट सहमति फॉर्म (आपके बैंक से)"
        ]
    },
    "pmjjby": {
        "id": "pmjjby",
        "name_en": "Pradhan Mantri Jeevan Jyoti Bima Yojana",
        "name_hi": "प्रधानमंत्री जीवन ज्योति बीमा योजना",
        "description_en": "A government-backed life insurance scheme offering a one-year life cover for death due to any reason, renewable annually.",
        "description_hi": "सरकार समर्थित एक जीवन बीमा योजना जो किसी भी कारण से होने वाली मृत्यु के लिए एक वर्ष का जीवन कवर प्रदान करती है, जिसे प्रतिवर्ष नवीनीकृत किया जाता है।",
        "benefits_en": "₹2 Lakh life insurance cover for death due to any reason, for an annual premium of ₹436.",
        "benefits_hi": "किसी भी कारण से होने वाली मृत्यु के लिए ₹2 लाख का जीवन बीमा कवर, केवल ₹436 प्रति वर्ष के प्रीमियम पर।",
        "data_as_of": "August 2026",
        "source": "https://www.myscheme.gov.in",
        "required_keys": ["age", "has_bank_account"],
        "criteria": {
            "min_age": 18,
            "max_age": 50,
            "gender": None,
            "must_have_bank_account": True
        },
        "documents_en": [
            "Aadhaar Card",
            "Savings Bank Account Details",
            "Auto-Debit Consent and Health Declaration Form"
        ],
        "documents_hi": [
            "आधार कार्ड",
            "बचत बैंक खाता विवरण",
            "ऑटो-डेबिट सहमति और स्वास्थ्य घोषणा पत्र"
        ]
    }
}


def find_scheme_by_name(query: str) -> str:
    """Fuzzy/keyword matches a user's scheme name query to our database IDs.
    Returns the scheme_id string if found, otherwise None.
    """
    if not query:
        return None
    
    q = query.strip().lower()
    
    # Check direct IDs first
    if q in SCHEMES_DB:
        return q
        
    # Check keywords in names
    if "jan dhan" in q or "pmjdy" in q or "dhan yojana" in q:
        return "pmjdy"
    if "atal pension" in q or "apy" in q or "pension yojana" in q:
        return "apy"
    if "sukanya" in q or "ssy" in q or "samriddhi" in q or "girl child scheme" in q:
        return "ssy"
    if "suraksha bima" in q or "pmsby" in q or "accidental insurance" in q:
        return "pmsby"
    if "jeevan jyoti" in q or "pmjjby" in q or "life insurance" in q or "jeevanjyoti" in q:
        return "pmjjby"
        
    # Try substring matches in full names
    for sid, data in SCHEMES_DB.items():
        if q in data["name_en"].lower() or q in data["name_hi"]:
            return sid
            
    return None


def check_eligibility(scheme_id: str, user_data: dict) -> dict:
    """Evaluates user eligibility parameters for a given scheme.
    
    Args:
        scheme_id: The resolved scheme ID (pmjdy, apy, ssy, pmsby, pmjjby)
        user_data: Dictionary containing fields like age, gender, is_taxpayer,
                   has_bank_account, has_other_savings_account
                   
    Returns:
        A dictionary with the structure:
        {
            "status": "eligible" | "ineligible" | "needs_more_info" | "error",
            "scheme_id": str,
            "scheme_name_en": str,
            "scheme_name_hi": str,
            "benefits_en": str,
            "benefits_hi": str,
            "data_as_of": str,
            "source": str,
            "message_en": str,
            "message_hi": str,
            "missing_fields": list (if status is needs_more_info),
            "documents_en": list (if eligible),
            "documents_hi": list (if eligible),
            "alternative_documents_en": list (optional),
            "alternative_documents_hi": list (optional)
        }
    """
    if scheme_id not in SCHEMES_DB:
        return {
            "status": "error",
            "message_en": f"Scheme '{scheme_id}' was not found in our database.",
            "message_hi": f"योजना '{scheme_id}' हमारे डेटाबेस में नहीं मिली।"
        }
        
    scheme = SCHEMES_DB[scheme_id]
    req_keys = scheme["required_keys"]
    
    # 1. Check for missing keys
    missing = []
    for key in req_keys:
        if user_data.get(key) is None:
            missing.append(key)
            
    if missing:
        logger.info(f"Scheme eligibility check for {scheme_id} needs more info: {missing}")
        return {
            "status": "needs_more_info",
            "scheme_id": scheme_id,
            "scheme_name_en": scheme["name_en"],
            "scheme_name_hi": scheme["name_hi"],
            "benefits_en": scheme["benefits_en"],
            "benefits_hi": scheme["benefits_hi"],
            "data_as_of": scheme["data_as_of"],
            "missing_fields": missing,
            "message_en": f"To check your eligibility for {scheme['name_en']}, I need to ask you: {', '.join(missing)}.",
            "message_hi": f"{scheme['name_hi']} के लिए पात्रता जांचने के लिए, मुझे आपसे ये जानकारी चाहिए: {', '.join(missing)}।"
        }
        
    # 2. Evaluate criteria
    criteria = scheme["criteria"]
    age = user_data.get("age")
    gender = user_data.get("gender")
    is_taxpayer = user_data.get("is_taxpayer")
    has_bank_account = user_data.get("has_bank_account")
    has_other_savings_account = user_data.get("has_other_savings_account")
    
    # Safe casting
    try:
        if age is not None:
            age = int(age)
    except (ValueError, TypeError):
        return {
            "status": "error",
            "message_en": "Invalid age format. Age must be a number.",
            "message_hi": "अमान्य आयु प्रारूप। आयु एक संख्या होनी चाहिए।"
        }
        
    reasons_en = []
    reasons_hi = []
    
    # Age check
    min_age = criteria.get("min_age")
    max_age = criteria.get("max_age")
    if min_age is not None and age < min_age:
        reasons_en.append(f"Age must be at least {min_age} years (caller is {age})")
        reasons_hi.append(f"आयु कम से कम {min_age} वर्ष होनी चाहिए (आपकी आयु {age} है)")
    if max_age is not None and age > max_age:
        reasons_en.append(f"Age must be at most {max_age} years (caller is {age})")
        reasons_hi.append(f"आयु अधिकतम {max_age} वर्ष होनी चाहिए (आपकी आयु {age} है)")
        
    # Gender check (case-insensitive)
    req_gender = criteria.get("gender")
    if req_gender and (not gender or gender.strip().lower() != req_gender.lower()):
        reasons_en.append(f"Scheme is only for {req_gender} candidates (caller is {gender or 'not specified'})")
        reasons_hi.append(f"यह योजना केवल {req_gender == 'female' and 'बालिकाओं' or req_gender} के लिए है (आप {gender or 'निर्दिष्ट नहीं'} हैं)")
        
    # Taxpayer check
    if criteria.get("must_not_be_taxpayer") and is_taxpayer:
        reasons_en.append("Income tax payers are not eligible to enroll")
        reasons_hi.append("आयकरदाता इस योजना के लिए पात्र नहीं हैं")
        
    # Bank Account check
    if criteria.get("must_have_bank_account") and not has_bank_account:
        reasons_en.append("An active savings bank account is mandatory to auto-debit premiums")
        reasons_hi.append("प्रीमियम के ऑटो-डेबिट के लिए एक सक्रिय बचत बैंक खाता होना अनिवार्य है")
        
    # Other Bank Account check (PMJDY guidelines prefer zero balance for unbanked)
    if criteria.get("must_not_have_other_savings") and has_other_savings_account:
        reasons_en.append("PMJDY is intended for citizens who do not own any other bank account")
        reasons_hi.append("जन धन योजना उन नागरिकों के लिए है जिनके पास कोई अन्य बैंक खाता नहीं है")

    if reasons_en:
        # User is ineligible
        logger.info(f"Scheme eligibility check: {scheme_id} INELIGIBLE. Reasons: {reasons_en}")
        return {
            "status": "ineligible",
            "scheme_id": scheme_id,
            "scheme_name_en": scheme["name_en"],
            "scheme_name_hi": scheme["name_hi"],
            "data_as_of": scheme["data_as_of"],
            "source": scheme["source"],
            "benefits_en": scheme["benefits_en"],
            "benefits_hi": scheme["benefits_hi"],
            "reasons_en": reasons_en,
            "reasons_hi": reasons_hi,
            "message_en": f"I'm sorry, you do not meet the criteria for {scheme['name_en']}. Disqualifying reasons: {'; '.join(reasons_en)}.",
            "message_hi": f"क्षमा करें, आप {scheme['name_hi']} की आवश्यकताओं को पूरा नहीं करते हैं। कारण: {'; '.join(reasons_hi)}।"
        }
        
    # Eligible!
    logger.info(f"Scheme eligibility check: {scheme_id} ELIGIBLE.")
    res = {
        "status": "eligible",
        "scheme_id": scheme_id,
        "scheme_name_en": scheme["name_en"],
        "scheme_name_hi": scheme["name_hi"],
        "benefits_en": scheme["benefits_en"],
        "benefits_hi": scheme["benefits_hi"],
        "data_as_of": scheme["data_as_of"],
        "source": scheme["source"],
        "documents_en": scheme["documents_en"],
        "documents_hi": scheme["documents_hi"],
        "message_en": f"Congratulations! You are eligible for {scheme['name_en']}. The scheme details were verified as of {scheme['data_as_of']}.",
        "message_hi": f"बधाई हो! आप {scheme['name_hi']} के लिए पात्र हैं। इस योजना के विवरण {scheme['data_as_of']} के अनुसार सत्यापित किए गए हैं।"
    }
    
    if "alternative_documents_en" in scheme:
        res["alternative_documents_en"] = scheme["alternative_documents_en"]
        res["alternative_documents_hi"] = scheme["alternative_documents_hi"]
        
    return res
