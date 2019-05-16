from django.conf.urls import url, include
from dhl import views

urlpatterns = [
	url(r"^testdhl", views.TestDHL.as_view(), name="testdhl"),
]
