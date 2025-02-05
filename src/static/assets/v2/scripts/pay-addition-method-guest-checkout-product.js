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
  localStorage.setItem("selected_package", membership);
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
  if (ENVIRON != 'PROD') {
      base_payment_url = 'https://web-stag.elsanow.co'
  } else {
      base_payment_url = 'https://elsaspeak.com'
  }
  // base_payment_url = 'http://localhost:5000'
  membershipSelected = $('#paypal-form input[name="item_name"]').val();
  // if current url contains for_qa_only=true param please apppend it to the checkout url
  if (window.location.href.indexOf('for_qa_only=true') > -1) {
      membershipSelected += '&for_qa_only=true';
  }
  var url = base_payment_url + '/payment/stripe/checkout?discount_code=' + DISCOUNT_CODE + '&membership=' + membershipSelected + '&variant=' + urlVariant();
  location.href = url
}

var showLoginModal = function () {
  var session_token = getSessionToken();
  // [checkout as guest] change checkout as guest check variable to false when login modal shows and store it in localstorage to make it available in checkout and thank you pages
  window.PAY_AS_GUEST = false;
  localStorage.setItem('PAY_AS_GUEST', false);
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
      $("#js-elsa-signup").modal("show");
      if(window.sendGTMEvent) sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );
      if(window.sendAppsFlyerEvent) sendAppsFlyerEvent('login_popup', localStorage.getItem("selected_package") || null );
  } else {
      $("#js-elsa-signup").modal('hide');
      $("#elsa-payment-method").show();
      // showModal();
      // goToCheckoutPage()
      afterLoginCallback();
  }
}

var logOut = function () {
  removeSessionInfo();
  parent.history.go(-2);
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

  return email

}

var getSessionEmailOrEmailPaymentFormOrUserId = function () {
  var email = getSessionEmailOrUserId()
  if (!email) {
      var email = getEmailPaymentForm()
  }
  return email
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
    afterLoginCallback();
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

//  [checkout as guest] goto checkout page as guest
var showCheckoutModal = function () {
    setLoadingStatus(true);
    window.PAY_AS_GUEST = true;
    localStorage.setItem('PAY_AS_GUEST', true);
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('continue_as_guest', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('continue_as_guest', localStorage.getItem("selected_package") || null);
    goToCheckoutPage();
}

//  [checkout as guest] changes when checkout page loads
var checkoutPageActions = function () {

  window.PAY_AS_GUEST = localStorage.getItem('PAY_AS_GUEST') === 'false'? false : true;
  if (window.PAY_AS_GUEST) {
    $('.note').removeClass('hidden');
    $('#submit-stripe').attr('disabled', true);
    $('#email').val('');
    $("#elsa-payment-method").hide();
    $('.header-text').text('Checkout as Guest');

    //  [checkout as guest] get email from cookie and set it in email input field - this cookie is stored when email is entered and submit the email input form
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
  }
}

//  [checkout as guest] to add variant params to the url
var variantAdd = function (variant) {
  const url = new URL(window.location.href);
  url.searchParams.set('variant', variant);
  window.history.pushState({}, '', url);
}

// [checkout as guest] write fubction to get variant from url
var urlVariant = function () {
  const url = new URL(window.location.href);
  return url.searchParams.get('variant');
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

var continueToCheckout = function () {
  if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('continue_checkout', localStorage.getItem("selected_package") || null);
  if (window.sendGTMEvent) sendGTMEvent('continue_checkout', localStorage.getItem("selected_package") || null);
  showLoginPopup();
}


$(document).ready(() => {
  
  //  [checkout as guest] QA purpose - to go thorugh each variant manually
  if (window.location.href.indexOf('variant') > -1) {

    $('#change2-signup-btn').on('click', showSignupContainer);
    $('#change2-login-btn').on('click', showLoginPopup);
    
    if (window.location.href.indexOf('variant=B') > -1) {
      $(".select-plan").on("click", showLoginPopup);
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".email-back").on("click", showLoginPopup);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", hideLoginModal);
      checkoutPageActions()

    } else if (window.location.href.indexOf('variant=C') > -1) {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".continue-to-checkout").on("click", continueToCheckout);
      $(".email-back").on("click", showGuestModal);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", showGuestModal);
      checkoutPageActions()

    } else if (window.location.href.indexOf('variant=D') > -1) {
      $(".select-plan").on("click", showLoginPopup);
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showCheckoutModal);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", hideLoginModal);
      checkoutPageActions();

    } else if (window.location.href.indexOf('variant=E') > -1) {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showCheckoutModal);
      $(".continue-to-checkout").on("click", continueToCheckout);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", showGuestModal);
      checkoutPageActions();

    } else {
        $(".select-plan").on("click", showLoginPopup);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
    }
    // QA purpose end
  } else {

    //  [checkout as guest] get variant and add it to the url
    const variant = getVariant();
    variantAdd(variant);

    $('#change2-signup-btn').on('click', showSignupContainer);
    $('#change2-login-btn').on('click', showLoginPopup);

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
    if (window.sendGTMEvent) sendGTMEvent('landing_visit');

    //  [checkout as guest] show modals based on variants
    if (variant === 'B') {
      $(".select-plan").on("click", showLoginPopup);
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".email-back").on("click", showLoginPopup);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", hideLoginModal);
      checkoutPageActions()

    } else if (variant === 'C') {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".continue-to-checkout").on("click", continueToCheckout);
      $(".email-back").on("click", showGuestModal);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", showGuestModal);
      checkoutPageActions()

    } else if (variant === 'D') {
      $(".select-plan").on("click", showLoginPopup);
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showCheckoutModal);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", hideLoginModal);
      checkoutPageActions();

    } else if (variant === 'E') {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showCheckoutModal);
      $(".continue-to-checkout").on("click", continueToCheckout);
      $("body").on("click", ".signup-back", showLoginPopup);
      $("body").on("click", ".login-back", showGuestModal);
      checkoutPageActions();

    } else {
      $(".select-plan").on("click", showLoginPopup);
      $("body").on("click", ".signup-back", showLoginPopup);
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

  // [checkout as guest] email input in checkout page is changed create a user token with that email and add it to the session  
  $('#email').on('change keyup keydown focusout', function() {

    if (emailRegex.test($(this).val())) {
      USER_EMAIL = $(this).val();
      console.log('USER_EMAIL', USER_EMAIL);
      USER_TOKEN = createUserToken(USER_EMAIL);
      console.log('USER_TOKEN', USER_TOKEN);
      if(window.PAY_AS_GUEST) saveSessionInfo(USER_TOKEN, USER_TOKEN, USER_EMAIL, 'guest');
      $('#submit-stripe').attr('disabled', false);
      $(`#email`).removeClass('input-error');

    } else {
      $('#submit-stripe').attr('disabled', true);
      $(`#email`).addClass('input-error');
    }

  });
});
