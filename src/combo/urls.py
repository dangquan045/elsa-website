from django.conf.urls import url, include
from combo import views
from django.contrib.auth.decorators import login_required

urlpatterns = [
    url(r"^internal/tool$", login_required(views.Tool.as_view()), name="tool"),
    url(r"^internal/edit/(?P<_id>.*)/$", views.Edit.as_view(), name="edit"),
    url(r"^internal/dup/(?P<_id>.*)/$", views.Duplicate.as_view(), name="duplicate"),
    url(r"^internal/new/$", views.Add.as_view(), name="add")
]
