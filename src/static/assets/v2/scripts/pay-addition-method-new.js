function trackingError(error) {
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}

var renderDropdownPackage = function () {
    console.log(prices)
    var membership = $('#stripe-form input[name="item_name"]').val();
    resetPackageSelected();
    renderPackageSelector();
    $("#package-form select").val(membership);
    $('.label-change').append(optionElements[membership]);
    $('.label-change').append('<hr class="price-hr" width="1"/>');
    $('.label-change').find('.price').removeClass('mr-64');
    $('.dropdown-packages').find('.' + membership).addClass('package-active');
}

var resetPackageSelected = function () {
    $("#package-form select").empty();
    $('.label-change').empty();
    $('.dropdown-packages').find('.package-info').removeClass('package-active');
}

var showPayErrorAlert = function (message) {
    $('#pay-error').show();
    $('#pay-error').text(message);
    setTimeout(function () {
        $("#pay-error").fadeOut(1500);
    }, 4000);
}

var showModal = function () {
    if ($("#js-elsa-signup").length == 0) {
        trackingError({
            errorMessage: 'Missing login/signup popup'
        });
        return;
    }
    $("#js-elsa-signup").modal('hide');
    var e = $(this).data("type");
    if (!e) {
        e = $(this).attr('data-type');
    }
    paypal(e);
    checkStripe();
    var t = $("#js-elsa-plan");
    t.find(".item.active").removeClass("active");
    $(".item").filter('[data-type="' + e + '"]').addClass("active");
    paymentEventsTracking('payment_load');
    $("#js-elsa-upgrade").modal("show");

    var email = getSessionEmail();
    if (email) {
        $("#js-elsa-upgrade #email").val(email)
        $("#email-form-group").hide()
    } else {
        $("#email-form-group").show()
    }
};

var showLoginModal = function () {
    var session_token = getSessionToken();
    if (!session_token) {
        $("#js-elsa-upgrade").modal("hide");
        $("#js-elsa-signup").modal("show");
        sendAppsFlyerEvent('login_popup', localStorage.getItem("selected_package") || null );
        sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );
    } else {
        $("#js-elsa-signup").modal('hide');
        afterLoginCallback();
        // showModal();
    }
}

var logoutAndShowLoginModal = function () {
    removeSessionInfo();
    $('#pay-conflict-error').hide();
    $("#js-elsa-upgrade").modal("hide");
    $("#js-elsa-signup").modal("show");
}

var showProLtOnlyModal = function () {
    $("#js-elsa-upgrade").modal("hide");
    $("#js-elsa-signup").modal("hide");
    $("#pro-lt-only-popup").modal("show");
}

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
        if (entitlmentData == null) return null;
        else return entitlmentData?.tier;
    } catch (error) {
        console.log(error);
        return null;
    }
}
const pro_products = [
    'lifetime_membership',
    'one_month_credit',
    'one_year_credit',
    'six_months_credit',
    'three_months_credit',
    'two_years_credit'
]
const pro_product_types = [
    'elsa_pro',
    'elsa_speak'
]
var afterLoginCallback = async function () {
    let userTier = await getUserTier();
    let code = 'free';
    let expire_at = null;
    let selected_package = localStorage.getItem("selected_package");

    if(userTier) {
        code = userTier.code || 'free';
        expire_at=userTier.expire_at || null;
    }
  
    if (selected_package == 'lifetime_membership_ai_role_play_sa') {
        if(code == 'pro' && !expire_at) {
            console.log('lifetime_membership_ai_role_play_sa');
        } else {
            showProLtOnlyModal();
            return;
        }
    }
    if (code == 'free') {
        showModal();
    } else if (code == 'pro' || code == 'premium') {
        try {
            if (window.upgrade_rule && window.upgrade_rule == "premium_only") {
                let product_type = window.getProductType?window.getProductType(localStorage.getItem("selected_package")):''
                if (window.getProductType && pro_product_types.includes(product_type)) {
                    showModal();
                    return;
                }
                if (pro_products.includes(localStorage.getItem("selected_package"))) {
                    showModal();
                    return;
                }
            }
        } catch (error) {
            console.log(error.message)
        }
        redirectToProfilePage();
    }
    var profile = getSessionProfile();
    if(profile.type == 'login') {
        sendAppsFlyerEvent('on_login_successfull', null, profile.userId ,code, profile.type);
        sendGTMEvent('on_login_successfull', null, profile.userId ,code, profile.type);
    } else {
        sendAppsFlyerEvent('af_complete_registration', null, profile.userId ,code, profile.type);
        sendGTMEvent('af_complete_registration', null, profile.userId ,code, profile.type);
    }
}

function redirectToProfilePage() {
    let url = `/profile/`;
    url = `/${window.LANGUAGE_CODE||'en'}/profile/`;
    window.location.href = url;
}

var setLoadingStatus = function (loading) {
    if (loading) {
        loadingL();
    } else {
        stopLoadingL();
    }
}

var getEmailPaymentForm = function () {
    try {
        var email_payment_form_val = $("#js-elsa-upgrade #email").val();
        return email_payment_form_val ? email_payment_form_val : null;
    } catch (error) {
        trackingError({
            errorMessage: 'get email: ' + error.message
        })
        return ''
    }
}

var getSessionEmailOrEmailPaymentForm = function () {
    var email = getSessionEmail()
    if (!email) {
        var email = getEmailPaymentForm()
    }

    return email

}

var getSessionEmailOrEmailPaymentFormOrUserId = function () {
    var email = getSessionEmailOrUserId();
    if (!email) {
        email = getEmailPaymentForm();
    }
    return email
}

// HANDLE ACCOUNT PAY
var getRawParams = function (name) {
    var match = RegExp('[?&]' + name + '=([^&]*)').exec(window.location.search);
    return match && decodeURIComponent(match[1]);
}

var showPayWithAccountModal = function () {
    var e = $(this).data("type");
    if (!e) {
        e = $(this).attr('data-type');
    }
    paypal(e);
    checkStripe();
    var t = $("#js-elsa-plan");
    t.find(".item.active").removeClass("active");
    $(".item").filter('[data-type="' + e + '"]').addClass("active");

    $('#email').val(USER_EMAIL);
    paymentEventsTracking('payment_load');
    $("#js-elsa-upgrade").modal("show");
};

var gaTrackingConfirmedLogin = function () {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({
        'event': 'confirmed_login',
        'label': 'email'
    });
}

var handleConfirmAccountAction = function () {
    if (PAY_WITH_ACCOUNT) {
        saveSessionInfo(USER_EXTERNAL_ID, USER_EXTERNAL_ID, USER_EMAIL, 'guest');
        // user confirmed
        gaTrackingConfirmedLogin();
        showPayWithAccountModal();
    } else {
        // user denied
        showLoginModal();
    }
}

var showConfirmAccountPopup = function () {
    if (typeof PAY_WITH_ACCOUNT === 'undefined') {
        // ask only onetime
        $("#js-elsa-account-confirm").modal("show");
    } else {
        handleConfirmAccountAction();
    }
}

var accountConfirm = function (value) {
    PAY_WITH_ACCOUNT = value;
    $("#js-elsa-account-confirm").modal("hide");
    handleConfirmAccountAction();
}

var initAccount = function () {
    const name = getRawParams('username');
    const id = getRawParams('id');
    const email = getRawParams('email');
    if (name && name.length > 0) {
        $('#uname').html(name + ', ');
    }
    if (id && id.length > 0) {
        USER_EXTERNAL_ID = id;
    }
    if (email && email.length > 0) {
        USER_EMAIL = email;
        $('#uemail').text(email);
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
    let userTier = await getUserTier();
    let profile = getSessionProfile();
    let code = 'free';
    let selected_package = localStorage.getItem("selected_package");
    if(userTier) code = userTier.code || 'free';
    sendAppsFlyerEvent(eventName, selected_package, profile.userId, code, null, amount, errorCode, errorMessage);
    sendGTMEvent(eventName, selected_package, profile.userId, code, null, amount, errorCode, errorMessage);
}

var sendAppsFlyerEvent = (eventName, productType=null, userId=null, userAccess=null, loginOption=null, amount=null, errorCode=null, errorMessage=null) => {
    try {
        const device_type = getDeviceType();
        const site_code = window.location.pathname.split("/")[2];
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

var sendGTMEvent = (eventName, productType=null, userId=null, userAccess=null, loginOption=null, amount=null, errorCode=null, errorMessage=null) => {
    try {
        const device_type = getDeviceType();
        const site_code = window.location.pathname.split("/")[2];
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
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({
            'event': eventName,
            'eventValue': event_properties,
        });
    } catch (e) {
        console.error(e);
    }  
};

$("document").ready(function () {
    sendAppsFlyerEvent('landing_visit');
    sendGTMEvent('landing_visit');
    initAccount();
    if (STRIPE_VERSION == 'v2') {
        if (typeof PAY_WITH_ACCOUNT === 'undefined' && (USER_EXTERNAL_ID.length > 0 && USER_EMAIL.length > 0)) {
            $(".select-plan").on("click", showConfirmAccountPopup);
        } else {
            $(".select-plan").on("click", showLoginModal);
        }
    } else {
        $(".select-plan").on("click", showLoginModal);
    }
});