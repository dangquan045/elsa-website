from django.conf.urls import url, include
from zohoelsa import views

urlpatterns = [
	url(r"^leads-fake", views.LeadsFakeView.as_view(), name="list-lead-fake"),
]

