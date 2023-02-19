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
    url(r"^appspecialnpl$", landing_views_promotion.AppSpecialnpl.as_view(), name="appspecialnpl"),
    url(r"^appspecialnph$", landing_views_promotion.AppSpecialnph.as_view(), name="appspecialnph"),
    # url(r"^testappspecial$", promotion_views.TestAppSpecial.as_view(), name="TestAppSpecial"),

    # English holiday promos
    # url(r"^xmasspecial$", promotion_views.XmasSpecial.as_view(), name="appspecial-new"),
    url(r"^appspecial$", landing_views_promotion.AppSpecialEN.as_view(), name="appspecial-en"),
    # url(r"^appspecial-cd3$", promotion_views.AppSpecialCd3.as_view(), name="appspecial-cd3"),
    # url(r"^appspecial-cd4$", promotion_views.AppSpecialCd4.as_view(), name="appspecial-cd4"),
    # url(r"^promembership", promotion_views.Promembership.as_view(), name="promembership"),  # go to i18n
    url(r"^ceospecial$", landing_views_promotion.CEOSpecialEN.as_view(), name="ceospecial-en"),
    url(r"^day7special$", landing_views_promotion.Day7SpecialEN.as_view(), name="day7special-en"),
    url(r"^emailspecial$", landing_views_promotion.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^holidayspecial$", landing_views_promotion.HolidaySpecial.as_view(), name="holidayspecial"),
    url(r"^welcomespecial$", landing_views_promotion.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    # url(r"^welcomespecial-en$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),
    # url(r"^fbspecial$", promotion_views.FacebookEN.as_view(), name="fbspecial-en"),
    # url(r"^press$", promotion_views.PressVN.as_view(), name="press"),
    url(r"^erg$", landing_views_promotion.ERG.as_view(), name="erg"),

    # VN holiday promos
    # url(r"^fbinbox", promotion_views.FBInboxEN.as_view(), name="fbinbox"),
    url(r"^appspecial-vn$", landing_views_promotion.AppSpecialVN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-vn$", landing_views_promotion.CEOSpecialVN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-vn$", landing_views_promotion.Day7SpecialVN.as_view(), name="day7special-vn"),
    # url(r"^elsasupersale-vn$", promotion_views.SuperSaleVN.as_view(), name="elsasupersale-vn"),
    url(r"^emailspecial-vn$", landing_views_promotion.EmailSpecialVN.as_view(), name="emailspecial-vn"),
    # url(r"^fbspecial-vn$", promotion_views.FacebookVN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-vn$", landing_views_promotion.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
    # url(r"^vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
    # url(r"^e-e-learning$", promotion_views.Mutsuo.as_view(), name="e-e-learning"),

    # Global landing page
    # url(r"^aff$", landing_views.LandingPageAffiliate.as_view(), name="aff"),

    # unused
    # url(r"^new-package$", landing_views.ElsaVNSPECIALNEWPRICE.as_view(), name="promo-vn-special-new"),
    # url(r"^2y-package$", landing_views.ElsaVNSPECIALTWOYEAR.as_view(), name="promo-vn-special-new-package"),

    # referral
    url(r"^referral/$", landing_views_promotion.ReferralView.as_view(), name="referral"),
    url(r"^referral/(?P<encoded_string>.*)/$", landing_views_promotion.ReferralView.as_view(), name="referral"),
    url(r"^main-pro$", landing_views_promotion.MainPro.as_view(), name="main-pro"),
    url(r"^welcome$", landing_views_promotion.WelcomeEmail.as_view(), name="welcome"),
    # TODO: create new template for premium
    # url(r"^premium$", landing_views_promotion.MainProPremium.as_view(), name="product_premium"),
]


