from django.conf.urls import url, include
from growth import views
from django.contrib.auth.decorators import login_required

urlpatterns = [
    url(r"^(?P<url_id>[\w-]+)/$", views.GrowthLandingPage.as_view(), name="growth"),
    url(r"^internal/tool$", login_required(views.ConfigTool.as_view()), name="tool"),
    url(r"^internal/edit/(?P<_id>.*)/$", views.ConfigEdit.as_view(), name="edit"),
    url(r"^internal/dup/(?P<_id>.*)/$", views.ConfigDuplicate.as_view(), name="duplicate"),
    url(r"^internal/new/$", views.ConfigAdd.as_view(), name="add")
]
