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
    //     trackingError({errorMessage: 'wrong package: ' + package})
    // }
    selectPackageGeneral(package)
}

function selectPackageGeneral(package) {
    var membership = package;
    localStorage.setItem("selected_package", package);
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', membership);
    if (window.sendGTMEvent) sendGTMEvent('product_click', membership);
    if(window.sendGTMEvent) sendGTMEvent(package+'-selected');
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
                $('#stripe-form #button-text').text(free_trial_text);
            } else {
                const text = $('#stripe-form #button-text').text().replace('7', trial_days);
                $('#stripe-form #button-text').text(text);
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
        $('.pro-date').text(shortMonths[date.getMonth()] + ' ' + date.getDate() + ', ' + date.getFullYear());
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
    selectPackageGeneral(package)
}

function selectPackage(package) {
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
        if(prices.trial_period_days[membership])
            trial_days = prices.trial_period_days[membership];
        var year = new Date().getFullYear();
        var month = new Date().getMonth();
        var day = new Date().getDate();
        var date = '';
        var shortMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        if (trial_days > 0) {
            date = new Date(year, month, day + trial_days);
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
        }
        $('.date').text(date.getDate() + 'th ' + shortMonths[date.getMonth()] + ' ' + date.getFullYear());
        $('.pro-date').text(shortMonths[date.getMonth()] + ' ' + date.getDate() + ', ' + date.getFullYear());
        $('.recurring-alert').hide();
        $(`#${package}_text`).show();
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

var showPayErrorAlert = function (message) {
    $('#pay-error').show();
    $('#pay-error').text(message);
    setTimeout(function () {
        $("#pay-error").fadeOut(1500);
    }, 4000);
}

var classicUserWarning = function () {
    var session_token = getActiveSession();
    let nova_mode = session_token?.profile?.nova_mode;
    if (!nova_mode) {
        $('.js-classic-user-warning').show();
    }
};

var showModal = function () {
    if ($("#js-elsa-signup").length == 0) {
        trackingError({errorMessage: 'Missing login/signup popup'});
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

var goToCheckoutPage = function() {
    // if ($("#js-elsa-signup").length == 0) {
    //     return;
    // }
    // $("#js-elsa-signup").modal('hide');
    if(window.paymentEventsTracking) paymentEventsTracking('payment_load');
    var base_payment_url;
    if (ENVIRON === 'DEV') {
        base_payment_url = 'http://localhost:8000'
    } else if (ENVIRON != 'PROD') {
        base_payment_url = 'https://web-stag.elsanow.co'
    } else {
        base_payment_url = 'https://elsaspeak.com'
    }
    // membershipSelected = $('#paypal-form input[name="item_name"]').val();;
    const membershipSelected = localStorage.getItem('selected_package');
    var url = base_payment_url + '/payment/stripe/checkout?discount_code=' + DISCOUNT_CODE + '&membership=' + membershipSelected;
    location.href = url
}

var handleRedirectLogin = function () {
    saveSessionInfo('', '', '', '', '')
    localStorage.setItem('universal_signin_source_page', window.location.href)

    const params = {
        'from_url': window.location.href,
        'discount_code': DISCOUNT_CODE,
        'selected_package': localStorage.getItem('selected_package')
    }

    if(window.sendGTMEvent) sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );

    const queryString = new URLSearchParams(params).toString()
    const redirectParams = window.location.search ? window.location.search + `&${queryString}` : `?${queryString}`
    const redirectUrl = `${window.location.origin}/universal_signin_callback${redirectParams}`

    let baseUniversalSigninUrl = 'https://accounts.elsaspeak.com'
    if (ENVIRON != 'PROD') {
        baseUniversalSigninUrl = 'https://id-stg.elsanow.co'
    }

    const selectedPackage = localStorage.getItem('selected_package');
    const selectedPlan = $(`.select-plan.btn-cta[data-type="${selectedPackage}"]`);

    const currentQueryString = Object.fromEntries(new URLSearchParams(window.location.search));
    const currentLanguage = currentQueryString?._lang_ ?? null;

    const universalSignInParams = {
        'redirectUrl': redirectUrl,
        'authMethods': 'email,apple,google,facebook',
        'app_id': 'en_product',
        'ref': window.location.href,
        'selected_package': localStorage.getItem('selected_package'),
        'title': selectedPlan ? selectedPlan.text() : ''
    }

    if (currentLanguage) {
        universalSignInParams['lng'] = currentLanguage;
    }

    window.location.href = `${baseUniversalSigninUrl}?${new URLSearchParams(universalSignInParams).toString()}`
};

var showLoginModal = function () {
    var session_token = getSessionToken();

    //amplitude event tracking through GTM dataLayer
    var cookieContent = document.cookie.match(/SessionUser[^;]+/) ? document.cookie.match(/SessionUser[^;]+/)[0] : null;
    var session_id = cookieContent ? cookieContent.substring(cookieContent.indexOf("=") + 1) : null;
    var product_id = $(this).data("type");
    var eventType = '[Web] Product Page :: Option Clicked';
    var eventProperties = {
        "URL": window.location.href,
        "event_time": new Date().toISOString(),
        "product_id" : product_id,
        "session_id" : session_id
    };
    dataLayer.push({'event': 'logEvent', 'eventType': eventType, 'eventProperties': eventProperties});
    const is_b2b =  is_b2b_user();
    if (!session_token || is_b2b) {
        $("#js-elsa-upgrade").modal("hide");
        // $("#js-elsa-signup").modal("show");
        handleRedirectLogin();
    } else {
        $("#js-elsa-signup").modal('hide');
        // showModal();
        // goToCheckoutPage()
        afterLoginCallback();
    }
}

var logOut = function () {
    removeSessionInfo();

    let baseUniversalSigninUrl = 'https://accounts.elsaspeak.com'
    if (ENVIRON != 'PROD') {
        baseUniversalSigninUrl = 'https://id-stg.elsanow.co'
    }

    let redirectUrl = localStorage.getItem('universal_signin_source_page');
    if (!redirectUrl || !redirectUrl.startsWith('https://')) {
        redirectUrl = `${window.location.origin}/en/product`;
    }

    const queryString = new URLSearchParams({
        'redirectUrl': redirectUrl
    }).toString()

    localStorage.removeItem('universal_signin_source_page')

    window.location.href = `${baseUniversalSigninUrl}/logout?${queryString}`;
    return false;
}


function redirectToProfilePage() {
    if(window.sendGTMEvent) sendGTMEvent('load_profile_page');
    let url = `/profile/`;
    url = `/${window.LANGUAGE_CODE||'en'}/profile/`;
    window.location.href = url;
}

// var afterLoginCallback = function () {
//     // showModal();
//     goToCheckoutPage()
// }

var showProLtOnlyModal = function () {
    $("#js-elsa-upgrade").modal("hide");
    $("#js-elsa-signup").modal("hide");
    $("#pro-lt-only-popup").modal("show");
}

var afterLoginCallback = async function () {
    let userTier = await getUserTier();
    let code = 'free';
    let expire_at = null;
    let selected_package = localStorage.getItem("selected_package");
    if (!userTier) {
        alert("Can not get your information. Please try again later!");
        handleRedirectLogin();
        return;
    }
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
        goToCheckoutPage();
    } else if (code == 'pro' || code == 'premium') {
        redirectToProfilePage();
    }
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
        var email_payment_form = email_payment_form_val ? email_payment_form_val : null;
        return email_payment_form;
    } catch (error) {
        trackingError({errorMessage: 'get email: ' + error.message})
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
    var email = getSessionEmailOrUserId()
    if (!email) {
        var email = getEmailPaymentForm()
    }
    return email || ''
}

function initPackageButtonText() {
    if ($('.plan-box').length) {
        if(prices.trial_period_days.three_months_credit_premium) {
            const text = $('.plan-box a[data-type="three_months_credit_premium"]').text().replace('7', prices.trial_period_days.three_months_credit_premium);
            $('.plan-box a[data-type="three_months_credit_premium"]').text(text)
        }
        if(prices.trial_period_days.one_year_credit_premium) {
            const text = $('.plan-box a[data-type="one_year_credit_premium"]').text().replace('7', prices.trial_period_days.one_year_credit_premium);
            $('.plan-box a[data-type="one_year_credit_premium"]').text(text)
        }
    }
}

var loadPaymentSDK = function () {
    try {
        ElsaPaymentSDK.createPaymentForm('#payment-container', PAYMENT_CONFIG, {
            onSuccess: (data) => {
                console.log('Payment succeeded:', data)
                var thankYouUrl = getThankYouUrl(data.id, data.order_id);
                console.log(thankYouUrl);
                location.href = thankYouUrl;
            },
            onError: (error) => console.error('Payment failed:', error)
        })
    } catch(e) {
        console.log(e);
    }
}

$("document").ready(function () {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
    if (window.sendGTMEvent) sendGTMEvent('landing_visit');
    $(".select-plan").on("click", showLoginModal);
    classicUserWarning();
    initPackageButtonText();
});

