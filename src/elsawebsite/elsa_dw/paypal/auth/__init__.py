from .token_handler import TokenPersistenceHandler


def get_token():
    crm_token = TokenPersistenceHandler().get_token.get("access_token")
    return crm_token


