import string
import random

#generate a len(str) size random string which does not collide
def generate_random_string(orginal: str) -> str:
    characters = string.ascii_letters + string.digits
    masked = ''.join(random.choices(characters, k=len(orginal)))
    return masked