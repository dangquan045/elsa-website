from django.conf.urls import url
from elsawebsite import landing_views_promotion, partner_views
from django.views.generic.base import RedirectView
from elsawebsite import landing_views


urlpatterns = [
    # Influencers/partner
    # url(r"^seac$", partner_views.SeacTH.as_view(), name="seacthailand-en"),
    # url(r"^yournextu$", partner_views.SeacYournextu.as_view(), name="yournextu-en"),

    # PROMOTION PAGE  --------------------------------------------------------------------------------------------------
    # Japan holiday promos
    url(r"^appspecialnpl$", RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^appspecialnph$", RedirectView.as_view(pattern_name='product', permanent=True)),
    # url(r"^testappspecial$", promotion_views.TestAppSpecial.as_view(), name="TestAppSpecial"),

    # English holiday promos
    # url(r"^xmasspecial$", promotion_views.XmasSpecial.as_view(), name="appspecial-new"),
    url(r"^appspecial$", landing_views_promotion.EmaPageRedirectTo.as_view(), name="appspecial-en"),
    # url(r"^appspecial-cd3$", promotion_views.AppSpecialCd3.as_view(), name="appspecial-cd3"),
    # url(r"^appspecial-cd4$", promotion_views.AppSpecialCd4.as_view(), name="appspecial-cd4"),
    # url(r"^promembership", promotion_views.Promembership.as_view(), name="promembership"),  # go to i18n
    url(r"^ceospecial$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^day7special$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^emailspecial$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^holidayspecial$", landing_views_promotion.EmaPageRedirectTo.as_view(), name="holidayspecial"),
    url(r"^welcomespecial$", landing_views_promotion.EmaPageRedirectTo.as_view(), name="welcomespecial"),
    # url(r"^welcomespecial-en$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),
    # url(r"^fbspecial$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    # url(r"^press$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^erg$",  RedirectView.as_view(pattern_name='product', permanent=True)),

    # VN holiday promos
    # url(r"^fbinbox", landing_views_promotion.FBInboxEN.as_view(), name="fbinbox"),
    # url(r"^appspecial-vn$", landing_views_promotion.AppSpecialVN.as_view(), name="appspecial-vn"),
    # url(r"^ceospecial-vn$", landing_views_promotion.CEOSpecialVN.as_view(), name="ceospecial-vn"),
    # url(r"^day7special-vn$", landing_views_promotion.Day7SpecialVN.as_view(), name="day7special-vn"),
    # url(r"^elsasupersale-vn$", landing_views_promotion.SuperSaleVN.as_view(), name="elsasupersale-vn"),
    # url(r"^emailspecial-vn$", landing_views_promotion.EmailSpecialVN.as_view(), name="emailspecial-vn"),
    # url(r"^fbspecial-vn$", landing_views_promotion.FacebookVN.as_view(), name="fbspecial-vn"),
    # url(r"^holidaySpecial-vn$", landing_views_promotion.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
    # url(r"^vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
    # url(r"^e-e-learning$", landing_views_promotion.Mutsuo.as_view(), name="e-e-learning"),

    # Global landing page
    # url(r"^aff$", landing_views.LandingPageAffiliate.as_view(), name="aff"),

    # unused
    # url(r"^new-package$", landing_views.ElsaVNSPECIALNEWPRICE.as_view(), name="promo-vn-special-new"),
    # url(r"^2y-package$", landing_views.ElsaVNSPECIALTWOYEAR.as_view(), name="promo-vn-special-new-package"),

    # referral
    url(r"^referral/$", RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^referral/(?P<encoded_string>.*)/$", RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^welcome$", RedirectView.as_view(pattern_name='product', permanent=True)),
]


