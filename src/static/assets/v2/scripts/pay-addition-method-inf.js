function trackingError(error) {
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}


function selectInfPackage(package) {
    var membership = package;
    localStorage.setItem("selected_package", membership);
    sendAppsFlyerEvent('product_click', membership);
    if (getPackageType(package) == 'onetime') {
        $('.recurring-alert').hide();
        $('.modal-title').hide();
        $(`.${package}-title`).show();
        if (typeof confirm_text != "undefined") {
            $('#stripe-form button').text(confirm_text);
        }

        $("#only-stripe-payment-method-label").hide();
        $("#all-payment-method-label").show();

        $("#elsa-paypal-option-btn").show();
        $("#elsa-stripe-option-btn").css("max-width", "");
        $("#elsa-stripe-option-btn").css("width", "");
    } else {
        var date = '';
        var shortMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        var trial_days = 0;
        if (prices.trial_period_days[membership])
            trial_days = prices.trial_period_days[membership];
        
        if (trial_days > 0) {
            var year = new Date().getFullYear();
            var month = new Date().getMonth();
            var day = new Date().getDate();
            date = new Date(year, month, day + trial_days);
            if (typeof free_trial_text != "undefined" && !window.content_obj) {
                free_trial_text = free_trial_text.replace('trial_days', trial_days);
                $('#stripe-form button').text(free_trial_text);
            }
        } else {
            date = getNextSubscriptionDate(package);
            // if (typeof subscribe_text != "undefined" && !window.content_obj) {
            //     $('#stripe-form button').text(subscribe_text);
            // }
        }
        $('.date').text(date.getDate() + 'th ' + shortMonths[date.getMonth()] + ' ' + date.getFullYear());
        $('.recurring-alert').hide();
        $('.modal-title').hide();
        $(`.${package}-title`).show();
        $(`#${package}_text`).show();
        $(`#${membership}_text`).show();
        $(`#${membership}_second_text`).show();

        $("#only-stripe-payment-method-label").show();
        $("#all-payment-method-label").hide();

        $("#elsa-paypal-option-btn").hide();
        $("#elsa-stripe-option-btn").css("max-width", "100%");
        $("#elsa-stripe-option-btn").css("width", "100%");
    }

    $(".plan-summary").hide();
    $(`#${package}_summary`).show();
    var e = $(this).data("type");

    $('#paypal-form input[name="item_name"]').val(membership);
    // we using currency USD for currency not support paypal
    $('#paypal-form input[name="amount"]').val((prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership] : prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency.toUpperCase());

    $('#stripe-form input[name="item_name"]').val(membership);
    renderDropdownPackage();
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

var afterLoginCallback = async function () {
    let userTier = await getUserTier();
    if (userTier == 'free') {
        showModal();
     } else if (userTier == 'pro' || userTier == 'premium') {
        var profile = getSessionProfile();
        sendAppsFlyerEvent('on_login_successfull', null, profile.userId ,userTier, profile.type);
        redirectToProfilePage();
    }

}

function redirectToProfilePage() {
    let url = `/profile/`;
    if (window.LANGUAGE_CODE) url = `/${window.LANGUAGE_CODE}/profile/`;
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

var sendAppsFlyerEvent = (eventName, productType=null, userId=null, userAccess=null, loginOption=null) => {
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
};



$("document").ready(function () {
    sendAppsFlyerEvent('landing_visit');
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