function getVariant() {
  // Check if the 'ab_variant' cookie exists
  const abVariant = getCookie('ab_variant');

  if (abVariant) {
    // If the cookie exists, return its value
    return abVariant;
  } else {
    // If the cookie doesn't exist, generate a new variant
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

    // Set the 'ab_variant' cookie to expire in 30 days
    setCookie('ab_variant', variant, 30);

    return variant;
  }
}

function getCookie(name) {
  const cookies = document.cookie.split(';');

  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim();
    if (cookie.startsWith(name + '=')) {
      return cookie.substring(name.length + 1);
    }
  }

  return null;
}

function setCookie(name, value, days) {
  const expires = new Date();
  expires.setTime(expires.getTime() + (days * 24 * 60 * 60 * 1000));
  document.cookie = name + '=' + value + ';expires=' + expires.toUTCString() + ';path=/';
}

// Get the variant for the current user
const variant = getVariant();

var showGuestModal = function () {
    $("#js-elsa-signup").modal('hide');
    $("#checkout-as-guest-modal").modal("show")
}

var showGuestEmailModal = function () {
    $("#guest-email-modal").modal("show")
    $("#checkout-as-guest-modal").modal("hide")
    $("#js-elsa-signup").modal('hide');
}

$("document").ready(function () {
    if(window.location.href.indexOf('variant=B') > -1) {
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", showGuestEmailModal);
    } else if (window.location.href.indexOf('variant=C') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showGuestEmailModal);
        $(".continue-to-checkout").on("click",  showLoginModal);
    } else if (window.location.href.indexOf('variant=D') > -1) {
        $(".checkout-as-guest-button").removeClass("hidden");
        $(".continue-as-guest").on("click", goToCheckoutPage);
    } else if (window.location.href.indexOf('variant=E') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", goToCheckoutPage);
        $(".continue-to-checkout").on("click",  showLoginModal);
    }

    $('#guest-email-modal button').click(function() {
      var email = $('#email').val();
      var confirmEmail = $('#confirm-email').val();
      var emailRegex = /^[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;
      if (email === '' || confirmEmail === '') {
        email.addClass('input-error');
        confirmEmail.addClass('input-error');
        $('#guest-email-error').text('Email fields are required');
      } else if (!emailRegex.test(email) || !emailRegex.test(confirmEmail)) {
        email.addClass('input-error');
        confirmEmail.addClass('input-error');
        $('#guest-email-error').text('Invalid Email');
      } else if (email !== confirmEmail) {
        email.addClass('input-error');
        confirmEmail.addClass('input-error');
      } else {
        // store email in cookie
        setCookie('guest_email', email, 1);
        $('#guest-email-modal').modal('hide');
        goToCheckoutPage();
      }
    });
});
