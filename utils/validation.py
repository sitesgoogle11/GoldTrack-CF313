"""Input parsing shared by the JSON API and the HTML forms."""
KARATS = (24, 21, 18)


class ValidationError(ValueError):
    pass


def to_float(value, field: str, minimum: float = 0.0001, maximum: float = 1e12) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a number.")
    if number < minimum:
        raise ValidationError(f"{field} must be greater than {minimum}.")
    if number > maximum:
        raise ValidationError(f"{field} is unrealistically large.")
    return number


def to_karat(value) -> int:
    try:
        karat = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Karat must be 24, 21 or 18.")
    if karat not in KARATS:
        raise ValidationError("Karat must be 24, 21 or 18.")
    return karat


def to_int(value, field: str, default: int, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(number, maximum))


def clean_email(value) -> str:
    email = (value or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1] or len(email) > 160:
        raise ValidationError("Enter a valid email address.")
    return email
