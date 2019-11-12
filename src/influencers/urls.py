from django.conf.urls import url, include
from influencers import views

urlpatterns = [
	url(r"^(?P<influencer_id>.*)/$", views.InfluencerView.as_view(), name="influencers")
]
