from django.shortcuts import render
from django.views import View


class BaseInf(View):
    get_template = 'pages/misslan_template.html'
    params = {
        "name": 'Elsa',
        "discount_code": 'TELVI',
        "paypal_ID": ''
    }

    def get(self, request):
        return render(request, self.get_template, self.params)


class BaseMissLan(BaseInf):
    # MISS LAN Templates (with 6-month, no 1-month)
    get_template = 'pages/misslan_template.html'
    

class BaseEnglishNewPrice(BaseInf):
    get_template = 'promo_campaigns/english_template_newprice.html'


class BaseJapaneseNewPrice(BaseInf):
    # 99.99$ / 499
    get_template = 'promo_campaigns/japan_template_newprice.html'

# English - Chinese ----------------------------------------------------------------------------------------------------
class Choimirai(View):
    def get(self, request):
        return render(request, 'pages/choimirai.html', {
            "name": "The Choimirai Company",
            "discount_code": "Choimirai",
            "paypal_ID": "5F99H7SZ9EEJA",  # regular button, shopping cart, vu@elsanow.io
        })


class Phil(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_chinese_template.html', {
            "name": "English Excellence",
            "buy_one_year_get_three_month": "none !important",
            "offer_valid": "5/28 - 06/03",
            "discount_code": "EE",
            "paypal_ID": "Z8TNPR8APNG9G",  # buy now
            "influencer_logo_img": "EE-Logo"
        })


# # $300 / $59.99 ------------------------------------------------------------------------------------------------------
class Aesla(View):
    # $300 / $59.99
    def get(self, request):
        return render(request, 'pages/aesla.html')


class AmericanAccentCourse(View):
    # $300 / $59.99
    def get(self, request):
        return render(request, 'pages/AmericanAccentCourse.html')


class EnglishFluently(View):
    # $300 / $59.99
    def get(self, request):
        return render(request, 'pages/speakEnglishFluently.html')


# BaseJapaneseNewPrice -------------------------------------------------------------------------------------------------
class Ayni(BaseJapaneseNewPrice):
    params = {
            "name": "AYNI",
            "discount_code": "AYNI",
            "paypal_ID": "2F66Y5PC32RPY",  # buy now
        }


class Kinyuunikki(BaseJapaneseNewPrice):
    params = {
            "name": "Kinyuunikki",
            "discount_code": "kinyuunikki",
            "bogo_display": "block",
            "offer_valid_en": "20/12/2019 - 05/01/2019",
            "paypal_ID": "ZSM9E76D27FYS",  # buy now
        }


# BaseEnglishNewPrice --------------------------------------------------------------------------------------------------
class MikaringoJuice(BaseEnglishNewPrice):
    params = {
            "name": "Mikaringo Juice",
            "discount_code": "MIKARINGOJUICE",
            "paypal_ID": "D9YK9T9JVD3VA",  # buy now
    }


class Brazil(BaseEnglishNewPrice):
    params = {
            "name": "Hilas Costas",
            "discount_code": "BRAZIL",
            "paypal_ID": "BY3YB7WZ5WL5G",  # buy noww
    }


class Son(BaseEnglishNewPrice):
    params = {'paypal_ID': '36P4YHTQQY4XE'}


class MakeEasierYourLearning(BaseEnglishNewPrice):
    params = {
            "name": "Make Easier Your Learning",
            "discount_code": "makeeasieryourlearning",
            # "paypal_ID": "XEQBKYSNMDYB4", #shopping cart
            "paypal_ID": "8XP2P3H4A6M2J",  # buy now
    }


class NikPeachey(BaseEnglishNewPrice):
    params = {
            "name": "Nik Peachey",
            "discount_code": "NikPeachey",
            # "paypal_ID": "8U2ZCGL62A68E", #shopping cart
            "paypal_ID": "Q272QVEGQ8SB8",  # buy now
    }


class SantaBanta(BaseEnglishNewPrice):
    params = {
            "name": "Santabanta",
            "discount_code": "SANTABANTA",
            "paypal_ID": "88T7L55M3UPBY",  # buy now
    }


class TechboxHindi(BaseEnglishNewPrice):
    params = {
            "name": "Techbox Hindi",
            "discount_code": "TECHBOXHINDI",
            "paypal_ID": "WVRS44ZC6GJA2",  # buy now
    }


class ToFluency(BaseEnglishNewPrice):
    params = {
            "name": "To Fluency",
            "discount_code": "TOFLUENCY",
            # "paypal_ID": "TGU93G5JKFUGC", #shopping cart
            "paypal_ID": "453CPF69MB5WS",  # buy now
    }


# BaseMissLan ----------------------------------------------------------------------------------------------------------
class MissLan(BaseMissLan):
    params = {
            "name": "Miss Lan",
            "discount_code": "talk2misslan",
            # "paypal_ID": "QSWC72MNENPWA", #shopping cart
            "paypal_ID": "8JUX86JK3X932",  # buy now
        }


class MyNguyen(BaseMissLan):
    params = {
            "name": "My Nguyen",
            "discount_code": "MyNguyen",
            # "paypal_ID": "J7A77H2MD7ZZ8",
            "paypal_ID": "XWUEBGJYU8DYQ",  # buy now
        }


class NgocBach(BaseMissLan):
    params = {
            "name": "Ngoc Bach",
            "discount_code": "NGOCBACH",
            # "paypal_ID": "KZJBS9LPKUFUG", #add to cart
            "paypal_ID": "ZT74EVXT8JB22",  # buy now
        }


class NgoDat(BaseMissLan):
    params = {
            "name": "Dat Ngo with ELSA",
            "discount_code": "ngotongminhdat",
            "paypal_ID": "MJG42MHQ9Q3KG",  # buy now
        }


class NhiTran(BaseMissLan):
    params = {
            "name": "Nhi Tran",
            "discount_code": "NhiTran",
            # "paypal_ID": "5X7984NERRZ22", #shopping cart
            "paypal_ID": "ARB3H3KWRXW9E",  # buy now
        }


class NoiChuan(BaseMissLan):
    params = {
            "name": "Tu Hoc Noi Chuan Giong My",
            "discount_code": "tu-hoc-noi-chuan-giong-my",
            # "paypal_ID": "3G9PT3J9N53DU", #shopping cart
            "paypal_ID": "TBULNHTDUBQ92",  # buy now
        }


class OpenM(BaseMissLan):
    params = {
            "name": "OPENM",
            "discount_code": "OPENM",
            "paypal_ID": "D8FZJ5KRZ98QG",  # vu@elsanow.io
        }


class PhatNguyen(BaseMissLan):
    params = {
            "name": "PHAT NGUYEN",
            "discount_code": "PHATNGUYEN",
            "paypal_ID": "R2Y3J8N27DCDC",
        }


class PhucNguyen(BaseMissLan):
    params = {
            "name": "PHUC NGUYEN",
            "discount_code": "PHUCNGUYEN",
            "paypal_ID": "7QVQZTDGU4HH4",
        }


class SeanLaurence(BaseMissLan):
    params = {
            "name": "Sean Laurence",
            "discount_code": "laurence.sean",
            # "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
            "paypal_ID": "F89UBURUPW9B8",  # buy now
        }


class Singapore(BaseMissLan):
    params = {
            "name": "Singapore",
            "discount_code": "ELSASINGAPORE",
            # "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
            "paypal_ID": "JAREFM6GFTG62",  # buy now
        }


class ThaiDinh(BaseMissLan):
    params = {
            "name": "Thai Dinh",
            "discount_code": "ThaiDinh",
            # "paypal_ID": "AQB7CJK99ANPL", #shopping cart
            "paypal_ID": "9GUGN5LFR93GA",  # buy now

        }


class ThanhLam(BaseMissLan):
    params = {
            "name": "Thanh Lam",
            "discount_code": "ThanhLam",
            # "paypal_ID": "MT78WZU2Z63C8", #shopping cart
            "paypal_ID": "ARB3H3KWRXW9E",  # buy now
        }


class TrangDang(BaseMissLan):
    params = {
            "name": "Trang Dang",
            "discount_code": "TrangDang",
            # "paypal_ID": "KZJBS9LPKUFUG", #add to cart
            "paypal_ID": "AHWZNSJZM7EY8",  # buy now
        }


class TrucQuynh(BaseMissLan):
    params = {
            "name": "Truc Quynh",
            "discount_code": "TRUCQUYNH",
            "paypal_ID": "EN8D48XKH3JH2",  # buy now
        }


class Willielts(BaseMissLan):
    params = {
            "name": "Will IELTS",
            "discount_code": "willielts",
            # "paypal_ID": "HFPSGEK5XCTG2", #shopping cart
            "paypal_ID": "SAL9TQAE98Y4J",  # buy now
        }


class Vacc(BaseMissLan):
    params = {
            "name": "VACC2017",
            "discount_code": "VACC2017",
            # "paypal_ID": "6LKUCWGRJFHUU", #shopping cart
            "paypal_ID": "KTN2WAY2AKUSQ",  # buy now
        }


class VietLuan(BaseMissLan):
    params = {
            "name": "Hotrovietluan with ELSA",
            "discount_code": "HOTROVIETLUAN",
            "paypal_ID": "VCHWCFV6Y89B4",  # buy now
        }


class UCAN(BaseMissLan):
    params = {
            "name": "UCAN",
            "discount_code": "UCAN",
            # "paypal_ID": "8D7XNDNMAZGNY", #shopping cart
            "paypal_ID": "KG4ANL29YBQSU",  # buy now
        }


class APC(BaseMissLan):
    params = {
            "name": "APC",
            "discount_code": "APC",
            "paypal_ID": "JPYP47ZF8Z7CN",  # shopping cart
            "discount": "20%",
        }


class ASEM(BaseMissLan):
    params = {
            "name": "ASEMLINK",
            "discount_code": "ASEMLINK",
            "paypal_ID": "Z7YXU5KKQ4MSQ",  # shopping cart
        }


class BacDuong(BaseMissLan):
    params = {
            "name": "Bac Duong",
            "discount_code": "BacDuong",
            # "paypal_ID": "F6G98ETB3NW66",  # shopping cart
            "paypal_ID": "AH83J62JZMZHQ",  # buy now
        }


class CoQuynh(BaseMissLan):
    params = {
            "name": "Co Quynh",
            "discount_code": "CoQuynh",
            "paypal_ID": "SFAP8SWFGBNBG",  # buy now
        }


class DreamPlex(BaseMissLan):
    params = {
            "name": "DreamPlex",
            "discount_code": "DreamPlex",
            "paypal_ID": "VDTJ9GDLPDLB8",  # shopping cart
            "discount": "10%",
        }


class ECCYL(BaseMissLan):
    params = {
            "name": "ECCYL",
            "discount_code": "ECCYL",
            "paypal_ID": "XUSW2C2HHRAYL",  # buy now
        }


class EnglishVlog(BaseMissLan):
    params = {
            "name": "EnglishVlog",
            "discount_code": "EnglishVlog",
            "paypal_ID": "MQPG37485YVKE",  # buy now
        }


class FptDay(BaseMissLan):
    params = {
            "name": "Elsa",
            "discount_code": "FPTDAY",
            # "paypal_ID": "EWHE95J5VH9NY", #shopping cart
            "paypal_ID": "7R5YZNCS796RL",  # buy now
        }


class FreeShare(BaseMissLan):
    params = {
            "name": "Free Share",
            "discount_code": "FREESHARE",
            "paypal_ID": "JEUL2KKQTHXUU",  # buy now
        }


class HoaVan(BaseMissLan):
    params = {
            "name": "Hoa Van",
            "discount_code": "HoaVan",
            # "paypal_ID": "WDNRXMJ47U4T2", #shopping cart
            "paypal_ID": "6UWD9Y2KZGCEE",  # buy now
        }


class HocTiengAnhTronDoi(BaseMissLan):
    params = {
            "name": "Hoctienganhtrondoi",
            "discount_code": "Hoctienganhtrondoi",
            "paypal_ID": "94DB85ZL4ECSN",  # buy now
        }


class TiengAnhCoThuy(BaseMissLan):
    params = {
            "name": "Tieng anh Co Thuy with ELSA",
            "discount_code": "tienganhcothuy",
            "paypal_ID": "UXK6S843YC7BE",  # buy now
        }


class IDP(BaseMissLan):
    params = {
            "name": "IDP",
            "congrats_msg": "Congratulations!",
            "discount_code": "IDP",
            "paypal_ID": "CUUN5TZGPQYU8",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        }


class IELTS(BaseMissLan):
    params = {
            "name": "TU HOC IELTS 9.0",
            "congrats_msg": "Congratulations!",
            "discount_code": "IELTS",
            "paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        }


class MaxIP(BaseMissLan):
    params = {
            "name": "MAXIP",
            "congrats_msg": "Congratulations!",
            "discount_code": "MAXIP",
            "paypal_ID": "3G2VBYDY9M7AG",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        }


class CleverSun(BaseMissLan):
    params = {
            "name": "CLEVERSUN",
            "congrats_msg": "Congratulations!",
            "discount_code": "CLEVERSUN",
            "paypal_ID": "EMPCCK7W34D5N",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        }


class Clbsv(BaseMissLan):
    params = {
            "name": "CLBSV",
            "congrats_msg": "Congratulations!",
            "discount_code": "CLBSV",
            "paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        }


class KennyN(BaseMissLan):
    params = {
            "name": "Kenny N",
            "discount_code": "KennyN",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "NGSTJXJTHSLQC",  # buy now
        }


class KhuyenHoc(BaseMissLan):
    params = {
            "name": "IELTS - HP ACADEMY",
            "discount_code": "KHUYENHOC",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "LFHPN2CHBDJT4",  # buy now
        }


class LeKha(BaseMissLan):
    params = {
            "name": "LEKHAMART",
            "discount_code": "LEKHAMART",
            "paypal_ID": "MMX6LFTV9S9FU",  # buy now
        }


class MoonESL(BaseMissLan):
    params = {
            "name": "Moon ESL",
            "discount_code": "MoonESL",
            # "paypal_ID": "EHSNW95MCPGG2", #shopping cart
            "paypal_ID": "7TXDFAHVWWN3S",  # buy now
        }


class SieuToc(BaseMissLan):
    params = {
            "name": "Hoc Tieng Anh Sieu Toc",
            "discount_code": "SieuToc",
            # "paypal_ID": "BLAE96TWP7Z3G",
            "paypal_ID": "RFYJHXD4HRQWY",  # buy now
        }


class ThayNam(BaseMissLan):
    params = {
            "name": "Thay Nam Tieng Anh",
            "discount_code": "ThayNam",
            # "paypal_ID": "LK6R64STJARBS", #shopping cart
            "paypal_ID": "2V3RFXTJELSMC",  # buy now
        }


class TriangleEnglish(BaseMissLan):
    params = {
            "name": "Triangle English",
            "discount_code": "TriangleEnglish",
            # "paypal_ID": "SBF69NPFGWCYY", #shopping cart
            "paypal_ID": "E3BF2TBL98D74",  # buy now
        }


class TuVung(BaseMissLan):
    params = {
            "name": "Tu Vung Cot Loi",
            "discount_code": "TVCL",
            "paypal_ID": "J9H3E9G6UHN9U",  # buy now
        }


class Wao(BaseMissLan):
    params = {
            "name": "WAO",
            "discount_code": "WAO",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "RARHG84AYKU68",  # buy now
        }


class WeleVN(BaseMissLan):
    params = {
            "name": "WELEVN",
            "discount_code": "WELEVN",
            "paypal_ID": "WKFM9FY7GPBHY",  # buy now
        }


class QuynhAnh(BaseMissLan):
    params = {
            "name": "Quynh Anh Vu",
            "discount_code": "hoclieumo",
            "paypal_ID": "DZKHJ7SD728H4",  # buy now
        }


class BetterYou(BaseMissLan):
    params = {
            "name": "BETTERYOU",
            "discount_code": "BETTERYOU",
            "paypal_ID": "WBKSMJGGJX8CA",  # automated payment@elsanow.io
            # "paypal_ID": "Z8NMNFZQK3K2L", #vu@elsanow.io, buynow
        }


class ChiNguyen(BaseMissLan):
    params = {
            "name": "Chi Nguyen",
            "discount_code": "ChiNguyen",
            # "paypal_ID": "H8S7UUJ67WH38",
            "paypal_ID": "EWYQ2FANK8MVQ",  # buy now
        }


class Cindy(BaseMissLan):
    params = {
            "name": "Cindy",
            "discount_code": "Cindy",
            # "paypal_ID": "3HZE5MVAYUPYN", #shopping cart
            "paypal_ID": "4SU3RQB97PNL8"
        }


class CongBui(BaseMissLan):
    params = {
            "name": "Cong Bui",
            "discount_code": "CongBui",
            # "paypal_ID": "9NMD73X335EPA", #shopping cart
            "paypal_ID": "CNZDNR9KSWM22",  # buy now
        }


class HaBac(BaseMissLan):
    params = {
            "name": "Ha Bac",
            "discount_code": "HABAC",
            "paypal_ID": "G8B84TLX97HS2",  # buy now
        }


class HaoTruong(BaseMissLan):
    params = {
            "name": "Hao Truong",
            "discount_code": "HaoTruong",
            # "paypal_ID": "K5QS4J2SZMZCJ",
            "paypal_ID": "6FW5PN42RY5PS",  # buy now
        }


class HienHo(BaseMissLan):
    params = {
            "name": "Hien Ho",
            "discount_code": "HienHo",
            "paypal_ID": "D63H7PGX5CWP",  # old account
        }


class HocTiengAnhNhanh(BaseMissLan):
    params = {
            "name": "Hoc Tieng Anh Nhanh",
            "discount_code": "dosuong",
            "paypal_ID": "AWKGQ3ELQR75A",  # old account
        }


class KevinKien(BaseMissLan):
    params = {
            "name": "Kevin Kien",
            "discount_code": "KevinKien",
            "paypal_ID": "TPVM4FVNN2KHE",  # buy now
        }


class LearnWithTom(BaseMissLan):
    params = {
            "name": "Learn With Tom",
            "discount_code": "LEARNWITHTOM",
            "paypal_ID": "CQZADFVXWB4HU",  # buy now
        }


class MaiLam(BaseMissLan):
    params = {
            "name": "Mai Lam",
            "discount_code": "mailam_bestforyou",
            "paypal_ID": "BSXRQ2WQ6G83L",  # buy now
        }
