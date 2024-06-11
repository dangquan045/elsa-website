function getProductType(package_code) {
    if (prices.product_type && package_code in prices.product_type) return prices.product_type[package_code];
    
    if (package_code.includes('premium')) return 'premium';
    return null;
}
function getPackageType(package_code) {
    if (prices.onetime && package_code in prices.onetime) return 'onetime';
    else return 'subscription'
}
function getPackageProductId(package_code) {
    if (prices.onetime && package_code in prices.onetime) return prices.onetime[package_code];
    if (prices.subscription && package_code in prices.subscription) return prices.subscription[package_code];
    return null;
}

function getOnetimePackageProductId(package_code) {
    if (prices.onetime && package_code in prices.onetime) return prices.onetime[package_code];
    return null;
}

function getNextSubscriptionDate(package) {
    var year = new Date().getFullYear();
    var month = new Date().getMonth();
    var day = new Date().getDate();
    var date = null;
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
    return date;
}
function selectPackageGeneralNew(package) {
    var membership = package;
    localStorage.setItem("selected_package", membership);
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('product_click', membership);
    if (window.sendGTMEvent) sendGTMEvent('product_click', membership);
    
    try {
        window.membership_ = membership;
        // Safe to redeclare membership_ later (JS)
    } catch (e) {
        
    }
    if (getPackageType(package) == 'onetime') {
        $('.recurring-alert').hide();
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
            if (typeof free_trial_text != "undefined" && !window.content_obj) {
                free_trial_text = free_trial_text.replace('trial_days', trial_days)
                $('#stripe-form button').text(free_trial_text);
            }
        } else {
            date = getNextSubscriptionDate(package);
            if (typeof subscribe_text != "undefined" && !window.content_obj) {
                $('#stripe-form button').text(subscribe_text);
            }
        }
        if(date) $('.date').text(date.getDate() + 'th ' + shortMonths[date.getMonth()] + ' ' + date.getFullYear());
        $('.recurring-alert').hide();
        $(`#${package}_text`).show();
        $(`#${membership}_text`).show();

        $("#only-stripe-payment-method-label").show();
        $("#all-payment-method-label").hide();

        $("#elsa-paypal-option-btn").hide();
        $("#elsa-stripe-option-btn").css("max-width", "100%");
        $("#elsa-stripe-option-btn").css("width", "100%");
    }


    $('#paypal-form input[name="item_name"]').val(membership);
    // we using currency USD for currency not supported by paypal
    $('#paypal-form input[name="amount"]').val((prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership] : prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency.toUpperCase());

    $('#stripe-form input[name="item_name"]').val(membership);

    // show/hide
    $(".plan-summary").hide();
    $(`#${package}_summary`).show();
    $('.modal-title').hide();
    $('.payment-sub-button').hide();
    $(`.${package}-trial-days`).show();
    $('#elsa-paypal').data('membership', package);
    $('#elsa-paypal').attr('membership', package);
}
