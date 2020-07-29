from django.conf.urls import url
from elsawebsite import promotion_views, partner_views
from django.views.generic.base import RedirectView
from elsawebsite import landing_views


urlpatterns = [
    # Influencers/partner
    url(r"^seac$", partner_views.SeacTH.as_view(), name="seacthailand-en"),
    url(r"^yournextu$", partner_views.SeacYournextu.as_view(), name="yournextu-en"),

    # PROMOTION PAGE  --------------------------------------------------------------------------------------------------
    # Japan holiday promos
    url(r"^appspecialnpl$", promotion_views.AppSpecialnpl.as_view(), name="appspecialnpl"),
    url(r"^appspecialnph$", promotion_views.AppSpecialnph.as_view(), name="appspecialnph"),
    url(r"^testappspecial$", promotion_views.TestAppSpecial.as_view(), name="TestAppSpecial"),

    # English holiday promos
    url(r"^xmasspecial$", promotion_views.XmasSpecial.as_view(), name="appspecial-new"),
    url(r"^appspecial$", promotion_views.AppSpecialEN.as_view(), name="appspecial-en"),
    url(r"^appspecial-cd3$", promotion_views.AppSpecialCd3.as_view(), name="appspecial-cd3"),
    url(r"^appspecial-cd4$", promotion_views.AppSpecialCd4.as_view(), name="appspecial-cd4"),
    # url(r"^promembership", promotion_views.Promembership.as_view(), name="promembership"),  # go to i18n
    url(r"^ceospecial$", promotion_views.CEOSpecialEN.as_view(), name="ceospecial-en"),
    url(r"^day7special$", promotion_views.Day7SpecialEN.as_view(), name="day7special-en"),
    url(r"^emailspecial$", promotion_views.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^erg$", promotion_views.ERG.as_view(), name="erg"),
    url(r"^holidayspecial$", promotion_views.HolidaySpecial.as_view(), name="holidayspecial"),
    url(r"^fbspecial$", promotion_views.FacebookEN.as_view(), name="fbspecial-en"),
    url(r"^press$", promotion_views.PressVN.as_view(), name="press"),
    url(r"^welcomespecial$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    url(r"^welcomespecial-en$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),

    # VN holiday promos
    url(r"^fbinbox", promotion_views.FBInboxEN.as_view(), name="fbinbox"),
    url(r"^appspecial-vn$", promotion_views.AppSpecialVN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-vn$", promotion_views.CEOSpecialVN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-vn$", promotion_views.Day7SpecialVN.as_view(), name="day7special-vn"),
    url(r"^elsasupersale-vn$", promotion_views.SuperSaleVN.as_view(), name="elsasupersale-vn"),
    url(r"^emailspecial-vn$", promotion_views.EmailSpecialVN.as_view(), name="emailspecial-vn"),
    url(r"^fbspecial-vn$", promotion_views.FacebookVN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-vn$", promotion_views.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
    url(r"^vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
    url(r"^e-e-learning$", promotion_views.Mutsuo.as_view(), name="e-e-learning"),

    # Old links (redirected)
    url(r"^appspecial-en$", promotion_views.AppSpecialEN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-en$", promotion_views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-en$", promotion_views.Day7SpecialEN.as_view(), name="day7special-vn"),
    url(r"^emailspecial-en$", promotion_views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
    url(r"^falldeal$", RedirectView.as_view(pattern_name='emailspecial-en', permanent=True)),
    url(r"^fbspecial-en$", promotion_views.FacebookEN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-en$", promotion_views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
    url(r"^vipdeal$", RedirectView.as_view(pattern_name='ceospecial-en', permanent=True)),
    url(r"^specialdeal$", RedirectView.as_view(pattern_name='appspecial-en', permanent=True)),

    #Global landing page
    url(r"^aff$", landing_views.LandingPageAffiliate.as_view(), name="aff"),
    url(r"^new-package$", landing_views.ElsaVNSPECIALNEWPRICE.as_view(), name="promo-vn-special-new"),
    # url(r"^2y-package$", landing_views.ElsaVNSPECIALTWOYEAR.as_view(), name="promo-vn-special-new-package"),

    # referral
    url(r"^referral/$", promotion_views.ReferralView.as_view(), name="referral"),
    url(r"^referral/(?P<encoded_string>.*)/$", promotion_views.ReferralView.as_view(), name="referral"),
]


