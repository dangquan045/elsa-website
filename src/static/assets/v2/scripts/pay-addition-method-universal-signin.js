function trackingError(error) {
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}

function selectOriginPackage(package) {
    // if (package === 'lifetime_membership') {
    //     selectPackage('life_time');
    // } else if (package === 'two_years_credit') {
    //     selectPackage('two_years')
    // } else if (package === 'one_year_credit') {
    //     selectPackage('one_year')
    // } else if (package === 'six_months_credit') {
    //     selectPackage('six_months')
    // } else if (package === 'three_months_credit') {
    //     selectPackage('three_months')
    // } else if (package === 'one_month_credit') {
    //     selectPackage('one_month')
    // } else if (package === 'one_day_credit') {
    //     selectPackage('one_day')
    // } else {
    //     trackingError({
    //         errorMessage: 'wrong package: ' + package
    //     })
    // }
    selectPackageGeneral(package)
}


function selectPackageGeneral(package) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', package);
    if (window.sendGTMEvent) sendGTMEvent('product_click', package);
    if(window.selectPackageGeneralNew) return window.selectPackageGeneralNew(package);
    var membership = package;
    if (package.startsWith('lifetime_membership') || package.startsWith('two_year')) {
        $('.recurring-alert').hide();
        if (typeof confirm_text != "undefined") {
            $('#stripe-form button').text(confirm_text);
        }
        // membership = 'lifetime_membership';

        $("#only-stripe-payment-method-label").hide();
        $("#all-payment-method-label").show();

        $("#elsa-paypal-option-btn").show();
        $("#elsa-stripe-option-btn").css("max-width", "");
        $("#elsa-stripe-option-btn").css("width", "");
    } else {
        // membership = `${package}_credit`;
        var trial_days = 0;
        if (prices.trial_period_days[membership])
            trial_days = prices.trial_period_days[membership];
        var year = new Date().getFullYear();
        var month = new Date().getMonth();
        var day = new Date().getDate();
        var date = '';
        var shortMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        if (trial_days > 0) {
            date = new Date(year, month, day + trial_days);
            if (typeof free_trial_text != "undefined" && !window.content_obj) {
                free_trial_text = free_trial_text.replace('trial_days', trial_days)
                $('#stripe-form button').text(free_trial_text);
            }
        } else {
            if (package.startsWith('two_year')) {
                date = new Date(year + 2, month, day);
            } else if (package.startsWith('one_year')) {
                date = new Date(year + 1, month, day);
            } else if (package.startsWith('six_month')) {
                date = new Date(year, month + 6, day);
            } else if (package.startsWith('three_month')) {
                date = new Date(year, month + 3, day);
            } else if (package.startsWith('one_month')) {
                date = new Date(year, month + 1, day);
            } else if (package.startsWith('one_day')) {
                date = new Date(year, month, day + 1);
            }
            if (typeof subscribe_text != "undefined" && !window.content_obj) {
                $('#stripe-form button').text(subscribe_text);
            }
        }
        $('.date').text(date.getDate() + 'th ' + shortMonths[date.getMonth()] + ' ' + date.getFullYear());
        $('.recurring-alert').hide();
        $(`#${package}_text`).show();
        $(`#${membership}_text`).show();
        // membership = `${package}_credit`;

        $("#only-stripe-payment-method-label").show();
        $("#all-payment-method-label").hide();

        $("#elsa-paypal-option-btn").hide();
        $("#elsa-stripe-option-btn").css("max-width", "100%");
        $("#elsa-stripe-option-btn").css("width", "100%");
    }


    // var e = $(this).data("type");

    $('#paypal-form input[name="item_name"]').val(membership);
    // we using currency USD for currency not support paypal
    $('#paypal-form input[name="amount"]').val((prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership] : prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency.toUpperCase());

    $('#stripe-form input[name="item_name"]').val(membership);

    // show/hide
    $(".plan-summary").hide();
    $(`#${package}_summary`).show();
    $('.modal-title').hide();
    $('.payment-sub-button').hide();
    $(`.${package}-trial-days`).show();
}

function selectPackage(package) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', package);
    if (window.sendGTMEvent) sendGTMEvent('product_click', package);
    var membership = package;
    if (package === 'life_time') {
        $('.recurring-alert').hide();
        if (typeof confirm_text != "undefined") {
            $('#stripe-form button').text(confirm_text);
        }
        membership = 'lifetime_membership';

        $("#only-stripe-payment-method-label").hide();
        $("#all-payment-method-label").show();

        $("#elsa-paypal-option-btn").show();
        $("#elsa-stripe-option-btn").css("max-width", "");
        $("#elsa-stripe-option-btn").css("width", "");
    } else {
        membership = `${package}_credit`;
        var trial_days = 0;
        if (prices.trial_period_days[membership])
            trial_days = prices.trial_period_days[membership];
        var year = new Date().getFullYear();
        var month = new Date().getMonth();
        var day = new Date().getDate();
        var date = '';
        var shortMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        if (trial_days > 0) {
            date = new Date(year, month, day + trial_days);
            if (typeof free_trial_text != "undefined" && !window.content_obj) {
                free_trial_text = free_trial_text.replace('trial_days', trial_days)
                $('#stripe-form button').text(free_trial_text);
            }
        } else {
            if (package === 'two_years') {
                date = new Date(year + 2, month, day);
            } else if (package === 'one_year') {
                date = new Date(year + 1, month, day);
            } else if (package === 'six_months') {
                date = new Date(year, month + 6, day);
            } else if (package === 'three_months') {
                date = new Date(year, month + 3, day);
            } else if (package === 'one_month') {
                date = new Date(year, month + 1, day);
            } else if (package === 'one_day') {
                date = new Date(year, month, day + 1);
            }
            if (typeof subscribe_text != "undefined" && !window.content_obj) {
                $('#stripe-form button').text(subscribe_text);
            }
        }
        $('.date').text(date.getDate() + 'th ' + shortMonths[date.getMonth()] + ' ' + date.getFullYear());
        $('.recurring-alert').hide();
        $(`#${package}_text`).show();
        $(`#${membership}_text`).show();
        membership = `${package}_credit`;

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
}

function selectInfPackage(package) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', package);
    if (window.sendGTMEvent) sendGTMEvent('product_click', package);
    var membership = package;
    // if (package === 'lifetime_membership') {
    // if (package.startsWith('lifetime_membership') || package.startsWith('two_year')) {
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

var loadPaymentSDK = function () {
    try {
        console.log(PAYMENT_CONFIG);
        ElsaPaymentSDK.createPaymentForm('#payment-container', PAYMENT_CONFIG, {
            onSuccess: (data) => {
                console.log('Payment succeeded:', data)
                var thankYouUrl = getThankYouUrl(data.id, data.order_id);
                console.log(thankYouUrl);
                location.href = thankYouUrl;
            },
            onError: (error) => alert('Payment failed:\n' + JSON.stringify(error))
        })
    } catch(e) {
        console.log(e);
    }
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
    if(window.paymentEventsTracking) paymentEventsTracking('payment_load');
    $("#js-elsa-upgrade").modal("show");

    var email = getSessionEmail();
    if (email) {
        $("#js-elsa-upgrade #email").val(email)
        $("#email-form-group").hide()
    } else {
        $("#email-form-group").show()
    }
};

var handleRedirectLogin = function () {
    saveSessionInfo(null, null, null, null, null);
    localStorage.setItem('universal_signin_source_page', window.location.href)

    if(window.sendGTMEvent) sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );

    const queryStringObj = Object.fromEntries(new URLSearchParams(window.location.search))
    queryStringObj['selected_package'] = localStorage.getItem('selected_package')

    const redirectParams = `?${(new URLSearchParams(queryStringObj)).toString()}`
    const redirectUrl = encodeURIComponent(`${window.location.origin}${window.location.pathname}${redirectParams}`)

    const selectedPackage = localStorage.getItem('selected_package');
    const selectedPlan = $(`.select-plan.btn-cta[data-type="${selectedPackage}"]`);
    const title = selectedPlan ? selectedPlan.text() : ''

    let baseUniversalSigninUrl = 'https://accounts.elsaspeak.com'
    if (ENVIRON != 'PROD') {
        baseUniversalSigninUrl = 'https://id-stg.elsanow.co'
    }

    window.location.href = `${baseUniversalSigninUrl}?redirectUrl=${redirectUrl}&authMethods=email,apple,google,facebook&app_id=crm&ref=${window.location.href}&selected_package=${localStorage.getItem('selected_package')}&lng=${window.LANGUAGE_CODE||'en'}&title=${title}`
};

function getCookieByKey(key) {
    const name = key + "=";
    const decodedCookie = decodeURIComponent(document.cookie);
    const cookies = decodedCookie.split(';');

    for (let cookie of cookies) {
      cookie = cookie.trim();
      if (cookie.startsWith(name)) {
        return cookie.substring(name.length);
      }
    }

    return null; // Return null if the cookie is not found
}

var showLoginModal = function () {
    var session_token = getSessionToken();
    var is_b2b =  is_b2b_user();
    if (!session_token || is_b2b) {
        $("#js-elsa-upgrade").modal("hide");
        // $("#js-elsa-signup").modal("show");
        var package = $('#stripe-form input[name="item_name"]').val();
        if(window.sendGTMEvent) sendGTMEvent('login_popup', package);
        if(window.sendAppsFlyerEvent) sendAppsFlyerEvent('login_popup', package);

        handleRedirectLogin();
    } else {
        $("#js-elsa-signup").modal('hide');
        showModal();
    }
}

var logoutAndShowLoginModal = function () {
    removeSessionInfo();
    $('#pay-conflict-error').hide();
    $("#js-elsa-upgrade").modal("hide");
    // $("#js-elsa-signup").modal("show");

    let baseUniversalSigninUrl = 'https://accounts.elsaspeak.com'
    if (ENVIRON != 'PROD') {
        baseUniversalSigninUrl = 'https://id-stg.elsanow.co'
    }

    const authData = getCookieByKey("auth_data");
    localStorage.removeItem('universal_signin_source_page')
    if (authData) {
        setLoadingStatus(true)
        saveSessionInfo(null, null, null, null, null);
        const redirectUrl = encodeURIComponent(window.location.href)
        window.location.href = `${baseUniversalSigninUrl}/logout?redirectUrl=${redirectUrl}`
    }
}

var afterLoginCallback = function () {
    showModal();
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
    if (!email || (email && !validateEmail(email))) {
        var email = getEmailPaymentForm()
    }

    return email || ''

}

var getSessionEmailOrEmailPaymentFormOrUserId = function () {
    var email = getSessionEmailOrUserId();
    if (!email) {
        email = getEmailPaymentForm();
    }
    return email || ''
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

$("document").ready(function () {
    initAccount();
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
    if (window.sendGTMEvent) sendGTMEvent('landing_visit');
    if (STRIPE_VERSION == 'v2') {
        if (typeof PAY_WITH_ACCOUNT === 'undefined' && (USER_EXTERNAL_ID.length > 0 && USER_EMAIL.length > 0)) {
            $(".select-plan").on("click", showConfirmAccountPopup);
        } else {
            $(".select-plan").on("click", showLoginModal);
        }
    } else {
        $(".select-plan").on("click", showLoginModal);
    }

    setTimeout(() => {
        var session_token = getSessionToken();
        var is_b2b =  is_b2b_user();
        const selectedPackage = $('#stripe-form input[name="item_name"]').val();
        if (session_token && !is_b2b && selectedPackage) {
            selectOriginPackage(selectedPackage);
            showModal();
        }
    }, 200)
});