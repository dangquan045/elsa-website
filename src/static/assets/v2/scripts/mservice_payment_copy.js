$(document).ready(function () {
    //Select QR code
    $('#select-qr').on('click', function () {
        if (payment.qr_method === '') {
            $('#paynow').prop('disabled', true);
            $('#btn_buy_now_mobile').prop('disabled', true);
        }
    })
    // end
    $('#acb-info').hide();
    $('#district').hide();
    $('#ward').hide();
    $('input:radio[name=method]').change(function () {
        if (is_mobile === 'True') {
            $('.select-method').removeClass('active');
            $(this).parent().parent().addClass('active');
        } else {
            $('.method').removeClass('active');
            $(this).parent().addClass('active');
        }
        payment.method = parseInt(this.value);
        payment.getPrice();
        payment.initDiscount();
    });
    payment.getPrice();
    $('#vat-checkbox').on('change', function () {
        $('#collapseVat input, #collapseVat textarea').prop('disabled', !$('#vat-checkbox').prop('checked'));
    })
    // $('#city').keyup(function () {
    //     if (this.value.length > 0) {
    //         $('#district').show();
    //     } else {
    //         $('#district').hide();
    //     }
    // });
    // $('#district').keyup(function () {
    //     if (this.value.length > 0) {
    //         $('#ward').show();
    //     } else {
    //         $('#ward').hide();
    //     }
    // });
});
var payment = {};
payment.membership = MEMBERSHIP;
var PRICE = PRICE || '0';
payment.price = parseInt(PRICE);
payment.method = 1;
payment.discount = 0;
payment.qr_method = ''
if (payment.membership === 'one_year_credit') {
    payment.price = payment.price || 865000;
    payment.price += payment.discount;
} else if (payment.membership === 'six_months_credit') {
    payment.price = payment.price || 489000;
} else if (payment.membership === 'three_months_credit') {
    payment.price = payment.price || 289000;
} else if (payment.membership === 'one_month_credit') {
    payment.price = payment.price || 99000;
} else if (payment.membership === 'two_years_credit') {
    payment.price = payment.price || 1395000;
} else {
    payment.price = payment.price || 1965000;
    payment.price += payment.discount;
}
// TODO: throw error and push notification to admin if not payment.price
payment.pay_price = 1995000;
payment.orderInformation = {
    crm_id: RECORD_ID,
    record_id: RECORD_ID,
    email: RECORD_EMAIL,
    name: RECORD_NAME,
    phone: RECORD_PHONE,
    discount_code: DISCOUNT_CODE,
    lead_source: LEAD_SOURCE,
    web_tracking_lead_source: WEB_TRACKING_LEAD_SOURCE,
    type: type,
    membership: MEMBERSHIP,
    momo_url: ''
}

payment.payWithMomo = function () {
    if (payment.orderInformation.momo_url) {
        location.href = payment.orderInformation.momo_url;
    } else {
        // if ($('input[name=os0]').val()) {
        //     payment.orderInformation.membership = $('input[name=os0]').val();
        // }
        payment.orderInformation.price = payment.pay_price;
        $.ajax({
            type: "GET",
            // url: '/get-momo-url-custom-price',
            url: momo_url_api,
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                location.href = result.pay_url;
            }
        });
    }
}

payment.payWithPayoo = function () {
    if ($('form#frmPayByPayoo input[name=OrdersForPayoo]').val()) {
        $('#frmPayByPayoo').submit();
    } else {
        payment.getPayooForm(payment.orderInformation);
    }

}

payment.getPayooForm = function (orderInformation) {
    $.ajax({
        type: "GET",
        url: '/get-payoo-form',
        data: orderInformation,
        dataType: 'json',
        success: function (result) {
            $('form#frmPayByPayoo input[name=OrdersForPayoo]').val(result.order_for_payoo);
            $('form#frmPayByPayoo input[name=CheckSum]').val(result.payoo_checksum);
            $('#frmPayByPayoo').submit();
        }
    });
}

payment.payWithPaypal = function () {
    // $('#paypal-form').submit();
    var new_price = $('#paypal-form input[name="amount"]').val();
    var order_no = $('#paypal-form input[name="item_number"]').val();
    var signature = $('#paypal-form input[name="custom"]').val();
    var membership = DISCOUNT_FIRST.membership;
    var price = parseFloat(DISCOUNT_FIRST.usd);
    var button = $('#paynow');
    button.button('loading');
    if (!new_price || !order_no || !signature) {
        $.post(
            '/payment/check-discount-paypal',
            {
                'voucher': $('#discount-input').val(),
                'currency': 'usd',
                'discount_code': DISCOUNT_CODE,
                'lead_source': LEAD_SOURCE,
                'membership': membership,
                'price': price,
                'method': 'paypal',
                'email': payment.orderInformation.email,
                'phone': payment.orderInformation.phone,
                'crm_id': payment.orderInformation.record_id,
                'name': payment.orderInformation.name,
                'type': payment.orderInformation.type,
            },
            function (data, status, xhr) {
                // alert(data);
                button.button('reset');
                if (data['new_price']) {
                    $('#paypal-form input[name="currency_code"]').val('USD');
                    $('#paypal-form input[name="amount"]').val(data['new_price']);
                    $('#paypal-form input[name="item_number"]').val(`${data['discount_code']}-ELSASPEAK-${data['order_no']}`);
                    $('#paypal-form input[name="custom"]').val(data['signature']);
                    $("#paypal-form").submit();
                }
            }
        );
    } else {  // call api check discount already
        $('#paypal-form').submit();
    }
}

payment.initDiscount = function () {
    $("#apply-discount-message").hide();
    $("#discount-input").val("");
}

payment.getPrice = function () {
    if (payment.membership === 'one_year_credit') {
        payment.price = payment.price || 895000;
    } else if (payment.membership === 'six_months_credit') {
        payment.price = payment.price || 489000;
    } else if (payment.membership === 'three_months_credit') {
        payment.price = payment.price || 289000;
    } else if (payment.membership === 'one_month_credit') {
        payment.price = payment.price || 99000;
    } else if (payment.membership === 'two_years_credit') {
        payment.price = payment.price || 1395000;
    } else {
        payment.price = payment.price || 1995000;
    }
    var price = payment.price;
    var pay_price = payment.price;
    var discount = 0;
    if (payment.membership === 'one_year_credit' || payment.membership === 'lifetime_membership') {
        if (payment.method === 1 || payment.method === 2) {

            // console.log(payment.membership)
            pay_price = payment.price - payment.discount;
            discount = payment.discount;
        }
    }
    payment.pay_price = pay_price
    pay_price = pay_price.toLocaleString('it-IT', { style: 'currency', currency: 'VND' });
    discount = discount.toLocaleString('it-IT', { style: 'currency', currency: 'VND' });
    price = price.toLocaleString('it-IT', { style: 'currency', currency: 'VND' });
    $('#price').html(price);
    $('#total_pay').html(pay_price);
    $('#discount').html(discount);
    if (payment.method === 3) {
        price = parseFloat(DISCOUNT_FIRST.usd)
        pay_price = price;
        discount = 0;
        pay_price = pay_price.toLocaleString('it-IT', { style: 'currency', currency: 'USD' });
        discount = discount.toLocaleString('it-IT', { style: 'currency', currency: 'USD' });
        price = price.toLocaleString('it-IT', { style: 'currency', currency: 'USD' });
        $('#price').html(price);
        $('#total_pay').html(pay_price);
        $('#discount').html(discount);
    }
    var fundiin_price = payment.price;
    fundiin_price = (Math.floor((+fundiin_price)/3000)*1000).toFixed(2).replace(/\d(?=(\d{3})+\.)/g, '$&,').replace('.00', '');
    $('#fundiin-price').text(fundiin_price);
}

payment.SaveVAT = function () {
    $.ajax({
        type: "POST",
        url: '/payment/ajax-vat',
        data: {
            number: $('#vat-number').val(),
            company: $('#vat-company').val(),
            name: $('#vat-name-input').val(),
            address: $('#vat-address').val(),
            email: $('#vat-email').val(),
            crm_id: payment.orderInformation.record_id,
        },
        dataType: 'json',
        // success: function (result) {
        //     console.log(result)
        // }
    });
}

payment.Order = function () {
    if ($('#vat-checkbox').prop("checked")) {
        if (!payment.validate('vat-number')) {
            alert('Vui lòng điền Mã số thuế');
            return
        }
        if (!payment.validate('vat-company')) {
            alert('Vui lòng điền Tên doanh nghiệp');
            return
        }
        if (!payment.validate('vat-address')) {
            alert('Vui lòng điền Địa chỉ công ty');
            return
        }
        if (!payment.validateEmail('vat-email')) {
            alert('Vui lòng điền Email nhận hóa đơn');
            return
        }
        payment.SaveVAT();
    }

    if (payment.method === 1) {
        payment.payWithPayoo();
    } else if (payment.method === 2) {
        payment.payWithMomo();
    } else if (payment.method === 3) {
        payment.payWithPaypal();
    } else if (payment.method === 5) {
        if (!payment.validate('city')) {
            alert('Vui lòng điền Tỉnh / Thành Phố');
            return
        }
        if (!payment.validate('district')) {
            alert('Vui lòng điền Quận / Huyện');
            return
        }
        if (!payment.validate('ward')) {
            alert('Vui lòng điền Phường / Xã');
            return
        }
        if (!payment.validate('Street')) {
            alert('Vui lòng điền Địa chỉ chi tiết');
            return
        }
        $('#leadsForm').submit();
    } else if (payment.method === 6) {
        payment.payWithQRCode();
    } else if (payment.method === 7) {
        payment.payWithFundiin();
    } else {
        var alert_text = 'Cám ơn quý học viên đã tin dùng ELSA Speak!\n' +
            'Sau khi chuyển khoản thành công mã kích hoạt thường sẽ được gửi đến quý học viên trong 24h kể từ lúc chuyển khoản (không bao gồm cuối tuần và các ngày lễ) qua email và tin nhắn.\n' +
            'Hotline: 0904 065 063 (9:00 - 18:00 từ Thứ 2 - Thứ 6) \n' +
            'Email: support@elsanow.io';
        swal({
            title: "Cám ơn quý học viên đã tin dùng ELSA Speak!",
            text: alert_text,
            icon: "success"
        });
    }
}

payment.validate = function (field) {
    if ($('#' + field).val() <= 0) {
        return false
    }
    return true;
}

payment.validateEmail = function (field) {
    var reg = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,24}))$/
	return ($('#' + field).val() == "") ? "" : (reg.test($('#' + field).val())) ? true : false;
}

payment.showBank = function (bank) {
    if (bank === 'ACB') {
        $('#acb-info').show();
        $('#vcb-info').hide();
    } else {
        $('#vcb-info').show();
        $('#acb-info').hide();
    }
}

payment.payWithQRCode = function () {
    payment.orderInformation['voucher'] = $('#discount-input').val();
    // payment.orderInformation['price'] = payment.price
    $.ajax({
        type: "GET",
        url: '/payment/get-qr-code',
        data: payment.orderInformation,
        dataType: 'json',
        success: function (result) {
            if (result.is_error === false) {
                var alert_text = 'Vui lòng đợi trong giây lát...';

                var linkQR = ""
                var obj_need = {}
                try {
                    for (var qr of result.response.MultiQRCodeLink) {
                        if (qr.AppSupportModels[0].AppCode === payment.qr_method) {
                            obj_need = qr
                        }
                    }
                    var linkQR = !obj_need ? result.response.QRCodeLink : obj_need.QRCodeLink
                } catch (e) {
                    var alert_text = 'Cám ơn quý học viên đã tin dùng ELSA Speak!\n' +
                        'Thanh toán QR hiện đang có vấn đề. Vui lòng thử lại sau hoặc liên hệ.\n' +
                        'Hotline: 0904 065 063 (9:00 - 18:00 từ Thứ 2 - Thứ 6) \n' +
                        'Email: support@elsanow.io';
                    swal({
                        title: 'Cám ơn quý học viên đã tin dùng ELSA Speak!',
                        text: alert_text,
                        icon: "error"
                    });
                }
                //TODO lay name APP
                var nameAPP = payment.qr_method == 'PAYOO' ? 'Internet Banking' : obj_need.AppSupportModels[0].ApplicationName
                swal({
                    title: `Quét mã QR dưới đây bằng ứng dụng ${nameAPP} để thanh toán!`,
                    text: alert_text,
                    icon: "success"
                });

                $('.swal-text').html(
                    '<center><img style="width:250px;height:250px"src = "' + linkQR + '"></img></center><br> \n' +
                    '<div style="text-align:center"><span>Lưu ý: Mã QR này sẽ hết hạn sau 10 phút kể từ lúc tạo</span><br> \n' +
                    '<span>Số hoá đơn: ' + payment.orderInformation.record_id + '</span></div>')
            } else {
                var alert_text = 'Cám ơn quý học viên đã tin dùng ELSA Speak!\n' +
                    'Thanh toán QR hiện đang có vấn đề. Vui lòng thử lại sau hoặc liên hệ.\n' +
                    'Hotline: 0904 065 063 (9:00 - 18:00 từ Thứ 2 - Thứ 6) \n' +
                    'Email: support@elsanow.io';
                swal({
                    title: 'Cám ơn quý học viên đã tin dùng ELSA Speak!',
                    text: alert_text,
                    icon: "error"
                });
            }
        }
    });
}

payment.payWithFundiin = function () {
    // var data = payment.orderInformation;
    // data.price = payment.price;
    // data.method = 'fundiin';
    // data.type = 'LEAD';
    var data = {
        'voucher': $('#discount-input').val(),
        'currency': 'vnd',
        'discount_code': payment.orderInformation.discount_code,
        'lead_source': payment.orderInformation.lead_source,
        'membership': payment.orderInformation.membership,
        'price': payment.price,
        'method': 'fundiin',
        'email': payment.orderInformation.email,
        'phone': payment.orderInformation.phone,
        'crm_id': payment.orderInformation.record_id,
        'name': payment.orderInformation.name,
        'type': payment.orderInformation.type,
    }
    $.post(
        '/payment/check-discount-fundiin',
        data,
        function (data, status, xhr) {
            if (data.fundiin_success) window.location.href = '/payment/new-payment/thank-you/fundiin?o=' + data.fundiin_message;
            else {
                var errorCode = -1;
                try {
                    errorCode = JSON.parse(data.fundiin_message).code
                } catch (error) {

                }
                if (errorCode == -1005) {
                    alert('Không gửi được tin nhắn đến bạn, hãy kiểm tra lại điện thoại của bạn có đang hoạt động');
                } else if (errorCode == -1068) {
                    alert('Số điện thoại chưa được hỗ trợ');
                } else {
                    alert(`Giao dịch thiết lập thất bại, hãy thử lại sau hoặc liên hệ chúng tôi để được hỗ trợ, xin lỗi bạn về sự bất tiện này. [Mã lỗi: ${errorCode}]`);
                }
            }
            // TODO: Allow buy multiple time???
        }
    );
}

$(document).on('change', ".change-payment__label input[type=radio]", function () {
    payment.qr_method = $(".change-payment__label input[type='radio']:checked").val()
    $('#paynow').prop("disabled", false);
    $('#btn_buy_now_mobile').prop('disabled', false);
    $('h5.text_bank').removeClass('checked');
    $(this).parents('.change-payment-template__bank-control').find('h5.text_bank').addClass('checked');
})
