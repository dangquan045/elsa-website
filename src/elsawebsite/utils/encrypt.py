import time
from cryptography.fernet import Fernet
import jwt
from django.conf import settings


def new_fernet_key():
    return Fernet.generate_key()


def fernet_encrypt(message):
    f = Fernet(settings.SECRET_KEY)
    return f.encrypt(message.encode('UTF-8')).decode('UTF-8')


def fernet_decrypt(token):
    f = Fernet(settings.SECRET_KEY)
    return f.decrypt(token.encode('UTF-8')).decode('UTF-8')


def jwt_encrypt(payload_data, header_data):
    return jwt.encode(payload_data, settings.SECRET_KEY, algorithm="HS256", headers=header_data)


def jwt_decrypt(payload):
    return jwt.decode(payload, settings.SECRET_KEY, algorithms=["HS256"])


def api_client_key_encrypt(key_, salt_=''):
    payload_data = {
        'key': key_,
        'salt': salt_,
        'timestamp': time.time()
    }
    header_data = {
        "alg": "HS256",
        "typ": "JWT"
    }
    return jwt_encrypt(payload_data, header_data)


def api_client_key_decrypt(token):
    payload_data = jwt_decrypt(token)
    return payload_data['key']


def new_client_secret():
    key = new_fernet_key().decode()
    salt = new_fernet_key().decode()
    print('--------- key --------', key)
    print('--------- secret --------', api_client_key_encrypt(key, salt_=salt))
