async function callEntitlementApi() {
    try {
        if(typeof window.setUserForLog == 'function') 
            window.setUserForLog({email: getSessionEmail(), id: getSessionUserId()})
    } catch (error) {
        slog('error', error.message);
    }
    let res = await $.ajax({
        url: `${be_api}/entitlement/api/v1/user/entitlements?encrypt=false&purge_cache=false`,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', getSessionToken());
        },
        success: function (resp) {
            // console.log(resp)
            return resp
        },
    }).fail(function (_xhr, _status, _error) {
        // console.log(_error)
        try {
            if(typeof window.setUserForLog == 'function') 
                window.sentryLogError(error, {
                    level: 'error',
                    scope: 'login-success',
                    logger: 'support_v2.js',
                    event: 'callEntitlementApi',
                    extra: {
                        purpose: 'get user tier',
                        url: `${be_api}/entitlement/api/v1/user/entitlements?encrypt=false&purge_cache=false`,
                        // token: getSessionToken()
                    }
                })
        } catch (error) {
            slog('error', error.message);
        }

        return null;
    });
    return res;
}

async function getUserTier() {
    try {
        setLoadingStatus(true);
        let entitlmentData = await callEntitlementApi();
        setLoadingStatus(false);
        if (entitlmentData == null) return null;
        else return entitlmentData?.tier;
    } catch (error) {
        console.log(error);
        return null;
    }
}

var getDeviceType = () => {
    const ua = navigator.userAgent;
    if (/(tablet|ipad|playbook|silk)|(android(?!.*mobi))/i.test(ua)) {
      return "tablet";
    }
    if (
      /Mobile|iP(hone|od)|Android|BlackBerry|IEMobile|Kindle|Silk-Accelerated|(hpw|web)OS|Opera M(obi|ini)/.test(
        ua
      )
    ) {
      return "mobile";
    }
    return "desktop";
};

var paymentEventsTracking = async function (eventName, amount=null, errorCode=null, errorMessage=null) {
    var session_token = getSessionToken();
    let userTier = session_token ? await getUserTier(): null;
    let profile = getSessionProfile();
    if (localStorage.getItem('PAY_AS_GUEST') === 'true') 
        window.PAY_AS_GUEST = true;
    else
        window.PAY_AS_GUEST = false;
    let loginOption = window.PAY_AS_GUEST ? 'guest' : 'account';
    let authType = window.PAY_AS_GUEST ? 'Guest' : (localStorage.getItem("authType") || null);
    let code = 'free';
    let selected_package = localStorage.getItem("selected_package");
    if(userTier) code = userTier.code || 'free';
    sendAppsFlyerEvent(eventName, selected_package, profile.userId, code, authType, amount, errorCode, errorMessage, loginOption);
    sendGTMEvent(eventName, selected_package, profile.userId, code, authType, amount, errorCode, errorMessage, loginOption);
}

var sendAppsFlyerEvent = (eventName, productType=null, userId=null, userAccess=null, authType=null, amount=null, errorCode=null, errorMessage=null, loginOption=null) => {
    try {
        const device_type = getDeviceType();
        const site_code = window.location.pathname.split("/")[2] || window.location.pathname.split("/")[1];
        const url = new URL(window.location.href);
        const promocode = url.searchParams.get('promocode') || null;
        const event_properties = {
            url: window.location.href,
            device_category: device_type,
            site_code: site_code,
        };
        if (productType) {
            event_properties.product_type = productType;
        }
        if (userId) {   
            event_properties.user_id = userId;
            window.AF('pba', 'setCustomerUserId', userId);
        }
        if (userAccess) {
            event_properties.user_access = userAccess;
        }
        if (loginOption) {
            event_properties.login_option = loginOption;
        }
        if (authType) {
            event_properties.auth_type = authType;
        }
        if (amount) {
            event_properties.amount = amount;
        }
        if (errorCode) {
            event_properties.error_code = errorCode;
        }
        if (errorMessage) {
            event_properties.error_message = errorMessage;
        }
        if (promocode) {
            event_properties.promocode = promocode;
        }
        if (window.AppsFlyerSdkObject) {
            window.AF('pba', 'event', { eventType: 'EVENT', eventName: eventName, eventValue: event_properties });
        }
    } catch (e) {
        console.error(e);
    }  
};

var sendGTMEvent = (eventName, productType=null, userId=null, userAccess=null, authType=null, amount=null, errorCode=null, errorMessage=null, loginOption=null, novaMode=null) => {
    try {
        const device_type = getDeviceType();
        const site_code = window.location.pathname.split("/")[2] || window.location.pathname.split("/")[1];
        const url = new URL(window.location.href);
        const promocode = url.searchParams.get('promocode') || null;
        const event_properties = {
            url: window.location.href,
            device_category: device_type,
            site_code: site_code,
        };
        if (productType) {
            event_properties.product_type = productType;
        }
        if (userId) {   
            event_properties.user_id = userId;
        }
        if (userAccess) {
            event_properties.user_access = userAccess;
        }
        if (loginOption) {
            event_properties.login_option = loginOption;
        }
        if (authType) {
            event_properties.auth_type = authType;
        }
        if (amount) {
            event_properties.amount = amount;
        }
        if (errorCode) {
            event_properties.error_code = errorCode;
        }
        if (errorMessage) {
            event_properties.error_message = errorMessage;
        }
        if (promocode) {
            event_properties.promocode = promocode;
        }
        if (novaMode != null) {
            event_properties.nova_node = novaMode;
        }
        console.log(event_properties);
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({
            'event': eventName,
            'eventValue': event_properties,
        });
    } catch (e) {
        console.error(e);
    }  
};