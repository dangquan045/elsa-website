from django.conf.urls import url
from elsawebsite import free_campaign_views


urlpatterns = [
    url(r"^-vnforall$", free_campaign_views.LandingCovid19AllView.as_view(), name="covid19-vn"),
    url(r"^-edu2$", free_campaign_views.LandingCovid19PartnerEDU2View.as_view(), name="covid19-edu2"),
    url(r"^-vn$", free_campaign_views.LandingCovid19View.as_view(), name="landing-covid19"),
    url(r"^$", free_campaign_views.LandingCovid19GlobalView.as_view(), name="covid19-global"),
    url(r"^-id$", free_campaign_views.LandingCovid19IndoView.as_view(), name="covid19-id"),
    url(r"^-th$", free_campaign_views.LandingCovid19ThaiView.as_view(), name="covid19-th"),
    url(r"^-ja$", free_campaign_views.LandingCovid19JapanView.as_view(), name="covid19-ja"),
]
