import glob
import os
import json
from django.conf import settings

def get_currency_rate():
    currency_rate = {}
    files_path = os.path.join(f"{settings.BASE_DIR}/ratio_elsa", '*')
    files = sorted(
        glob.iglob(files_path), key=os.path.getctime, reverse=True) 

    with open(files[0]) as json_file:
        data = json.load(json_file)
        if data['success']:
            currency_rate = data['quotes']

    return currency_rate