"""Long sample text in several languages, made of real sentences, numbered so no
two paragraphs are the same."""

SENTENCES = {
    "en": [
        "Fees are paid every quarter, in April, July, October and January.",
        "A late fee of 500 rupees applies after the tenth of the month.",
        "Parents collect the application form from the school office.",
        "The school bus covers every route inside the city limits.",
    ],
    "hi": [
        "फीस हर तिमाही में जमा करनी होती है।",
        "महीने की दस तारीख के बाद पांच सौ रुपये का विलंब शुल्क लगता है।",
        "माता-पिता स्कूल कार्यालय से आवेदन पत्र ले सकते हैं।",
        "स्कूल बस शहर के हर रास्ते पर चलती है।",
    ],
    "ml": [
        "ഫീസ് ഓരോ മൂന്നു മാസത്തിലും അടയ്ക്കണം.",
        "മാസം പത്താം തീയതിക്ക് ശേഷം അഞ്ഞൂറ് രൂപ പിഴ ഈടാക്കും.",
        "രണ്ട് പാസ്\u200cപോർട്ട് ഫോട്ടോകൾ കൊണ്ടുവരണം.",  # with a zero-width non-joiner
        "സ്കൂൾ ബസ് നഗരത്തിലെ എല്ലാ വഴികളിലും ഓടുന്നു.",
    ],
    "ar": [
        "تدفع الرسوم كل ثلاثة أشهر.",
        "تطبق غرامة تأخير قدرها خمسمائة روبية بعد اليوم العاشر من الشهر.",
        "يمكن لأولياء الأمور الحصول على استمارة التقديم من مكتب المدرسة.",
        "تغطي حافلة المدرسة جميع الطرق داخل المدينة.",
    ],
}


def long_text(language: str, paragraphs: int) -> str:
    sentences = SENTENCES[language]
    return "\n\n".join(
        f"{n}. " + " ".join(sentences[(n + i) % len(sentences)] for i in range(3))
        for n in range(paragraphs)
    )
