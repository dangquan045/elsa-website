from django.conf.urls import url, include
from . import views, check_views
from django.contrib.auth.decorators import login_required

urlpatterns = [
    # url(r"^edit/global$", views.ConfigEdit.as_view(), name="edit"),
    url(r"^edit/global$", login_required(views.ConfigEdit.as_view()), name="edit"),
    url(r"^update/dev", login_required(views.Update.as_view()), name="update-dev"),
    url(r"^edit/elsa-info", login_required(views.ConfigEditElsaInfo.as_view()), name="edit-elsa-info"),
    url(r"^edit/release", login_required(views.ConfigEditRelease.as_view()), name="edit-release"),
    url(r"^get/global", views.ConfigGet.as_view(), name="get"),
    url(r"^check-variables$", login_required(check_views.Check.as_view()), name="check"),
    url(r"^currency$", check_views.CurrencyRateView.as_view(), name="currency"),
]
