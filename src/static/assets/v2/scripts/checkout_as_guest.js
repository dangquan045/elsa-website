function getVariant() {
    const randomNum = Math.random();
    if (randomNum < 0.2) {
      return 'A';
    } else if (randomNum < 0.4) {
      return 'B';
    } else if (randomNum < 0.6) {
      return 'C';
    } else if (randomNum < 0.8) {
      return 'D';
    } else {
      return 'E';
    }
  }
  // check if cookie exists
if (document.cookie.indexOf('variant=') > -1) {
    const cookieValue = document.cookie
      .split('; ')
      .find(row => row.startsWith('variant='))
      .split('=')[1];
    const variant = cookieValue;
  }
  else {
    const variant = getVariant();
    //set cookie value
    document.cookie = `variant=${variant}; path=/`;
    return variant;
  }

var showGuestModal = function () {
    $("#checkout-as-guest-modal").modal("show")
}

var showGuestEmailModal = function () {
    $("#guest-email-modal").modal("show")
    $("#checkout-as-guest-modal").modal("hide")
}

$("document").ready(function () {
    if(window.location.href.indexOf('variant=C') > -1 || variant == 'C') {
        $("#js-elsa-signup").modal('hide');
        $(".select-plan").on("click", showGuestModal);
    } else if (window.location.href.indexOf('variant=B') > -1 || variant == 'B') {
        $(".checkout-as-guest-button").removeClass("hidden");
    } else if (window.location.href.indexOf('variant=D') > -1 || variant == 'D') {
        $(".select-plan").on("click", showLoginModal);
    } else if (window.location.href.indexOf('variant=E') > -1 || variant == 'E') {
        $(".checkout-as-guest-button").removeClass("hidden");
    }
    $("#continue-to-checkout").on("click",  showLoginModal);
    $("#continue-as-guest").on("click", showGuestEmailModal);
});