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
    if(window.selectPackageGeneralNew) return window.selectPackageGeneralNew(package);
    var membership = package;
    localStorage.setItem("selected_package", membership);
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', membership);
    if (window.sendGTMEvent) sendGTMEvent('product_click', membership);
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
    var membership = package;
    // if (package === 'lifetime_membership') {
    // if (package.startsWith('lifetime_membership') || package.startsWith('two_year')) {
    localStorage.setItem("selected_package", membership);
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', membership);
    if (window.sendGTMEvent) sendGTMEvent('product_click', membership);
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
    if(window.paymentEventsTracking) paymentEventsTracking('payment_load');
    $("#js-elsa-upgrade").modal("show");
    $("#elsa-payment-method").show();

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
    // [checkout as guest] change checkout as guest check variable to false when login modal shows and store it in localstorage to make it available in checkout and thank you pages
    window.PAY_AS_GUEST = false;
    localStorage.setItem('PAY_AS_GUEST', false);
    const is_b2b = is_b2b_user();
    if (!session_token || is_b2b) {
        $("#js-elsa-upgrade").modal("hide");
        $("#js-elsa-signup").modal("show");
        var package = $('#stripe-form input[name="item_name"]').val();
        if(window.sendGTMEvent) sendGTMEvent('login_popup', package);
        if(window.sendAppsFlyerEvent) sendAppsFlyerEvent('login_popup', package);
    } else {
        $("#js-elsa-signup").modal('hide');
        showModal();
    }
}

var logoutAndShowLoginModal = function () {
    removeSessionInfo();
    $('#pay-conflict-error').hide();
    $("#js-elsa-upgrade").modal("hide");
    $("#js-elsa-signup").modal("show");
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


//  [checkout as guest] function to set variable for ab test and store it in cookie for 30 days - this will enable 20% users for each ab test variant
var getVariant = function () {
    const abVariant = getCookie('ab_variant');
  
    if (abVariant) {
      return abVariant;
    } else {
      const randomNum = Math.random();
      let variant;
  
      if (randomNum < 0.2) {
        variant = 'A';
      } else if (randomNum < 0.4) {
        variant = 'B';
      } else if (randomNum < 0.6) {
        variant = 'C';
      } else if (randomNum < 0.8) {
        variant = 'D';
      } else {
        variant = 'E';
      }
  
      setCookie('ab_variant', variant, 30);
  
      return variant;
    }
  }
  
  var getCookie = function (name) {
    const cookies = document.cookie.split(';');
  
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.startsWith(name + '=')) {
        return cookie.substring(name.length + 1);
      }
    }
  
    return null;
  }
  
  var setCookie =  function (name, value, days) {
    const expires = new Date();
    expires.setTime(expires.getTime() + (days * 24 * 60 * 60 * 1000));
    document.cookie = `${name}=${value};expires=${expires.toUTCString()};path=/`;
  }
  
  //  [checkout as guest] to show checkout as guest first modal with 2 buttons which shows in variant B and C
  var showGuestModal = function () {
    var session_token = getSessionToken();
    if (session_token && !PAY_AS_GUEST) {
        showModal();
        return;
    }
    hideLoginModal();
    $("#checkout-as-guest-modal").modal("show");

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('faster_checkout', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('faster_checkout', localStorage.getItem("selected_package") || null);
  };
  
  //  [checkout as guest] show email input modal which is the second modal in variant B and C
  var showGuestEmailModal = function () {
    $("#guest-email-modal").modal("show");
    $("#checkout-as-guest-modal").modal("hide");
    $("#js-elsa-signup").modal('hide');

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('continue_as_guest', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('continue_as_guest', localStorage.getItem("selected_package") || null);

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('email_input', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('email_input', localStorage.getItem("selected_package") || null);
  };
  
  var showEmailError = function (field, message) {
    $(`#guest-${field}`).addClass('input-error');
    $(`.guest-${field}-error`).removeClass('hidden');
    $('.info').addClass('hidden');
    $(`.guest-${field}-error`).text(message);
  };

  //  [checkout as guest] function to create user token for guest checkout which is used in api instead of session token
  var createUserToken = function (email) {
    let x_user_token = email + " " + Math.floor(Date.now() / 1000);
    let encoded_string = btoa(x_user_token);
    return encoded_string;
  }

  //  [checkout as guest] changes when checkout popup loads
  var showCheckoutModal = function () {
    if(window.paymentEventsTracking) paymentEventsTracking('payment_load');
    
    $("#js-elsa-signup").modal('hide');
    $("#checkout-as-guest-modal").modal("hide");
    $("#js-elsa-upgrade").modal("show");
    $('.note').removeClass('hidden');

    window.PAY_AS_GUEST = true;
    localStorage.setItem('PAY_AS_GUEST', true);
    $('#submit-stripe').attr('disabled', true);
    $('#email').val('');
    $("#elsa-payment-method").hide();

    //  [checkout as guest] get email from cookie and set it in email input field of checkout popup - this cookie is stored when email is entered and submit the email input form
    if (getCookie('guest_email')) {
        USER_EMAIL = getCookie('guest_email');
        USER_TOKEN = createUserToken(USER_EMAIL);
        saveSessionInfo(USER_TOKEN, USER_TOKEN, USER_EMAIL, 'guest');
        $('.edit-email').removeClass('hidden');
        $('#email').attr('readonly', true);
        $('#email').addClass('readonly');
        $('#email').val(USER_EMAIL);
        // checkStripe();
        $('#submit-stripe').attr('disabled', false);
    }

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('continue_as_guest', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('continue_as_guest', localStorage.getItem("selected_package") || null);
  }
  
  //  [checkout as guest] to add variant params to the url
  var variantAdd = function (variant) {
    const url = new URL(window.location.href);
    url.searchParams.set('variant', variant);
    window.history.pushState({}, '', url);
  }

  var continueToCheckout = function () {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('continue_checkout', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('continue_checkout', localStorage.getItem("selected_package") || null);
    showLoginPopup();
  }

  var showLoginPopup = function () {
    $('#js-elsa-signup-container').hide();
    $('#js-elsa-login-container').show();
    $('.back').removeClass('signup-back');
    $('.back').addClass('login-back');
    $("#checkout-as-guest-modal").modal("hide");
    showLoginModal();
  }
  
  var showSignupContainer = function () {
    $('.back').addClass('signup-back');
    $('.back').removeClass('login-back');
  }
  
  var hideLoginModal = function () {
    $("#js-elsa-signup").modal("hide");
  }
  
  $(document).ready(() => {
    initAccount();

    //  [checkout as guest] QA purpose - to go thorugh each variant manually
    if (window.location.href.indexOf('variant') > -1) {

        $('#change2-signup-btn').on('click', showSignupContainer);
        $('#change2-login-btn').on('click', showLoginPopup);
  
      if (window.location.href.indexOf('variant=B') > -1) {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".email-back").on("click", showLoginPopup);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (window.location.href.indexOf('variant=C') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $(".email-back").on("click", showGuestModal);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);
  
      } else if (window.location.href.indexOf('variant=D') > -1) {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showCheckoutModal);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (window.location.href.indexOf('variant=E') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);

      } else {
        if (STRIPE_VERSION == 'v2') {
            if (typeof PAY_WITH_ACCOUNT === 'undefined' && (USER_EXTERNAL_ID.length > 0 && USER_EMAIL.length > 0)) {
                $(".select-plan").on("click", showConfirmAccountPopup);
            } else {
                $(".select-plan").on("click", showLoginModal);
            }
        } else {
            $(".select-plan").on("click", showLoginModal);
        }
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
      }
      // QA purpose

    } else {

      //  [checkout as guest] get variant and add it to the url 
      const variant = getVariant();
      variantAdd(variant);

      $('#change2-signup-btn').on('click', showSignupContainer);
      $('#change2-login-btn').on('click', showLoginPopup);

      if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
      if (window.sendGTMEvent) sendGTMEvent('landing_visit');

      if (variant === 'B') {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".email-back").on("click", showLoginPopup);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (variant === 'C') {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $(".email-back").on("click", showGuestModal);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);
  
      } else if (variant === 'D') {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showCheckoutModal);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (variant === 'E') {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);

      } else {
        if (STRIPE_VERSION == 'v2') {
            if (typeof PAY_WITH_ACCOUNT === 'undefined' && (USER_EXTERNAL_ID.length > 0 && USER_EMAIL.length > 0)) {
                $(".select-plan").on("click", showConfirmAccountPopup);
            } else {
                $(".select-plan").on("click", showLoginModal);
            }
        } else {
            $(".select-plan").on("click", showLoginModal);
        }
        $("body").on(".signup-back", "click", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
      }
    
    }

    //  [checkout as guest] click edit email in checkout page
    $('.edit-email span').click(function() {
        $('#email').attr('readonly', false);
        $('.edit-email').addClass('hidden');
        $('#email').removeClass('readonly');
    });
  
    const emailRegex = /^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;
    //  [checkout as guest] click continue as guest in email input form
    $('#guest-email-modal .continue-to-checkout-submit').click(() => {
        const email = $('#guest-email').val();
        const confirmEmail = $('#guest-confirm-email').val();
        $('#guest-email').removeClass('input-error');
        $('#guest-confirm-email').removeClass('input-error');
        $('.guest-email-error').addClass('hidden');
        $('.guest-confirm-email-error').addClass('hidden');
        if (email === '') {
          showEmailError('email', required_validate_msg);
        } else if (confirmEmail === '') {
          showEmailError('confirm-email', required_validate_msg);
        } else if (!emailRegex.test(email)) {
          showEmailError('email', email_validate_msg);
        } else if (!emailRegex.test(confirmEmail)) {
          showEmailError('confirm-email', email_validate_msg);
        } else if (email !== confirmEmail) {
          showEmailError('confirm-email', email_not_match_msg)
        } else {
          setCookie('guest_email', email, 1);
          $('#guest-email-modal').modal('hide');

          if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('email_checkout', localStorage.getItem("selected_package") || null);
          if (window.sendGTMEvent) sendGTMEvent('email_checkout', localStorage.getItem("selected_package") || null);

          showCheckoutModal()
      }
    });

    //  [checkout as guest] when email on checkout page chnaged create a user token with that email and save it in session
    $('#email').on('change keyup keydown focusout', function() {
      if (emailRegex.test($(this).val())) {
        USER_EMAIL = $(this).val();
        USER_TOKEN = createUserToken(USER_EMAIL);
        if(window.PAY_AS_GUEST) saveSessionInfo(USER_TOKEN, USER_TOKEN, USER_EMAIL, 'guest');
        $('#submit-stripe').attr('disabled', false);
        $(`#email`).removeClass('input-error');
      } else {
        $('#submit-stripe').attr('disabled', true);
        $(`#email`).addClass('input-error');
      }
    });
  });
  