from string import ascii_lowercase, ascii_uppercase, digits
import random
import re


def generate_quart():
    return "".join([random.choice(ascii_uppercase + digits + ascii_lowercase) for x in range(4)])


def generate_password():
    password = "-".join([generate_quart() for x in range(4)])
    return password


def password_strength(password) -> int:
    """Оценка надежности пароля.

    Возвращает оценку в виде числа от 0 до 10, где 0 означает очень слабый пароль,
    а 10 - очень сильный.

    :param password: Пароль для оценки.
    :type password: str
    :return: Оценка надежности пароля.
    :rtype: int
    """
    score = 0
    if len(password) < 8:
        return score
    if re.search(r"[a-z]", password):
        score += 1
    if re.search(r"[A-Z]", password):
        score += 1
    if re.search(r"\d", password):
        score += 1
    if re.search(r"\W", password):
        score += 1
    if len(password) >= 12:
        score += 1
    if len(password) >= 16:
        score += 1
    return score
