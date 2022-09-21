from django.conf.urls import url
from django.contrib.auth.decorators import login_required

from speech_analyzer import views

urlpatterns = [
    url(r"^(?P<url_id>[\w-]+)/$", views.SALandingPage.as_view(), name="sa"),
    # url(r"^internal/tool$", login_required(views.ConfigTool.as_view()), name="tool"),
    url(r"^internal/tool$", views.ConfigTool.as_view(), name="tool"),
    url(r"^internal/edit/(?P<_id>.*)/$", views.ConfigEdit.as_view(), name="edit"),
    url(r"^internal/dup/(?P<_id>.*)/$", views.ConfigDuplicate.as_view(), name="duplicate"),
    url(r"^internal/new/$", views.ConfigAdd.as_view(), name="add")
]
