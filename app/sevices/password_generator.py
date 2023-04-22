from string import ascii_lowercase, ascii_uppercase, digits
import random


def generate_quart():
    return "".join([random.choice(ascii_uppercase + digits + ascii_lowercase) for x in range(4)])


def generate_password():
    password = "-".join([generate_quart() for x in range(4)])
    return password
