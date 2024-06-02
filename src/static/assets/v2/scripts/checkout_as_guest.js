var getVariant = () => {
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

var getCookie = (name) => {
  const cookies = document.cookie.split(';');

  for (let i = 0; i < cookies.length; i++) {
    const cookie = cookies[i].trim();
    if (cookie.startsWith(name + '=')) {
      return cookie.substring(name.length + 1);
    }
  }

  return null;
}

var setCookie =  (name, value, days) => {
  const expires = new Date();
  expires.setTime(expires.getTime() + (days * 24 * 60 * 60 * 1000));
  document.cookie = `${name}=${value};expires=${expires.toUTCString()};path=/`;
}

var showGuestModal = function () {
  setTimeout(() => {
    $("#js-elsa-signup").css("display", "none");
  }, 300);
  $("#checkout-as-guest-modal").modal("show");
};

var showGuestEmailModal = () => {
  $("#guest-email-modal").modal("show");
  $("#checkout-as-guest-modal").modal("hide");
  $("#js-elsa-signup").modal('hide');
};

var showEmailError = (message='') => {
  $('#email').addClass('input-error');
  $('#confirm-email').addClass('input-error');
  $('.guest-email-error').removeClass('hidden');
  $('.info').addClass('hidden');
  if (message !== '')
    $('.guest-email-error').text(message);
};

var variantAdd = (variant) => {
  const url = new URL(window.location.href);
  url.searchParams.set('variant', variant);
  window.history.pushState({}, '', url);
}

$(document).ready(() => {

  if (window.location.href.indexOf('variant') > -1) {

    if (window.location.href.indexOf('variant=B') > -1) {
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".back").on("click", showLoginModal);

    } else if (window.location.href.indexOf('variant=C') > -1) {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".continue-to-checkout").on("click", () => {
        showLoginModal();
        $("#checkout-as-guest-modal").modal("hide");
      });
      $(".back").removeClass("hidden");
      $(".back").on("click", showGuestModal);

    } else if (window.location.href.indexOf('variant=D') > -1) {
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", goToCheckoutPage);

    } else if (window.location.href.indexOf('variant=E') > -1) {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", goToCheckoutPage);
      $(".continue-to-checkout").on("click", () => {
        showLoginModal();
        $("#checkout-as-guest-modal").modal("hide");
      });
      $(".back").removeClass("hidden");
      $(".back").on("click", showGuestModal);
    }

  } else {
    const variant = getVariant();
    variantAdd(variant);
    if (variant === 'B') {
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".back").on("click", showLoginModal);

    } else if (variant === 'C') {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", showGuestEmailModal);
      $(".continue-to-checkout").on("click", () => {
        showLoginModal();
        $("#checkout-as-guest-modal").modal("hide");
      });
      $(".back").removeClass("hidden");
      $(".back").on("click", showGuestModal);

    } else if (variant === 'D') {
      $(".checkout-as-guest-button").removeClass("hidden");
      $(".continue-as-guest").on("click", goToCheckoutPage);

    } else if (variant === 'E') {
      $(".select-plan").on("click", showGuestModal);
      $(".continue-as-guest").on("click", goToCheckoutPage);
      $(".continue-to-checkout").on("click", () => {
        showLoginModal();
        $("#checkout-as-guest-modal").modal("hide");
      });
      $(".back").removeClass("hidden");
      $(".back").on("click", showGuestModal);
    }
  }

  $('#guest-email-modal button').click(() => {
    const email = $('#email').val();
    const confirmEmail = $('#confirm-email').val();
    const emailRegex = /^[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;

    if (email === '' || confirmEmail === '') {
      showEmailError('Email fields are required');
    } else if (!emailRegex.test(email) || !emailRegex.test(confirmEmail)) {
      showEmailError('Invalid Email');
    } else if (email !== confirmEmail) {
      showEmailError()
    } else {
      $('#email').removeClass('input-error');
      $('.guest-email-error').addClass('hidden');
      $('info').removeClass('hidden');
      setCookie('guest_email', email, 1);
      $('#guest-email-modal').modal('hide');
      goToCheckoutPage();
    }
  });

  
});
