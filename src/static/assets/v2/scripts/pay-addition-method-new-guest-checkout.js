function trackingError(error) {
  if (typeof window.tracking_error === 'function') {
      window.tracking_error(error)
  }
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
  window.PAY_AS_GUEST = false;
  localStorage.setItem('PAY_AS_GUEST', false);
  var is_b2b =  is_b2b_user();
  if (!session_token || is_b2b) {
      $("#js-elsa-upgrade").modal("hide");
      $("#js-elsa-signup").modal("show");
      if(window.sendAppsFlyerEvent) sendAppsFlyerEvent('login_popup', localStorage.getItem("selected_package") || null );
      if(window.sendGTMEvent) sendGTMEvent('login_popup', localStorage.getItem("selected_package") || null );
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
  renderLoginRecaptcha();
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

// set the variant and store it in cookie for A/B testing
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
  
  var showGuestModal = function () {
    var session_token = getSessionToken();
    if (session_token && !PAY_AS_GUEST) {
      showLoginModal();
      return;
    }
    hideLoginModal();
    $("#checkout-as-guest-modal").modal("show");

    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('faster_checkout', localStorage.getItem("selected_package") || null);
    if (window.sendGTMEvent) sendGTMEvent('faster_checkout', localStorage.getItem("selected_package") || null);
  };
  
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

  var createUserToken = function (email) {
    let x_user_token = email + " " + Math.floor(Date.now() / 1000);
    let encoded_string = btoa(x_user_token);
    return encoded_string;
  }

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
  
  // to add variant params to the url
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

    // QA purpose
    if (window.location.href.indexOf('variant') > -1 && $(".continue-as-guest").length > 0) {

      $('#change2-signup-btn').on('click', showSignupContainer);
      $('#change2-login-btn').on('click', showLoginPopup);
  
      if (window.location.href.indexOf('variant=B') > -1) {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".email-back").on("click", showLoginPopup);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (window.location.href.indexOf('variant=C') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $(".email-back").on("click", showGuestModal);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);
  
      } else if (window.location.href.indexOf('variant=D') > -1) {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showCheckoutModal);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (window.location.href.indexOf('variant=E') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $("body").on("click", ".signup-back", showLoginPopup);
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
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
      }
      // QA purpose

    } else {

      const variant = getVariant();
      variantAdd(variant);

      if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('landing_visit');
      if (window.sendGTMEvent) sendGTMEvent('landing_visit');

      $('#change2-signup-btn').on('click', showSignupContainer);
      $('#change2-login-btn').on('click', showLoginPopup);

      if (variant === 'B') {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".email-back").on("click", showLoginPopup);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (variant === 'C') {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $(".email-back").on("click", showGuestModal);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", showGuestModal);
  
      } else if (variant === 'D') {
        $(".select-plan").on("click", showLoginModal);
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showCheckoutModal);
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
  
      } else if (variant === 'E') {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
        $(".continue-to-checkout").on("click", continueToCheckout);
        $("body").on("click", ".signup-back", showLoginPopup);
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
        $("body").on("click", ".signup-back", showLoginPopup);
        $("body").on("click", ".login-back", hideLoginModal);
      }
    
    }

    // click edit email in checkout page
    $('.edit-email span').click(function() {
        $('#email').attr('readonly', false);
        $('.edit-email').addClass('hidden');
        $('#email').removeClass('readonly');
    });
  
    const emailRegex = /^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;
    // click continue as guest in email input form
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
  