"""Email addresses as typed by owners: trimmed, lowercased and roughly checked.
The real check is the sign-in link arriving."""


class InvalidEmailError(ValueError):
    pass


def clean_email(text: str) -> str:
    email = text.strip().lower()
    local, _, domain = email.partition("@")
    if (
        len(email) > 254
        or email.count("@") != 1
        or not local
        or "." not in domain
        or domain.startswith(".")
        or domain.endswith(".")
        or any(char.isspace() for char in email)
    ):
        raise InvalidEmailError("That doesn't look like an email address.")
    return email
