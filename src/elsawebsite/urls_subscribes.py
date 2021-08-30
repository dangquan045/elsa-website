from django.conf.urls import url
from elsawebsite import subscribes_views

urlpatterns = [
    url(r"^process$", subscribes_views.ProcessView.as_view(), name="subscribes-process"),
    url(r"^package", subscribes_views.package, name="subscribes-package"),
    url(r"^signup$", subscribes_views.SignUpView.as_view(), name="subscribes-signup"),
    url(r"^passwordReset$", subscribes_views.resetPassword, name="subscribes-password-reset"),
]
