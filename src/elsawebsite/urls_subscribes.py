from django.conf.urls import url
from elsawebsite import subscribes_views

urlpatterns = [
    url(r"^process$", subscribes_views.ProcessView.as_view(), name="process"),
    url(r"^package", subscribes_views.package, name="package"),
    url(r"^signup$", subscribes_views.SignUpView.as_view(), name="signUp"),
    url(r"^passwordReset$", subscribes_views.resetPassword, name="passwordReset"),
]
