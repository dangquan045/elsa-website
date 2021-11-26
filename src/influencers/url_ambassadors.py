from django.conf.urls import url, include
from influencers import ambassador_views


urlpatterns = [
	url(r"^(?P<ambassador_id>.*)/$", ambassador_views.AmbassadorView.as_view(), name="ambassador")
]
