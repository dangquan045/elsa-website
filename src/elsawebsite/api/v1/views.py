"""
Elsa Corp

@author: João Nuno
@email: joao@elsanow.io
@date: 2016 February 13
"""

from django.http import HttpResponse
from django.views.generic import View


class MessageView(View):

    def post(self, *args, **kwargs):
        """

        :param args:
        :param kwargs:
        :return:
        """