from django.shortcuts import render
from django.http import HttpResponse
from django.views import View


def index(request):
    return HttpResponse("Hello, world!")


class Test(View):
    def get(self, request):
        return HttpResponse("Hello, world!")