from django.conf.urls import url, include
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import logout_then_login
from django.views.generic.base import RedirectView

from elsawebsite import utilities_views


class AdminRedirectView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/admin/'


urlpatterns = [
    url(r'^$', utilities_views.Welcome.as_view(), name='internal'),
    url(r'^login/$', utilities_views.Login.as_view(), name='internal_login'),
    url(r'^logout/$', logout_then_login, name='internal_logout'),
    url(r'^admin/$', login_required(AdminRedirectView.as_view()), name='internal_admin'),
    url(r'^upload/$', login_required(utilities_views.Uploader.as_view()), name='internal_upload'),
    url(r'^media-files/$', login_required(utilities_views.MediaFiles.as_view()), name='internal_media_files'),
    url(r'^static-upload/$', login_required(utilities_views.UploadWebStatic.as_view()), name='internal_static_upload'),
    # UTILITIES  -------------------------------------------------------------------------------------------------------
    # url(r"^giaohang$", login_required(utilities_views.GiaoHang.as_view()), name="giaohang"),
    # url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),
    # url(r"^statistics", utilities_views.Statistics.as_view(), name="statistics"),
    url(r"^check-lead", utilities_views.ChechLead.as_view(), name="check-lead"),
    # url(r"^ajax-filters", utilities_views.AjaxFilters.as_view(), name="statistics"),
    url(r"^redirect-view", utilities_views.RedirectWebView.as_view(), name="redirect-view"),
    url(r"^logit", utilities_views.Logit.as_view(), name="logit"),

    # google verification
    url(r"^googlec7e62fe3a5ce64c9.html$", utilities_views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
    url(r"^googlec54ae7914c848522$", utilities_views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),
    # CS generate discount
    url(r"^unique-discount-code$", login_required(utilities_views.GenerateDiscountCode.as_view()), name="unique-discount-code"),
]
