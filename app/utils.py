from cryptography.fernet import Fernet
from pyfpe_ff3 import FF3Cipher
import string
import random
import hashlib

#generate a len(str) size random string which does not collide
def generate_random_string(orginal: str) -> str:
    characters = string.ascii_letters + string.digits
    masked = ''.join(random.choices(characters, k=len(orginal)))
    return masked

def sha256_encryption(data: str):
    return hashlib.sha256(data.encode()).hexdigest()

def encrypt(data: str, cipher: Fernet) -> str:
    return cipher.encrypt(data.encode()).decode()

def decrypt(data: str, cipher: Fernet) -> str:
    return cipher.decrypt(data.encode()).decode()

def encrypt_fpe(data: str, cipher: FF3Cipher) -> str:
    # Encrypts data while preserving its format/length
    return cipher.encrypt(data)

def decrypt_fpe(data: str, cipher: FF3Cipher) -> str:
    # Decrypts back to the exact original plaintext
    return cipher.decrypt(data)