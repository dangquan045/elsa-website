from django.conf.urls import url, include
from dhl import views

urlpatterns = [
	url(r"^testdhl", views.TestDHL.as_view(), name="testdhl"),
	url(r"^dhl-tracking", views.NewTracking.as_view(), name="tracking"),
	url(r"^dhl-sms-tracking", views.SMSTracking.as_view(), name="sms-tracking"),
]
