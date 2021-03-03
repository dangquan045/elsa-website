"""
Branch.io library
"""
import json
import logging
import os
import requests

log = logging.getLogger(__name__)

# Branch io credentials
os.environ.setdefault("BRANCHIO_DOMAIN", "https://api2.branch.io")
os.environ.setdefault("BRANCH_IO_KEY", "key_test_ihvsWUlPDLm53I8LJvfH6niaEwaYUSAp")
os.environ.setdefault(
    "BRANCHIO_REDIRECT_URL", "https://web-stag.elsanow.co/vi/promo/referral/"
)
BRANCHIO_DOMAIN = os.environ.get("BRANCHIO_DOMAIN")
BRANCHIO_KEY = os.environ.get("BRANCH_IO_KEY")
BRANCHIO_REDIRECT_URL = os.environ.get("BRANCHIO_REDIRECT_URL")


class BranchIoApi:
    def call_branch_io(self):
        if self.body:
            kwargs = {"json": self.body}
        elif self.fields:
            kwargs = {"params": self.fields}
        else:
            kwargs = {}
        response = requests.request(
            self.method, f"{BRANCHIO_DOMAIN}{self.path}", headers=self.headers, **kwargs
        )

        if response.status_code != 200:
            raise Exception(
                f"Failed to create link for in branch.io"
            )
        return response.json()

    @property
    def method(self):
        raise NotImplementedError("Method 'method' not implemented")

    @property
    def path(self):
        raise NotImplementedError("Method 'path' not implemented")

    @property
    def headers(self):
        return {}

    @property
    def body(self):
        return

    @property
    def fields(self):
        return


class CreateLink(BranchIoApi):
    def __init__(self):
        # Call init after defining attributes
        super().__init__()

    @property
    def method(self):
        return "POST"

    @property
    def path(self):
        return "/v1/url"

    @property
    def headers(self):
        return {"Content-Type": "application/json"}

    @property
    def link(self):
        return self.call_branch_io().get("url")


class CreateReferralLink(CreateLink):
    def __init__(self, user, referral_id, campaign, feature, og={}, desktop_url = ''):
        self.user = user
        self.referral_id = referral_id
        self.campaign = campaign
        self.feature = feature
        self.og = og
        self.desktop_url = desktop_url
        super().__init__()

    @property
    def body(self):
        data = {
            "branch_key": BRANCHIO_KEY,
            "identity": self.referral_id,
            "feature": self.feature,
            "channel": "web",
            "campaign": self.campaign,
            "data": {
                "referral_id": self.referral_id,
                "$og_title": self.og['title'],
                "$og_image_url": self.og['image_url'],
                "$og_description": self.og['description'],
                "user_name": self.user,
            },
        }
        if self.desktop_url:
            data['data']["$desktop_url"] = self.desktop_url
        return data


class ReadLink(BranchIoApi):
    def __init__(self, link):
        self.link = link
        super().__init__()

    @property
    def method(self):
        return "GET"

    @property
    def path(self):
        return "/v1/url"

    @property
    def headers(self):
        return {}

    @property
    def fields(self):
        return {"url": self.link, "branch_key": BRANCHIO_KEY}


class CreateDeepLink(CreateLink):
    def __init__(self, campaign, feature, og={}, desktop_url = ''):
        # self.user = user
        self.campaign = campaign
        self.feature = feature
        self.og = og
        self.desktop_url = desktop_url
        super().__init__()

    @property
    def body(self):
        data = {
            "branch_key": BRANCHIO_KEY,
            "feature": self.feature,
            "channel": "web",
            "campaign": self.campaign,
            "data": {
                "$og_title": self.og['title'],
                "$og_image_url": self.og['image_url'],
                "$og_description": self.og['description'],
                # "user_name": self.user,
            },
        }
        if self.desktop_url:
            data['data']["$desktop_url"] = self.desktop_url
        return data
