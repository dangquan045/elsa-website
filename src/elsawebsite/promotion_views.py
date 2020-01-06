###################### DISCOUNT CAMPAIGNS ######################################
from django.shortcuts import render
from django.views import View
from .utils import *
logger = logging.getLogger('logdna')


class Mutsuo(View):
    def get(self, request):
        return render(request, 'promo_campaigns/special_jp_template.html', {
            'deal_name': "E-E-LEARNING",
            'discount_code': "EELEARNING",
            'paypal_code': "2TUDGGLRH44YE",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class TestAppSpecial(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
            else:
                device = "!iPhone"
        except:
            logger.debug("error geting user agent")
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'

        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Test App Special",
            'discount_code': "Test APPSPECIAL",
            'paypal_code': "EVGR8AZ6ELX2U",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device
        })


class AppSpecialnpl(View):
    def get(self, request):
        # country = get_ip(request)
        # device = ""
        # try:
        # 	user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        # 	logger.debug("user_agent: ", user_agent.lower())
        # except:
        # 	logger.debug("error geting user agent")
        page_template = 'promo_campaigns/special_jp_template.html'
        paypal_code = "JF4J2KWALZE8C"  # 9980 Yen
        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPJAPL",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'device': 'iPhone'
        })


class AppSpecialnph(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        except:
            logger.debug("error geting user agent")
        page_template = 'promo_campaigns/special_jp_template.html'
        paypal_code = "P7WQFG97GM7L4"  # 13480 Yen

        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPJAPH",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'device': 'iPhone'
        })


class AppSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        online_code = ""
        discount_code = "APPSPECIAL"
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
            else:
                device = "!iPhone"
        except:
            logger.debug("error geting user agent")
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "VF6DFYDBH2M8Q"
            discount_code = "APPSPECIAL"
            online_code = "APPVI"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            if device == "iPhone":
                paypal_code = "GHCUA848T8P6W"
            else:
                paypal_code = "VSM8WTHTL2UV2"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "MSHWPYTWTD57C"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "Z65DUWK3TE4JC"
        else:
            if(country == 'US'):
                if device == "iPhone":
                    paypal_code = "THVGEBS48992E"
                else:
                    paypal_code = "XAEXLDNRL5XEC"
            else:
                paypal_code = "PUCPFPHZ3PNSN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page appspecial from country %s, Paypal code: %s" %
                    (country, paypal_code))
        print("landing_page: %s" % page_template)
        return render(request, page_template, {
            'deal_name': "App Special",
            'pixel_id': "1932551870109661",
            'online_code': online_code,
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device
        })


class SeacTH(View):
    page_template = 'promo_campaigns/seac_tl_template.html'
    paypal_code = "AW8HVUM8ZBRHG"
    title = 'ELSA-SEACThailand'

    def get(self, request):
        country = get_ip(request)
        device = "!iPhone"
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
        except:
            logger.error('Failed to get user agent')

        return render(request, self.page_template, {
            'title': self.title,
            'discount_code': "",
            'paypal_code': self.paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device
        })


class SeacYournextu(SeacTH):
    page_template = 'promo_campaigns/seac_yournextu_template.html'
    paypal_code = 'SC7NU47SY597E'
    title = 'ELSA-SEACThailand-Yournextu'


class AppSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI",
            'online_code': "APPVI",
            'paypal_code': "VF6DFYDBH2M8Q",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class AppSpecialCd3(View):
    def get(self, request):
        page_template = 'promo_campaigns/appspecial-cd3.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI02",
            'online_code': "APPVI",
            'paypal_code': "VF6DFYDBH2M8Q",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class AppSpecialCd4(View):
    def get(self, request):
        page_template = 'promo_campaigns/appspecial-cd4.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI03",
            'online_code': "APPVI",
            'paypal_code': "YN6AHRJX9PJE4",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class Promembership(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/promembership_vn_template.html'
            paypal_code = "VF6DFYDBH2M8Q"
        elif(request.LANGUAGE_CODE == 'ja'):
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "8RMNU457L6Q8G"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "285VUTEEEC7HY"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "TPE9YY5TLN9WA"
        else:
            if(country == 'US'):
                paypal_code = "THVGEBS48992E"
            else:
                paypal_code = "PUCPFPHZ3PNSN"
            page_template = 'promo_campaigns/new_holiday_template.html'

        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPSPECIALVN",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': 'iPhone'
        })


class XmasSpecial(View):
    def get(self, request):
        country = get_ip(request)
        if (country == 'VN'):
            page_template = 'promo_campaigns/xmas_template_appspecial.html'
            paypal_code = "VF6DFYDBH2M8Q"
            discount_code = "EMAVIXM"
        elif (country == 'JP'):
            page_template = 'promo_campaigns/xmas_template_jp_appspecial.html'
            paypal_code = "8RMNU457L6Q8G"
            discount_code = "EMAJPXM"
        else:
            page_template = 'promo_campaigns/xmas_template_en_appspecial.html'
            paypal_code = "PUCPFPHZ3PNSN"
            discount_code = "EMAENXM"
        return render(request, page_template, {
            'deal_name': "Xmas Special",
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
        })


class CEOSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "LEQW3MNX89J2U"
            online_code = "EMAVICE"
        elif(country == 'JP'):
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
        else:
            if(country == 'US'):
                paypal_code = "4E5486RLH4Y9U"
            else:
                paypal_code = "2W5EKE7QHVTJC"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page CEO special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'deal_name': "VIP",
            'pixel_id': "1932551870109661",
            'discount_code': "CEO_GIFT",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class CEOSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "VIP",
            'discount_code': "CEO_GIFTVN",
            'online_code': "EMAVICE",
            'paypal_code': "LEQW3MNX89J2U",
            'facebook_ids': facebook_ids()
        })


class Day7SpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "TB9CU9JZNR3PN"
            online_code = "EMAVID7"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V69SW9JZ92ZBC"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "2NW9RUD95XQVC"
        else:
            if(country == 'US'):
                paypal_code = "TXGEVJJ66WJVQ"
            else:
                paypal_code = "D45K8Z8WEAZ3W"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Day 7 special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Day 7",
            'discount_code': "DAY7",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class Day7SpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Day 7",
            'discount_code': "DAY7VN",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class ERG(View):
    def get(self, request):

        paypal_code = "5CX42RTF7MW34"
        discount_code = "ERGUS01"
        page_template = 'promo_campaigns/custom_discount_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "ERG",
            'discount_code': discount_code,
            'online_code': "ERG",
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': "US"
        })


class EmailSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            discount_code = "EMAILSPECIALVN"
            online_code = "EMAVIEM"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
            discount_code = "EMAILSPECIALJP"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU"
            discount_code = "EMAILSPECIALIN"
        else:
            if(country == 'US'):
                paypal_code = '4E5486RLH4Y9U'
                discount_code = "EMAILSPECIALUS"
            else:
                paypal_code = "2W5EKE7QHVTJC"
                discount_code = "EMAILSPECIALEN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Email special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Email Special",
            'discount_code': discount_code,
            'online_code': online_code,
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class EmailSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Email Special",
            'discount_code': "EMAILSPECIALVN",
            'online_code': "EMAVIEM",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class PressVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Press",
            'discount_code': "PRESS",
            'paypal_code': "CL85RC8K2Y8X2",
            'show_teacher': True,
            'facebook_ids': facebook_ids()
        })


class FBInboxEN(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        # logger.info("User visit landing page FB Inbox from country {}, Paypal code: {}".format(
        # 	country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "FB Inbox",
            'discount_code': "FBINBOXEN",
            'paypal_code': "2W5EKE7QHVTJC",
            'facebook_ids': facebook_ids()
        })


class EPower(View):
    def get(self, request):
        return render(request, 'pages/epower.html', {
            'deal_name': "E-Power",
            'discount_code': "E-Power",
            'paypal_ID': "WN65U5JL597G2"
        })


class FacebookEN(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "XJMSSCHS29P46"
        # elif(country == 'JP'):
        # 	page_template = 'promo_campaigns/new_holiday_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        return render(request, page_template, {
            'country': country,
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialEN",
            'pixel_id': '212966222830033',
            'paypal_code': "USREVDKDKHTP4",
            'facebook_ids': facebook_ids()
        })


class FacebookVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialVN",
            'pixel_id': '212966222830033',
            'paypal_code': "XJMSSCHS29P46",
            'facebook_ids': facebook_ids()
        })


class HolidaySpecial(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            discount_code = "HolidaySpecialVN"
            online_code = "EMAVIHO"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "KHGY4WWGH84LW"
            discount_code = "HolidaySpecialJP"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU"
            discount_code = "HolidaySpecialIN"
        elif(country == "TH"):
            page_template = "promo_campaigns/new_holiday_template.html"
            paypal_code = "XRHWN6VJJQ448"
            discount_code = "HolidaySpecialTH"
        else:
            if(country == 'US'):
                paypal_code = 'CGEZT46TV7V26'
                discount_code = "HolidaySpecialUS"
            else:
                paypal_code = "UYLT2LMLEB4XQ"
                discount_code = "HolidaySpecialEN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Holiday special from country {}, Paypal code: {}".format(
            country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Holiday Special",
            'online_code': online_code,
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class HolidaySpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Holiday Special",
            'discount_code': "HolidaySpecialVN",
            'online_code': "EMAVIHO",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class Singles(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SINGLES",
            'paypal_code': "ZJS66949GZRGS",
            'offer_valid': "OFFER VALID FOR 11/11",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important'
        })


class SpecialOffer(View):
    def get(self, request):
        return render(request, 'promo_campaigns/holidayspecial_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SPECIALOFFER",
            'congrats_msg': "Congratulations!",
            'paypal_code': "ZHG5GCLX5CG54",
            'offer_valid': "OFFER VALID FOR 48 HOURS",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'none !important'
        })


class SuperSaleVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Elsa Super Sale",
            'discount_code': "ElsaSuperSaleVN",
            'paypal_code': "J7JHVNTAFY4YS",
            'facebook_ids': facebook_ids()
        })


class WelcomeSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "VGLGFYH7UBDLW"
            online_code = "EMAVIWE"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V5P6ARL85JTXC"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "SPMCT5SJFDGKN"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "VXCNXYXD6Q36L"
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "87BYPUDQQW4H2"
        logger.info("User visit landing page Welcome special from country {}".format(country))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Welcome",
            'discount_code': "WelcomeSpecial",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'country': country,
            'facebook_ids': facebook_ids()
        })

###################### END DISCOUNT CAMPAIGNS ############g##########################