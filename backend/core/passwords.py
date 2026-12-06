"""Server-authoritative weak-password policy. Self-contained (no external
service). The frontend strength meter is UX only — this is the security gate,
run on register / reset / change before bcrypt hashing. The raw password is
NEVER transformed before hashing; normalization here is for comparison only."""
import re
import unicodedata

from fastapi import HTTPException

# Small bundled list of the most common / breached passwords (lowercased).
COMMON_PASSWORDS = {
    "password", "password1", "password123", "passw0rd", "12345678", "123456789",
    "1234567890", "123123123", "qwerty", "qwertyui", "qwertyuiop", "qwerty123",
    "letmein", "welcome", "welcome1", "iloveyou", "admin", "administrator",
    "abcd1234", "1qaz2wsx", "1q2w3e4r", "1q2w3e4r5t", "zxcvbnm", "asdfghjkl",
    "111111", "11111111", "000000", "00000000", "aaaaaaaa", "trustno1",
    "sunshine", "princess", "football", "baseball", "dragon", "monkey",
    "master", "superman", "batman", "starwars", "whatever", "changeme",
    "pixelgarage", "pixelgarage1", "garage123",
}

_KEYBOARD_SEQS = [
    "abcdefghijklmnopqrstuvwxyz",
    "qwertyuiop", "asdfghjkl", "zxcvbnm",
    "1234567890",
]


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s or "").casefold().strip()


def _compact(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", _norm(s))


def _identity_tokens(email, display_name):
    tokens = []
    if email:
        e = _norm(email)
        tokens.append(e)
        local = e.split("@", 1)[0]
        if local:
            tokens.append(local)
    if display_name:
        dn = _norm(display_name)
        tokens.append(dn)
        tokens.append(_compact(display_name))
        for part in re.split(r"[\s._-]+", dn):
            if len(part) >= 3:
                tokens.append(part)
    return [t for t in dict.fromkeys(tokens) if len(t) >= 3]


def _is_all_same_char(s: str) -> bool:
    return len(s) >= 8 and len(set(s)) == 1


def _is_simple_sequence(s: str) -> bool:
    if len(s) < 8:
        return False
    for seq in _KEYBOARD_SEQS:
        if s in seq or s in seq[::-1]:
            return True
    if all(ord(s[i + 1]) == ord(s[i]) + 1 for i in range(len(s) - 1)):
        return True
    if all(ord(s[i + 1]) == ord(s[i]) - 1 for i in range(len(s) - 1)):
        return True
    return False


def check_password(password: str, email=None, display_name=None):
    """Return an error message string if the password is too weak, else None."""
    p = _norm(password)
    if len(p) < 8:
        return "Password must be at least 8 characters."
    if p in COMMON_PASSWORDS:
        return "That password is too common — please choose something less guessable."
    if _is_all_same_char(p):
        return "That password is too repetitive — please mix it up."
    if _is_simple_sequence(p):
        return "That password is too predictable — avoid simple sequences like 12345678."
    for token in _identity_tokens(email, display_name):
        if token and token in p:
            return "Your password shouldn't contain your name or email."
    return None


def enforce_password_strength(password: str, email=None, display_name=None):
    """Raise HTTPException(400) if the password fails policy. The message is
    about the password only, so it never leaks account existence."""
    err = check_password(password, email=email, display_name=display_name)
    if err:
        raise HTTPException(status_code=400, detail=err)
