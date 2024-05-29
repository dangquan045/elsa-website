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

var showGuestLoginModal = function () {
    $("#js-elsa-signup").modal("show")
    $("#checkout-as-guest-modal").modal("hide")
}


$("document").ready(function () {
    if(window.location.href.indexOf('variant=C') > -1 || variant == 'C')
        $(".select-plan").on("click", showGuestModal);
    else if (window.location.href.indexOf('variant=B') > -1 || variant == 'B') 
        $(".select-plan").on("click", showGuestEmailModal);
    else
        $(".select-plan").on("click", showLoginModal);
    $("#continue-to-checkout").on("click",  showGuestLoginModal);
    $("#continue-as-guest").on("click", showGuestEmailModal);
});