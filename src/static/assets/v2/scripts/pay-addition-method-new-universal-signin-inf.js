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
    // TODO: Handle redirect to login page/modal if session is expired.
    $('#pay-error').show();
    $('#pay-error').text(message);
    setTimeout(function () {
        $("#pay-error").fadeOut(1500);
    }, 4000);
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
    var session_token = getActiveSession();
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
    $('#js-elsa-upgrade').on('shown.bs.modal', function () {
      let nova_mode = session_token.profile?.nova_mode;
      if (!nova_mode) {
        $('.js-classic-user-warning').show();
      }
    });

    var email = getSessionEmail();
    if (email) {
        $("#js-elsa-upgrade #email").val(email)
        $("#email-form-group").hide()
        $('.header-text .email').text(email);
    } else {
        $("#email-form-group").show()
        $('.header-text').hide();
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
    const selectedPlan = $(`.select-plan#${selectedPackage}:nth(0)`);
    const title = selectedPlan ? selectedPlan.text()?.trim() : ''

    let baseUniversalSigninUrl = 'https://accounts.elsaspeak.com'
    if (ENVIRON != 'PROD') {
        baseUniversalSigninUrl = 'https://id-stg.elsanow.co'
    }

    window.location.href = `${baseUniversalSigninUrl}?redirectUrl=${redirectUrl}&authMethods=email,apple,google,facebook&app_id=crm&ref=${window.location.href}&selected_package=${localStorage.getItem('selected_package')}&lng=${window.LANGUAGE_CODE||'en'}&title=${title}`
};

var showLoginModal = function () {
    var session_token = getSessionToken();
    var is_b2b =  is_b2b_user();
    if (!session_token || is_b2b) {
        $("#js-elsa-upgrade").modal("hide");
        // $("#js-elsa-signup").modal("show");
        sendAppsFlyerEvent('login_popup', localStorage.getItem("selected_package") || null );
        sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );

        handleRedirectLogin();
    } else {
        $("#js-elsa-signup").modal('hide');
        afterLoginCallback();
        // showModal();
    }
}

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

var logoutAndShowLoginModal = function () {
    removeSessionInfo();
    $('#pay-conflict-error').hide();
    $("#js-elsa-upgrade").modal("hide");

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

    // $("#js-elsa-signup").modal("show");
}

var showProLtOnlyModal = function () {
    $("#js-elsa-upgrade").modal("hide");
    $("#js-elsa-signup").modal("hide");
    $("#pro-lt-only-popup").modal("show");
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
    if (!userTier) return alert("Can not get your information. Please try again later!");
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
    if (!email || (email && !validateEmail(email))) {
        email = getEmailPaymentForm()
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

    $('.email').text(USER_EMAIL);
    $('#email').val(USER_EMAIL);
    $('.log-out').hide();
    if(window.paymentEventsTracking) paymentEventsTracking('payment_load');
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

const getUserInfo = async (accessToken) => {
    const apiUrl = 'https://pool.elsanow.io/user'
    if (ENVIRON != 'PROD') {
        apiUrl = 'https://staging.elsanow.co/user'
    }

    var settings = {
        "url": `${apiUrl}/api/v1/account`,
        "method": "GET",
        "timeout": 0,
        "headers": {
            "x-session-token": accessToken,
            "Accept": "application/json",
        },
    };

    const resp = await $.ajax(settings).done(function (response) {
        console.log('getUserInfo')
        console.log(response)
        return response
    });

    return resp;
}

$("document").ready(function () {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
    if (window.sendGTMEvent) sendGTMEvent('landing_visit');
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

    setTimeout(() => {
        var session_token = getSessionToken();
        var is_b2b =  is_b2b_user();
        const searchParams = new URLSearchParams(window.location.search);
        const selectedPackage = searchParams.get('selected_package');
        if (session_token && !is_b2b && selectedPackage) {
            selectInfPackage(selectedPackage);
            afterLoginCallback();
        }
        else if (!session_token && selectedPackage) {
            selectInfPackage(selectedPackage);

            const encodedAuthData = getCookieByKey("auth_data");
            if (!encodedAuthData) {
                return
            }

            const authData = JSON.parse(atob(encodedAuthData.replaceAll('"', '')));

            if (!authData || !authData?.access_token) {
                return showLoginModal();
            }

            let apiUrl = 'https://pool.elsanow.io/user'
            if (ENVIRON != 'PROD') {
                apiUrl = 'https://staging.elsanow.co/user'
            }

            var settings = {
                "url": `${apiUrl}/api/v1/account`,
                "method": "GET",
                "timeout": 0,
                "headers": {
                    "x-session-token": authData.access_token,
                    "Accept": "application/json",
                },
            };

            $.ajax(settings).done(function (response) {

                saveSessionInfo(authData.access_token, response?.external_id, response?.email, null, response?.nova_mode);

                const is_b2b = response?.is_b2b_user;
                if (!is_b2b) {
                    afterLoginCallback();
                }
            });

        }
    }, 200)
});