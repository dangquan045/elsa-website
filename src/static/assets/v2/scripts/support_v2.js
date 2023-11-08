async function callEntitlementApi() {
    let res = await $.ajax({
        url: `${be_api}/entitlement/api/v1/user/entitlements?encrypt=false&purge_cache=false`,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', getSessionToken());
        },
        success: function (resp) {
            console.log(resp)
            return resp
        },
    }).fail(function (_xhr, _status, _error) {
        console.log(_error)
        return null;
    });
    return res;
}

async function getUserTier() {
    try {
        setLoadingStatus(true);
        let entitlmentData = await callEntitlementApi();
        setLoadingStatus(false);
        if (entitlmentData == null) return 'free';
        else return entitlmentData?.tier?.code;
    } catch (error) {
        console.log(error);
        return 'free';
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

var sendAppsFlyerEvent = (eventName, productType=null, userId=null, userAccess=null, loginOption=null) => {
    try {
        const device_type = getDeviceType();
        const site_code = window.location.pathname.split("/")[2];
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
        if (window.AppsFlyerSdkObject) {
            window.AF('pba', 'event', { eventType: 'EVENT', eventName: eventName, eventValue: event_properties });
        }
    } catch (e) {
        console.error(e);
    }
    
};