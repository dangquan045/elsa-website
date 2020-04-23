from django.conf.urls import url
from elsawebsite import utilities_views

urlpatterns = [
    # UTILITIES  -------------------------------------------------------------------------------------------------------
    url(r"^zoho$", utilities_views.Zoho.as_view(), name="zoho"),
    url(r"^giaohang$", utilities_views.GiaoHang.as_view(), name="giaohang"),
    url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),
    url(r"^statistics", utilities_views.Statistics.as_view(), name="statistics"),
    url(r"^check-lead", utilities_views.ChechLead.as_view(), name="check-lead"),
    url(r"^ajax-filters", utilities_views.AjaxFilters.as_view(), name="statistics"),
    url(r"^redirect-view", utilities_views.RedirectWebView.as_view(), name="redirect-view"),
    url(r"^testzoho", utilities_views.TestZoho.as_view(), name="testzoho"),
    url(r"^logit", utilities_views.Logit.as_view(), name="logit"),

    # google verification
    url(r"^googlec7e62fe3a5ce64c9.html$", utilities_views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
    url(r"^googlec54ae7914c848522$", utilities_views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),
]
