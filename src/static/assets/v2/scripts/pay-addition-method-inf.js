function selectInfPackage(package) {
    var membership = package;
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
            const trialText = getButtonText(package);
            $('#stripe-form button').text(trialText);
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
    $('#elsa-paypal').data('membership', package);
    $('#elsa-paypal').attr('membership', package);
    var e = $(this).data("type");

    $('#paypal-form input[name="item_name"]').val(membership);
    // we using currency USD for currency not support paypal
    $('#paypal-form input[name="amount"]').val((prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership] : prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency.toUpperCase());

    $('#stripe-form input[name="item_name"]').val(membership);
    renderDropdownPackage();
}

function getButtonText(package, ) {
    if ($.isEmptyObject(prices)) {
        return '';
    }
    const packageType = getPackageType(package);
    if (prices[packageType]) {
        const packageInfo = prices.variant[packageType][package];
        return packageInfo ? packageInfo.interface.button_text : '';
    }
    return free_trial_text;
}