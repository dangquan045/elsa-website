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
  
  const variant = getVariant();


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
        $(".checkout-as-guest-button").css("display", "block");
    } else
        $(".select-plan").on("click", showLoginModal);
    $("#continue-to-checkout").on("click",  showLoginModal);
    $("#continue-as-guest").on("click", showGuestEmailModal);
});