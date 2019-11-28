// Require jquery.js
function check_payment(phone, success_callback, fail_callback) {
    $.ajax({
        type: "GET",
        url: '/check-payment',
        data: {
            phone: phone
        },
        dataType: 'json',
        success: function (results) {
            if (results.can_payment) {
                success_callback();
            } else {
                fail_callback();
            }
        }
    });
}