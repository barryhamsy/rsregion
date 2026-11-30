"""Convert a monetary amount into the English words used on the payment
voucher, e.g. 55767.25 ->
'FIFTY FIVE THOUSAND SEVEN HUNDRED SIXTY SEVEN RINGGIT AND TWENTY FIVE CENTS ONLY'.
"""

_ONES = [
    "ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT",
    "NINE", "TEN", "ELEVEN", "TWELVE", "THIRTEEN", "FOURTEEN", "FIFTEEN",
    "SIXTEEN", "SEVENTEEN", "EIGHTEEN", "NINETEEN",
]
_TENS = ["", "", "TWENTY", "THIRTY", "FORTY", "FIFTY", "SIXTY", "SEVENTY",
         "EIGHTY", "NINETY"]


def _three(n):
    """Words for 0..999 (no leading ZERO)."""
    words = []
    if n >= 100:
        words.append(_ONES[n // 100])
        words.append("HUNDRED")
        n %= 100
    if n >= 20:
        words.append(_TENS[n // 10])
        n %= 10
        if n:
            words.append(_ONES[n])
    elif n > 0:
        words.append(_ONES[n])
    return words


def _int_to_words(n):
    if n == 0:
        return ["ZERO"]
    parts = []
    for div, name in ((1_000_000_000, "BILLION"),
                      (1_000_000, "MILLION"),
                      (1_000, "THOUSAND")):
        if n >= div:
            parts.extend(_three(n // div))
            parts.append(name)
            n %= div
    if n:
        parts.extend(_three(n))
    return parts


def amount_in_words(amount, currency="RINGGIT MALAYSIA", subunit="CENTS"):
    """Return the uppercase words for an amount, matching voucher style."""
    amount = round(float(amount) + 1e-9, 2)
    ringgit = int(amount)
    cents = int(round((amount - ringgit) * 100))
    if cents == 100:          # rounding guard
        ringgit += 1
        cents = 0

    words = _int_to_words(ringgit)
    text = " ".join(words) + " RINGGIT"
    if cents:
        text += " AND " + " ".join(_int_to_words(cents)) + " " + subunit
    text += " ONLY"
    return text


if __name__ == "__main__":
    for v in (2325, 55767.25, 65282.45, 100, 1006.00, 0.5, 4228.95):
        print(f"{v:>12,.2f}  ->  {amount_in_words(v)}")
