import logging
import csv
import os
import time

import gspread
from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import gsheet


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        read = []
        data = []
        permision_sheet = []
        # with open(f'gsh.csv', newline='') as csvfile:
        #     reader = csv.reader(csvfile, delimiter=',', quotechar='|')
        #     next(reader, None)
        #     for row in reader:
        #         _id = row[0]
        #         email = row[1]
        #         read.append(f'{_id}_{email}')

        with open(f'{os.path.dirname(os.path.abspath(__file__))}/gsh.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                _id = row[0]
                email = row[1]
                print(_id, email)
                if 1:
                    try:
                        time.sleep(5)
                        x = gsheet.is_exist(email, f'https://docs.google.com/spreadsheets/d/{_id}/')
                        if not x:
                            data.append([_id, email])
                    except gspread.exceptions.APIError:
                        permision_sheet.append([_id, email])
        with open('gsh.csv', 'w', newline='') as csvfile:
            spamwriter = csv.writer(csvfile, delimiter=' ',
                                    quotechar='|', quoting=csv.QUOTE_MINIMAL)
            for v in data:
                spamwriter.writerow(v)

        with open('gsh_permission.csv', 'w', newline='') as csvfile:
            spamwriter = csv.writer(csvfile, delimiter=' ',
                                    quotechar='|', quoting=csv.QUOTE_MINIMAL)
            for v in permision_sheet:
                spamwriter.writerow(v)
