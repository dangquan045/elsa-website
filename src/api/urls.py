from django.conf.urls import url, include
from api import views

urlpatterns = [
	url(r"^getcode", views.FPTGetCode.as_view(), name="fptgetcode"),
	url(r"^webhook-zoho", views.WebhookZoho.as_view(), name="webhook-zoho"),
]

