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
    if (session_token) {
        showCheckoutModal();
        return;
    }
    $("#checkout-as-guest-modal").modal("show");
    if(window.popupLoded === true) {
        $("#js-elsa-signup").modal('hide');
      }
      else {
        var checkInterval = setInterval(function() {
          if (window.popupLoded) {
            clearInterval(checkInterval); // Stop the interval
            $("#js-elsa-signup").modal('hide');
            // ...
          }
        }, 100);
      }
  };
  
  var showGuestEmailModal = function () {
    $("#guest-email-modal").modal("show");
    $("#checkout-as-guest-modal").modal("hide");
    $("#js-elsa-signup").modal('hide');

  };
  
  var showEmailError = function (field, message) {
    $(`#guest-${field}`).addClass('input-error');
    $(`.guest-${field}-error`).removeClass('hidden');
    $('.info').addClass('hidden');
    $(`.guest-${field}-error`).text(message);
  };

  var showCheckoutModal = function () {
    $("#js-elsa-signup").modal('hide');
    $("#checkout-as-guest-modal").modal("hide");
    $("#js-elsa-upgrade").modal("show");
    $('.note').removeClass('hidden');
    const guestEmail = getCookie('guest_email');
            if (guestEmail) {
              $('#email').val(guestEmail);
              $('.edit-email').removeClass('hidden');
                $('#email').attr('readonly', true);
                $('#email').addClass('readonly');
            }
  }
  
  var variantAdd = function (variant) {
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
        $(".continue-as-guest").on("click", showCheckoutModal);
  
      } else if (window.location.href.indexOf('variant=E') > -1) {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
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
        $(".continue-as-guest").on("click", showCheckoutModal);
  
      } else if (variant === 'E') {
        $(".select-plan").on("click", showGuestModal);
        $(".continue-as-guest").on("click", showCheckoutModal);
        $(".continue-to-checkout").on("click", () => {
          showLoginModal();
          $("#checkout-as-guest-modal").modal("hide");
        });
        $(".back").removeClass("hidden");
        $(".back").on("click", showGuestModal);
      }
    
    }
    $('.edit-email span').click(function() {
        $('#email').attr('readonly', false);
        $('.edit-email').addClass('hidden');
        $('#email').removeClass('readonly');
});
  
    $('#guest-email-modal .continue-to-checkout').click(() => {
        const email = $('#guest-email').val();
        const confirmEmail = $('#guest-confirm-email').val();
        const emailRegex = /^[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}$/;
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
        showCheckoutModal()
      }
    });
  
    
  });
  