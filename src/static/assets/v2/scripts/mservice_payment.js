var payment = {};

payment.orderInformation = {
    record_id: RECORD_ID,
    email: RECORD_EMAIL,
    name: RECORD_NAME,
    phone: RECORD_PHONE,
    lead_source: LEAD_SOURCE,
    membership: 'lifetime_membership'
}
payment.payWithMomo = function () {
    payment.orderInformation.membership = $('input[name=os0]').val();
    $.ajax({
        type: "GET",
        url: '/get-momo-url',
        data: payment.orderInformation,
        dataType: 'json',
        success: function (result) {
           location.href = result.pay_url;
        }
    });

}