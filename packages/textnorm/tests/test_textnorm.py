from boli_textnorm import normalize_hi, number_hi


def test_indian_number_system() -> None:
    assert number_hi(0) == "शून्य"
    assert number_hi(99) == "निन्यानवे"
    assert number_hi(1250) == "एक हज़ार दो सौ पचास"
    assert number_hi(2500000) == "पच्चीस लाख"
    assert number_hi(123456789) == "बारह करोड़ चौंतीस लाख छप्पन हज़ार सात सौ नवासी"


def test_rupees_with_indian_grouping_and_paise() -> None:
    assert normalize_hi("फीस ₹1,250 है") == "फीस एक हज़ार दो सौ पचास रुपये है"
    assert normalize_hi("Rs. 4,99,999.50 का plan") == "चार लाख निन्यानवे हज़ार नौ सौ निन्यानवे रुपये पचास पैसे का plan"


def test_clock_times() -> None:
    assert normalize_hi("10:30 बजे") == "साढ़े दस बजे"
    assert normalize_hi("1:30 बजे, 2:30 बजे") == "डेढ़ बजे, ढाई बजे"
    assert normalize_hi("9:15 बजे") == "सवा नौ बजे"
    assert normalize_hi("12:45 बजे") == "पौने एक बजे"
    assert normalize_hi("7:20 बजे मिलेंगे") == "सात बजकर बीस मिनट मिलेंगे"


def test_percent_decimal_phone_and_devanagari_digits() -> None:
    assert normalize_hi("3.5% ब्याज") == "तीन दशमलव पाँच प्रतिशत ब्याज"
    assert normalize_hi("नंबर 9876543210") == "नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य"
    assert normalize_hi("१२ बच्चे") == "बारह बच्चे"


def test_english_text_untouched() -> None:
    assert normalize_hi("Price is ₹1,250 at 10:30.") == "Price is ₹1,250 at 10:30."
