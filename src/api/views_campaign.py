
import re
import os
import time as tm
from urllib import parse

import boto3

from boto3.dynamodb.conditions import Key
from django.http import HttpResponse
from django.shortcuts import render, redirect
from datetime import timedelta, datetime, time

from django.template import Template, RequestContext
from django.utils import timezone
from django.conf import settings
from django.views import View
from django.template.loader import get_template

from api.models_campaign import (
    VipWaitingList, 
    CampaignRegistration, 
    CampaignActionType,
    CampaignK12Registration,
    CampaignK12EntryIDs
)
from helper import profile as pf
from elsawebsite.utils import (
    email, zoho
)

import json
import logging


PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class VipWaittingEmailTmp(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        # obj = VipWaitingList.get(email)
        data = {
            'email': _email,
            'link': link,
        }
        template = 'emails/campaign/vip-waiting-2020-mail.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-mail-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-mail-ja.html'
        return render(request, template, context=data)


class VipWaittingEmail(View):
    def get(self, request):
        _email = request.GET.get('email').strip().replace(' ', '+')
        link = request.GET.get('link')
        if not _email:
            return HttpResponse('Not Found!', status=404)
        email_ = parse.unquote(_email)
        obj = VipWaitingList.get(email_)
        if not obj:
            return HttpResponse('Not Found!', status=404)
        lang = obj.lang
        email_subject = "Help me become ELSA VIP!"
        if lang == 'vi':
            email_subject = "Hãy giúp mình trở thành thành viên VIP của ELSA"
        elif lang == 'ja':
            email_subject = "ELSA VIPになるのを助けてください！"

        template = 'emails/campaign/vip-waiting-2020-email.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-email-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-email-ja.html'
        data = {
            'email': _email,
            'link': link,
            'lang': obj.lang,
            'subject': email_subject,
        }
        return render(request, template, context=data)

    def post(self, request):
        _to = re.compile("[,;\s]+").split(request.POST.get('to', ''))
        _from = request.POST.get('from')
        _to.append(_from)
        to_ = [parse.unquote(_) for _ in _to]
        from_ = parse.unquote(_from)
        _subject = request.POST.get('subject')
        template = f'emails/campaign/vip-waiting-2020-mail.html'
        lang = request.POST.get('lang')
        email_subject = _subject or "Help me become ELSA VIP!"
        if lang == 'vi':
            template = f'emails/campaign/vip-waiting-2020-mail-vi.html'
            email_subject = _subject or "Hãy giúp mình trở thành thành viên VIP của ELSA"
        elif lang == 'ja':
            template = f'emails/campaign/vip-waiting-2020-mail-ja.html'
            email_subject = _subject or "ELSA VIPになるのを助けてください！"
        htmly = get_template(template)
        html_content = htmly.render({'link': request.POST.get('link')})
        plaintext = get_template(f'emails/campaign/vip-waiting-2020-mail.txt')
        text_content = plaintext.render({'link': request.POST.get('link')})
        try:
            email.send_mail_v2_user(
                from_, to_, email_subject, text_content, html_content,
                tracking_category=('VIP Waiting List Invitation',)
            )
            send = 'done'
        except:
            send = 'fail'
        lang = request.POST.get('lang', 'en')
        data = {
            'email': from_,
            'link': request.POST.get('link'),
            'send': send,
            'lang': lang,
            'subject': email_subject
        }
        template = 'emails/campaign/vip-waiting-2020-email.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-email-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-email-ja.html'
        return render(request, template, context=data)


class VipWaittingList(View):
    def validate_email(self, email):
        return False

    @pf.run_async_in_thread
    def write_dynamo_record(self, obj):
        data = {
            "back_link": obj.invite_link,
            "created_at": round(tm.time()),
            "email": obj.email,
            "ordering": obj.get_order(),
            "campaign_code": obj.campaign,
            "referral_id": obj.get_referral_id(),
            "updated_at": round(tm.time())
        }
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.put_item(Item=data, ReturnValues='ALL_OLD')
        if str(response.get('ResponseMetadata', {}).get('HTTPStatusCode')) == '200':
            return True
        return ValueError(f'Insert Fail {json.dumps(response)}')

    def get_invite_number(self, obj):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.query(
            IndexName='email-campaign_code-index',
            KeyConditionExpression=Key('email').eq(obj.email) & Key('campaign_code').eq(obj.campaign)
        )
        # return response['Count']
        if len(response['Items']) > 0:
            return int(response['Items'][0].get('referral_count', 0)), int(response['Items'][0].get('ordering', 0))
        else:
            return 0, 0

    def get(self, request):
        template = Template('<form method="POST">'
                            '<input type="email" name="email">'
                            '<input type="submit" name="submit">'
                            '</form>')
        return HttpResponse(template.render(RequestContext(request)))

    def post(self, request):
        _email = request.POST.get('email')
        lang = request.POST.get('lang')
        if not lang:
            url = request.META.get('HTTP_REFERER', '')
            if url:
                _ = url.split('/')
                if len(_) > 3:
                    _lang = _[3]
                    if _lang in ('en', 'vi', 'ja'):
                        lang = _lang
        if not lang:
            lang = 'en'
        email_ = parse.unquote(_email)
        _ = self.validate_email(email_)
        if _:
            return HttpResponse(json.dumps({'error': _}),
                                content_type='application/json', status=400)
        obj = VipWaitingList.get(email_)
        if not obj:
            obj, created = VipWaitingList.get_or_create(email=email_, lang=lang)
            if created:
                data = {
                    'email': parse.quote(email_),
                    'status': 'success',
                    'order': obj.get_order(),
                    'invite_number': 0,
                    'vip': False,
                    'link': obj.invite_link,
                    'need_to_invite': 5,
                    'lang': obj.lang,
                }
                if settings.ELSA_STAGE == 'staging':
                    unsubcribe = f'https://staging.elsanow.co/user/api/v1/account/campaign/{obj.get_referral_id()}/unsubscribe'
                else:
                    unsubcribe = f'https://api.elsanow.io/user/api/v1/account/campaign/{obj.get_referral_id()}/unsubscribe'
                data['unsubcribe'] = unsubcribe
                self.send_email(data)
                self.write_dynamo_record(obj)
                print('return')
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
        invite_number, order = self.get_invite_number(obj)
        data = {
            'email': parse.quote(email_),
            'status': 'success',
            'order': order or obj.get_order(),
            'invite_number': invite_number,
            'vip': invite_number >= 5,
            'link': obj.invite_link,
            'need_to_invite': max(0, 5 - invite_number),
            'lang': lang,
            'referral_id': obj.get_referral_id()
        }
        return HttpResponse(
            json.dumps(data),
            content_type='application/json', status=200)

    def send_email(self, data):
        plaintext = get_template(f'emails/campaign/vip-waiting-2020.txt')

        email_subject = "Don't forget! FINAL STEP to secure ELSA VIP"
        template = f'emails/campaign/vip-waiting-2020.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/vip-waiting-2020-vi.html'
            email_subject = "Đừng quên! BƯỚC CUỐI CÙNG để trở thành VIP của ELSA"
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/vip-waiting-2020-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('VIP Waiting List Confirmation',)
        )


class registerCampaign(VipWaittingList):
    DATE_CAMPAIGN_START = datetime(2020, 12, 14)
    NUMBER_ENTRY_SIGNUP_APP = 20
    NUMBER_ENTRY_EACH_INVITE = 5
    REGISTER_CAMPAIGN = 'register_campaign'
    VISIT_FACEBOOK_ACTION_NAME = 'visit_facebook'
    SIGNUP_ACTION_NAME = 'signup_app_camp_time'
    INVITE_FRIEND_ACTION_NAME = 'invite_friend'

    def validate_email(self, email):
        return re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email)

    @pf.run_async_in_thread
    def write_dynamo_record(self, obj):
        data = {
            "back_link": obj.invite_link,
            "created_at": round(tm.time()),
            "email": obj.email,
            "ordering": obj.get_order(),
            "campaign_code": obj.campaign_code,
            "referral_id": obj.get_referral_id(),
            "updated_at": round(tm.time())
        }
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.put_item(Item=data, ReturnValues='ALL_OLD')
        if str(response.get('ResponseMetadata', {}).get('HTTPStatusCode')) == '200':
            return True
        return ValueError(f'Insert Fail {json.dumps(response)}')

    def get_elsa_acc_by_email(self, email):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('USER_TABLE_DYNAMO'))
        try:
            response = table.query(
                KeyConditionExpression=Key('email').eq(email),
                IndexName='email-index',
            )
            if not response['Items']:
                return None
            return response['Items']
        except Exception as ex:
            logger.exception(f'Some thing went wrong {json.dumps(response)}')
            return None

    def get_invite_friend_by_referal_id(self, obj):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        try:
            response = table.query(
                KeyConditionExpression=Key('referral_id').eq(obj.get_referral_id()),
            )
            if not response['Items']:
                return None
            return response['Items']
        except Exception as ex:
            logger.exception(f'Some thing went wrong {json.dumps(response)}')
            return None

    def get(self, request):
        template = Template('<form method="POST">'
                            '<input type="email" name="email">'
                            '<input type="submit" name="submit">'
                            '</form>')
        return HttpResponse(template.render(RequestContext(request)))

    def check_old_acc(self, elsa_accs):
        is_old_elsa_acc = False
        for elsa_acc in elsa_accs:
            created_date_acc = datetime.strptime(
                str(elsa_acc['created_at']), "%Y%m%d%H%M%S")
            if created_date_acc < self.DATE_CAMPAIGN_START:
                is_old_elsa_acc = True
                break
        return is_old_elsa_acc

    def post(self, request):
        _email = request.POST.get('email')
        lang = request.POST.get('lang')
        campaign_code = request.POST.get('campaign_code')
        if not lang:
            url = request.META.get('HTTP_REFERER', '')
            if url:
                _ = url.split('/')
                if len(_) > 3:
                    _lang = _[3]
                    if _lang in ('en', 'vi', 'ja'):
                        lang = _lang
        if not lang:
            lang = 'en'
        email_ = parse.unquote(_email)
        valid_email = self.validate_email(email_)
        if not valid_email:
            return HttpResponse(json.dumps({'error': 'email not valid format'}),
                                content_type='application/json', status=400)
        register = CampaignRegistration.get_by_camp_email(email_, campaign_code)
        data = {
            "email": email_,
            "lang": lang,
            "is_exist_email_elsa": False
        }
        elsa_accs = self.get_elsa_acc_by_email(email_)
        if elsa_accs and len(elsa_accs) >= 0:
            data['is_exist_email_elsa'] = True
            data['is_old_elsa_acc'] = self.check_old_acc(elsa_accs)
        if not register:
            register, created = CampaignRegistration.get_or_create(email=email_, lang=lang, campaign_code=campaign_code)
            if created:
                self.write_dynamo_record(register)
                CampaignActionType.create_action(self.REGISTER_CAMPAIGN, 1, register.id)
                if settings.ELSA_STAGE == 'staging':
                    unsubcribe = f'https://staging.elsanow.co/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                else:
                    unsubcribe = f'https://api.elsanow.io/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                data['unsubcribe'] = unsubcribe
                data['link_invite'] = register.invite_link
                if not data["is_exist_email_elsa"] or not data[
                    'is_old_elsa_acc']:  # check user download and sign-up app after start_date campaign
                    data[
                        "signup_app_camp_time"] = self.NUMBER_ENTRY_SIGNUP_APP  # 20 entries for download and sign-up in campaign time
                    self.send_email_confirm(data)
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
        else:
            data['link_invite'] = register.invite_link
            invite_activity = self.get_invite_friend_by_referal_id(register)
            detail_activities = CampaignActionType.get_by_camp_email(register.id)
            for activity in detail_activities:
                data[activity.action_name] = activity.entry_number
            if invite_activity and "referral_count" in invite_activity[0]:
                data["invite_friend"] = int(invite_activity[0]["referral_count"]) * self.NUMBER_ENTRY_EACH_INVITE
            if "signup_app_camp_time" not in data and data["is_exist_email_elsa"] and not data[
                'is_old_elsa_acc']:  # check user download and sign-up app after start_date campaign
                data["signup_app_camp_time"] = self.NUMBER_ENTRY_SIGNUP_APP
                CampaignActionType.create_action("signup_app_camp_time", self.NUMBER_ENTRY_SIGNUP_APP, register.id)
                self.send_email_signup(data)

        return HttpResponse(
            json.dumps(data),
            content_type='application/json', status=200)

    def send_email_confirm(self, data):
        plaintext = get_template(f'emails/campaign/iphone12/confirmed.txt')

        email_subject = "You have entered the iPhone free giveaway campaign by ELSA! Act now to increase your chance for FREE!"
        template = f'emails/campaign/iphone12/confirmed.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/iphone12/confirmed-vi.html'
            email_subject = "Bạn đã đăng ký tham gia chương trình Rút thăm trúng iPhone từ ELSA! Tăng xác suất chiến thắng của bạn ngay!"
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/iphone12/confirmed-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('Iphone12 List Confirmation',)
        )

    def send_email_signup(self, data):
        data['total_entries'] = self.total_entries(data)
        plaintext = get_template(f'emails/campaign/iphone12/install_signup.txt')

        email_subject = "Thank you for joining the iPhone 12 Pro giveaway!"
        template = f'emails/campaign/iphone12/install_signup.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/iphone12/install_signup-vi.html'
            email_subject = "Cảm ơn bạn đã tham gia chương trình Rút thăm trúng thưởng iPhone 12 Pro của ELSA."
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/iphone12/install_signup-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('Iphone12 install signup account',)
        )

    def total_entries(self, data):
        total_entries = 0
        if "register_campaign" in data:
            total_entries = total_entries + 1
        if "visit_facebook" in data:
            total_entries = total_entries + 1
        if "signup_app_camp_time" in data:
            total_entries = total_entries + 20
        if "invite_friend" in data:
            total_entries = total_entries + data["invite_friend"]

        return total_entries


class BonusEntry(View):
    def get(self, request):
        return None

    def post(self, request):
        email = request.POST.get('email')
        campaign_code = request.POST.get('campaign_code')
        action_name = request.POST.get('action_name')
        entry_number = request.POST.get('entry_number')
        register = CampaignRegistration.get_by_camp_email(email, campaign_code)
        if register:
            if not CampaignActionType.get_by_email_action_name(register.id, action_name):
                CampaignActionType.create_action(action_name, entry_number, register.id)
                data = {
                    'email': email,
                    'action_name': action_name,
                    'entry_number': entry_number
                }
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
            else:
                return HttpResponse(
                    f"{action_name} has exist for email: {email}",
                    content_type='application/json', status=200)
        else:
            return HttpResponse(
                json.dumps({'error': 'email not found'}),
                content_type='application/json', status=404)


class ReferralCount(View):
    def get(self, request):
        return None


class EmailInviteFriend(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        if not _email:
            return HttpResponse('Not Found!', status=404)
        email_ = parse.unquote(_email)
        email_subject = "Win the iPhone 12 Pro for FREE"
        if lang == 'vi':
            email_subject = "Cơ hội nhận ngay 1 điện thoại iPhone 12 Pro hoàn toàn MIỄN PHÍ!"
        elif lang == 'ja':
            email_subject = "新品のiPhone 12 Proを抽選でもらっちゃおう！"

        template = 'emails/campaign/iphone12/invite_friend_template.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/invite_friend_template-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/invite_friend_template-ja.html'
        data = {
            'email': _email,
            'link': link,
            'lang': lang,
            'subject': email_subject,
        }
        return render(request, template, context=data)

    def post(self, request):
        _to = re.compile("[,;\s]+").split(request.POST.get('to', ''))
        _from = request.POST.get('from')
        _to.append(_from)
        to_ = [parse.unquote(_) for _ in _to]
        from_ = parse.unquote(_from)
        _subject = request.POST.get('subject')
        template = f'emails/campaign/iphone12/email_invitation.html'
        lang = request.POST.get('lang')
        email_subject = _subject or "Win the iPhone 12 Pro for FREE"
        if lang == 'vi':
            template = f'emails/campaign/iphone12/email_invitation-vi.html'
            email_subject = _subject or "Cơ hội nhận ngay 1 điện thoại iPhone 12 Pro hoàn toàn MIỄN PHÍ!"
        elif lang == 'ja':
            template = f'emails/campaign/iphone12/email_invitation-ja.html'
            email_subject = _subject or "新品のiPhone 12 Proを抽選でもらっちゃおう！"
        htmly = get_template(template)
        html_content = htmly.render({'link_invite': request.POST.get('link')})
        plaintext = get_template(f'emails/campaign/iphone12/email_invitation.txt')
        text_content = plaintext.render({'link_invite': request.POST.get('link')})
        try:
            email.send_mail_v2_user(
                from_, to_, email_subject, text_content, html_content,
                tracking_category=('IPHONE12 2020 Invitation',)
            )
            send = 'done'
        except:
            send = 'fail'
        lang = request.POST.get('lang', 'en')
        data = {
            'email': from_,
            'link': request.POST.get('link'),
            'send': send,
            'lang': lang,
            'subject': email_subject
        }
        template = 'emails/campaign/iphone12/invite_friend_template.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/invite_friend_template-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/invite_friend_template-ja.html'
        return render(request, template, context=data)


class EmailInviteFriendTmp(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        data = {
            'email': _email,
            'link_invite': link,
        }
        template = 'emails/campaign/iphone12/email_invitation.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/email_invitation-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/email_invitation-ja.html'
        return render(request, template, context=data)

class registerCampaignK12(VipWaittingList):
    CAMPAIGN_CODE = "K12"
    def validate_email(self, email):
        return re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email)

    def get(self, request):
        _email = request.GET.get('email')
        register = CampaignK12Registration.get_by_camp_email(_email, self.CAMPAIGN_CODE)
        if register:
            data = {
                "referrals_count": register.referrals_count,
                "invite_id": register.invite_id,
                "lotteries": []
            }
            lotteries = CampaignK12EntryIDs.get_lottery_code_by_camp_email(register.id)
            for lottery in lotteries:
                entry = {
                    "deal_name": lottery.deal_name,
                    "entry_id": lottery.entry_id
                }
                data["lotteries"].append(entry)
            return HttpResponse(
            json.dumps(data),
            content_type='application/json', status=200)
        else:
            return HttpResponse(
                    f"The email {_email} not register yet.",
                    content_type='application/json', status=404)

    def post(self, request):
        payload = json.loads(request.body.decode('utf-8'))
        _email = payload.get('email')
        lang = payload.get('lang')
        
        if not lang:
            url = request.META.get('HTTP_REFERER', '')
            if url:
                _ = url.split('/')
                if len(_) > 3:
                    _lang = _[3]
                    if _lang in ('en', 'vi', 'ja'):
                        lang = _lang
        if not lang:
            lang = 'en'
        email_ = parse.unquote(_email)
        valid_email = self.validate_email(email_)
        if not valid_email:
            return HttpResponse(json.dumps({'error': 'email not valid format'}),
                                content_type='application/json', status=400)
        
        register = CampaignK12Registration.get_by_camp_email(email_, self.CAMPAIGN_CODE)
        data = {
            "email": email_,
            "lang": lang,
        }
        if not register:
            # validate email belong to Zoho user
            deals = zoho.search_deal_by_email(email_)
            deals_dict = json.loads(deals)
            deal_name = deals_dict['data'][0]['Deal_Name'] if "data" in deals_dict and 'Deal_Name' in deals_dict['data'][0] else None
            if not deals:
                return HttpResponse(json.dumps({'error': 'email not belong to zoho'}),
                                    content_type='application/json', status=400)
            register, created = CampaignK12Registration.get_or_create(email=email_, deal_name=deal_name, lang=lang, campaign_code=self.CAMPAIGN_CODE)
            if created:
                data['invite_id'] = register.invite_id
                data['deal_name'] = deal_name if deal_name else email_
                # if settings.ELSA_STAGE == 'staging':
                #     unsubcribe = f'https://staging.elsanow.co/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                # else:
                #     unsubcribe = f'https://api.elsanow.io/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                # data['unsubcribe'] = unsubcribe
                # data['link_invite'] = register.invite_link
                self.send_email_signup(data)
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
        else:
            data['invite_id'] = register.invite_id
            return HttpResponse(
            json.dumps(data),
            content_type='application/json', status=200)

    def send_email_signup(self, data):
        plaintext = get_template(f'emails/campaign/k12/signup.txt')
        email_subject = 'Chúc mừng bạn đã đăng ký thành công chương trình giới thiệu học viên "ELSA For Students"'
        template = f'emails/campaign/k12/signup.html'
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('K12 signup account',)
        )
