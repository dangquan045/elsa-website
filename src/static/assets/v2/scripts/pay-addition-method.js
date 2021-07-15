function selectPackage(package) {
    var membership = package;
    if (package === 'one_year') {
        membership = 'one_year_credit';
        $("#elsa-paypal-option-btn").hide();
        $("#elsa-stripe-option-btn").css("max-width", "100%");
        $("#one-year-credit-summary").show();
        $("#lifetime-membership-summary").hide();
    } else if (package === 'life_time') {
        membership = 'lifetime_membership';
        $("#elsa-paypal-option-btn").show();
        $("#elsa-stripe-option-btn").css("max-width", "");
        $("#one-year-credit-summary").hide();
        $("#lifetime-membership-summary").show();
    }
    var e = $(this).data("type");

    $('#paypal-form input[name="item_name"]').val(membership);
    // we using currency USD for currency not support paypal
    $('#paypal-form input[name="amount"]').val((prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership] : prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency.toUpperCase());

    $('#stripe-form input[name="item_name"]').val(membership);
}

var showModal = function () {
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
    $("#js-elsa-upgrade").modal("show");

    var email = getSessionEmail();
    if (email) {
        $("#email").val(email)
        $("#email-form-group").hide()
    } else {
        $("#email-form-group").show()
    }
};

var showLoginModal = function () {
    var session_token = getSessionToken();
    if (!session_token) {
        $("#js-elsa-signup").modal("show");
    } else {
        $("#js-elsa-signup").modal('hide');
        showModal();
    }
}

var afterLoginCallback = function () {
    showModal();
}

var setLoadingStatus = function (loading) {
    if (loading) {
        loadingL();
    }
    else {
        stopLoadingL();
    }
}

var getEmailPaymentForm = function () {
    try {
        var email_payment_form_val = $("#email").val();
        var email_payment_form = email_payment_form_val ? email_payment_form_val : null;
        return email_payment_form;
    }
    catch (error) {
        return ''
    }
}

var getSessionEmailOrEmailPaymentForm = function () {
    var email = getSessionEmail()
    if (!email) {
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


$("document").ready(function () {
    $(".select-plan").on("click", showLoginModal);
});