function logError(msg, jsonContext = null) {
    if (typeof window.sentryLogMessage === 'function') {
        window.sentryLogMessage(msg, jsonContext)
    }
}

function isIOS() {
    const userAgent = navigator.userAgent;
    if(/iPad|iPhone|iPod/i.test(userAgent)){
        return true;
    }
    return false;
}

$(document).ready(function () {
    //Select QR code
    $('#select-qr').on('click', function () {
        if (payment.qr_method === '') {  // not chose qr method
            $('#paynow').prop('disabled', true);
            $('#btn_buy_now_mobile').prop('disabled', true);
        }
    })
    $(document).on('change', ".change-payment__label input[type=radio]", function () {
        payment.qr_method = $(".change-payment__label input[type='radio']:checked").val()
        $('#paynow').prop("disabled", false);
        $('#btn_buy_now_mobile').prop('disabled', false);
        $('h5.text_bank').removeClass('checked');
        $(this).parents('.change-payment-template__bank-control').find('h5.text_bank').addClass('checked');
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
        if (payment.method != 6) {  // not QR code
            $('#paynow').prop('disabled', false);
            $('#btn_buy_now_mobile').prop('disabled', false);
        }

    });
    payment.getPrice();
    $('#vat-checkbox').on('change', function () {
        $('#collapseVat input, #collapseVat textarea').prop('disabled', !$('#vat-checkbox').prop('checked'));
    })

    if ($('.js-sms-link').length && isIOS()) {
        var smsLink = $('.js-sms-link').attr('href');
        var newSMSLink = smsLink.replace('?', '&');
        $('.js-sms-link').attr('href', newSMSLink);
    }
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
payment.qr_method = '';
payment.shopeeQR = {}
payment.shopee = {}
payment.linkQR = "";
payment.obj_need = {};
payment.checkShopeeQRInterval = null;
payment.wait = 1000;
payment.button = $('#paynow');

function payLoading() {
    payment.button.button('loading');
}

function payStopLoading() {
    payment.button.button('reset');
}

$(document).bind("ajaxSend", function () {
    payLoading();
}).bind("ajaxComplete", function () {
    payStopLoading();
});
// TODO: throw error and push notification to admin if not payment.price
payment.pay_price = payment.price;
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
    momo_url: '',
    currency: 'vnd',
    price: payment.price,
    site_code: typeof site_code !== 'undefined' ? site_code : '',
    session_token: localStorage.getItem('session_token'),
    user_id: typeof user_id !== 'undefined' ? user_id : '',
}
if (DISCOUNT_FIRST.combo_id) payment.orderInformation['combo'] = DISCOUNT_FIRST.combo_id;
payment.payWithMomo = function () {
    if (payment.orderInformation.momo_url) {
        location.href = payment.orderInformation.momo_url;
    } else {
        // add voucher to check discount
        addVoucherToOrder();
        $.ajax({
            type: "GET",
            url: '/payment/get-momo-url-discount',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                location.href = result.pay_url;
            }
        });
    }
}

payment.payWithMomoPostPaid = function () {
    if (payment.orderInformation.postpaid_momo_url) {
        location.href = payment.orderInformation.postpaid_momo_url;
    } else {
        // add voucher to check discount
        addVoucherToOrder();
        $.ajax({
            type: "GET",
            url: '/payment/check-discount-postpaid-momo',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                if (result.postpaid_momo_url) {
                    location.href = result.postpaid_momo_url;
                }
                else {
                    showError()
                }
            },
            error: function (jqXhr, textStatus, errorMessage) { // error callback
                logError('postpaid momo error', {error: errorMessage});
                showError()
            }
        })


    }
}


payment.payWithPayoo = function () {
    if ($('form#frmPayByPayoo input[name=OrdersForPayoo]').val()) {
        $('#frmPayByPayoo').submit();
    } else {
        // add voucher to check discount
        addVoucherToOrder();
        $.ajax({
            type: "GET",
            url: '/payment/get-payoo-discount',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                if(result?.order_for_payoo && result?.payoo_checksum) {
                    $('form#frmPayByPayoo input[name=OrdersForPayoo]').val(result.order_for_payoo);
                    $('form#frmPayByPayoo input[name=CheckSum]').val(result.payoo_checksum);
                    $('#frmPayByPayoo').submit();
                } else {
                    alert('Thông tin đơn hàng không hợp lệ.');
                }
            }
        });
    }
}

payment.payWithPaypal = function () {
    // $('#paypal-form').submit();
    var new_price = $('#paypal-form input[name="amount"]').val();
    var order_no = $('#paypal-form input[name="item_number"]').val();
    var signature = $('#paypal-form input[name="custom"]').val();
    var membership = DISCOUNT_FIRST.membership;
    var price = parseFloat(DISCOUNT_FIRST.usd);
    payLoading();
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
                payStopLoading();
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
    // $("#discount-input").val("");  // avoid user change method but forget to input discount code again
}

payment.getPrice = function () {
    var price = payment.price;
    var pay_price = payment.price;
    var discount = 0;
    var unused_money = $('#unused-money').val() ? parseInt($('#unused-money').val()) : 0;


    payment.pay_price = pay_price - unused_money;
    pay_price = payment.pay_price.toLocaleString('it-IT', {style: 'currency', currency: 'VND'});
    discount = discount.toLocaleString('it-IT', {style: 'currency', currency: 'VND'});
    price = price.toLocaleString('it-IT', {style: 'currency', currency: 'VND'});
    $('#price').html(price);
    $('#total_pay').html(pay_price);
    $('#discount').html(discount);
    if (payment.method === 3) {  // paypal
        price = parseFloat(DISCOUNT_FIRST.usd)  // does not support VND
        pay_price = price;
        discount = 0;
        pay_price = pay_price.toLocaleString('it-IT', {style: 'currency', currency: 'USD'});
        discount = discount.toLocaleString('it-IT', {style: 'currency', currency: 'USD'});
        price = price.toLocaleString('it-IT', {style: 'currency', currency: 'USD'});
        $('#price').html(price);
        $('#total_pay').html(pay_price);
        $('#discount').html(discount);
    }
    var fundiin_price = payment.price;
    fundiin_price = (Math.floor((+fundiin_price) / 2000) * 1000).toFixed(2).replace(/\d(?=(\d{3})+\.)/g, '$&,').replace('.00', '');
    $('#fundiin-price').text(fundiin_price);
    if ($('#sms-viettel-price').length) {
        $('#sms-viettel-price').text(payment.price.toLocaleString(('it-IT')));
    }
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
    if (window.ttq) {
        ttq.track('InitiateCheckout', {
            value: payment.orderInformation['voucher_apply_price'] || payment.pay_price,
            currency: 'VND'
        })
    }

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
        if (!$('#cod_price').val()) $('#cod_price').val(payment.price);
        $('#leadsForm').submit();
    } else if (payment.method === 6) {
        payment.payWithQRCode();
    } else if (payment.method === 7) {
        payment.payWithFundiin();
    } else if (payment.method === 8) {
        payment.payWithShopeeQRCode();
    } else if (payment.method === 9) {
        payment.payWithShopeeMobile();
    } else if (payment.method === 10) {
        payment.payWithMomoPostPaid();
    } else if (payment.method === 11) {
        payment.handleSMSViettel();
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

var decodeBase64 = function (f) {
    var g = {}, b = 65, d = 0, a, c = 0, h, e = "", k = String.fromCharCode, l = f.length;
    for (a = ""; 91 > b;) a += k(b++);
    a += a.toLowerCase() + "0123456789+/";
    for (b = 0; 64 > b; b++) g[a.charAt(b)] = b;
    for (a = 0; a < l; a++) for (b = g[f.charAt(a)], d = (d << 6) + b, c += 6; 8 <= c;) ((h = d >>> (c -= 8) & 255) || a < l - 2) && (e += k(h));
    return e
};
payment.checkShopeeQR = function (order_no, amount) {
    $.ajax({
        type: "GET",
        url: '/api/shopee-payment-status',
        global: false,
        data: {
            order_no: order_no,
            method: 'qr',
            amount: amount
        },
        dataType: 'json',
        success: function (result) {
            if (result.transaction && result.transaction.status == 3 && payment.shopeeQR.q) {
                payment.wait = 1000;
                if (payment.checkShopeeQRInterval) clearInterval(payment.checkShopeeQRInterval);
                showRedirectMessage();
                location.href = `/payment/thank-you/shopee?${decodeBase64(payment.shopeeQR.q)}`
            }
        }
    });
}

payment.payWithQRCode = function () {
    if(!payment.qr_method) {
        return alert("Vui lòng chọn ngân hàng.");
    }

    if (payment.linkQR) {
        showPayooQR();
    } else {
        addVoucherToOrder()
        $.ajax({
            type: "GET",
            url: '/payment/get-qr-code',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                payment.handleQRCode(result, true);
            }
        });
    }
}

function showPayooQR() {
    var alert_text = 'Vui lòng đợi trong giây lát...';
    var nameAPP = payment.qr_method == 'PAYOO' ? 'Internet Banking' : payment.obj_need.AppSupportModels[0].ApplicationName
    swal({
        title: `Quét mã QR dưới đây bằng ứng dụng ${nameAPP} để thanh toán!`,
        text: alert_text,
        icon: "success"
    });
    $('.swal-text').html(
        '<center><img style="width:250px;height:250px"src = "' + payment.linkQR + '"></img></center><br> \n' +
        '<div style="text-align:center"><span>Lưu ý: Mã QR này sẽ hết hạn sau 10 phút kể từ lúc tạo</span><br> \n' +
        '<span>Số hoá đơn: ' + payment.orderInformation.record_id + '</span></div>')
}

payment.handleQRCode = function (result, show_qr = false) {
    if (result.is_error === false) {
        var alert_text = 'Vui lòng đợi trong giây lát...';

        payment.linkQR = ""
        payment.obj_need = {}
        try {
            for (var qr of result.response.MultiQRCodeLink) {
                if (qr.AppSupportModels[0].AppCode === payment.qr_method) {
                    payment.obj_need = qr
                }
            }
            payment.linkQR = Object.keys(payment.obj_need).length === 0 ? result.response.QRCodeLink : payment.obj_need.QRCodeLink
        } catch (e) {
            logError('Payoo QR error', result);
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

        if (show_qr) {
            showPayooQR();
        }
    } else {
        logError('Shopee QR error', result);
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

function showRedirectMessage() {
    var alert_text = 'Đang chuyển hướng ...';
    swal({
        title: 'Cám ơn quý học viên đã tin dùng ELSA Speak!',
        text: alert_text,
        icon: "success"
    });
}

function showError() {
    var alert_text = 'Cám ơn quý học viên đã tin dùng ELSA Speak!\n' +
        'Thanh toán này hiện đang có vấn đề. Vui lòng thử lại sau hoặc liên hệ.\n' +
        'Hotline: 0904 065 063 (9:00 - 18:00 từ Thứ 2 - Thứ 6) \n' +
        'Email: support@elsanow.io';
    swal({
        title: 'Cám ơn quý học viên đã tin dùng ELSA Speak!',
        text: alert_text,
        icon: "error"
    });
}

function showShopeeQR() {
    var alert_text = 'Vui lòng đợi trong giây lát...';
    var nameAPP = 'ShopeePay'
    swal({
        title: `Quét mã QR dưới đây bằng ứng dụng ${nameAPP} để thanh toán!`,
        text: alert_text,
        icon: "success"
    });
    $('.swal-text').html(
        '<center><img style="width:250px;height:250px"src = "' + payment.shopeeQR.qr_url + '"></img></center><br> \n' +
        '<div style="text-align:center"><span>Lưu ý: Mã QR này sẽ hết hạn sau 20 phút kể từ lúc tạo</span><br> \n' +
        '<span>Số hoá đơn: ' + payment.shopeeQR.request_id + '</span><br> \n' +
        '<span>Sau khi bạn thanh toán hãy đợi chúng tôi kiểm tra kết quả.</span></div>');
    payment.checkShopeeQRInterval = setInterval(function () {
        console.log(payment.wait)
        if (payment.wait % 9000 === 0) {
            payment.checkShopeeQR(payment.shopeeQR.request_id, payment.shopeeQR.amount);
        }
        payment.wait += 1000;
    }, 1000);
}

payment.payWithShopeeQRCode = function () {
    if (payment.shopeeQR && payment.shopeeQR.qr_url) {
        showShopeeQR()
    } else {
        payment.wait = 1000;
        if (payment.checkShopeeQRInterval) clearInterval(payment.checkShopeeQRInterval);
        // add voucher to check discount
        addVoucherToOrder();
        $.ajax({
            type: "GET",
            url: '/payment/get-shopee-qr-code',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                payment.handleShopeeQRCode(result, true);
            }
        }).fail(function (xhr, status, error) {
            console.log(error);
            logError('Shopee qr error', {error: error});
            showError()
        });
    }
}

payment.payWithShopeeMobile = function () {
    if (payment.shopee && payment.shopee['redirect_url_http']) {
        window.open(payment.shopee['redirect_url_http']);
    } else {
        // add voucher to check discount
        addVoucherToOrder();
        $.ajax({
            type: "GET",
            url: '/payment/get-shopee-code',
            data: payment.orderInformation,
            dataType: 'json',
            success: function (result) {
                payment.handleShopeeCode(result);
            }
        }).fail(function (xhr, status, error) {
            console.log(error);
            logError('Shopee mobile error', {error: error});
            showError()
        });
    }
}

payment.handleShopeeCode = function (result) {
    if (result.is_error === false && result.response && result.response.redirect_url_http) {
        payment.shopee = result.response;
        window.open(payment.shopee['redirect_url_http']);
    } else {
        console.log(result);
        logError('Shopee mobile error', result);
        showError()
    }
}

payment.handleShopeeQRCode = function (result, show_qr = false) {
    if (result.is_error === false) {
        payment.shopeeQR = result.response
        payment.shopeeQR.amount = result.amount
        payment.shopeeQR.q = result.q
        if (show_qr) {
            showShopeeQR();
        }
    } else {
        console.log(result);
        logError('Shopee QR error', result);
        showError()
    }
}

payment.payWithFundiin = function () {
    addVoucherToOrder();
    $.post(
        '/payment/check-discount-fundiin',
        payment.orderInformation,
        function (data, status, xhr) {
            if (data.fundiin_success) window.location.href = `/payment/new-payment/thank-you/fundiin?o=${data.fundiin_message}&amount=${payment.price}&currency=vnd`;
            else {
                var errorCode = -1;
                try {
                    errorCode = JSON.parse(data.fundiin_message).code
                } catch (error) {
                    logError('funddin parse error', {'message': data.fundiin_message})
                }
                if (errorCode == -1005) {
                    alert('Không gửi được tin nhắn đến bạn, hãy kiểm tra lại điện thoại của bạn có đang hoạt động');
                } else if (errorCode == -1068) {
                    alert('Số điện thoại chưa được hỗ trợ');
                } else {
                    alert(`Giao dịch thiết lập thất bại, hãy thử lại sau hoặc liên hệ chúng tôi để được hỗ trợ, xin lỗi bạn về sự bất tiện này. [Mã lỗi: ${errorCode}]`);
                    logError('funddin error', {'message': data.fundiin_message})
                }
            }
            // TODO: Allow buy multiple time???
        }
    );
}

payment.handleSMSViettel = function () {
    $('#sms-viettel').modal('show');
};

function addVoucherToOrder() {
    // add voucher to check discount
    payment.orderInformation['voucher'] = $('#discount-input').val() || '';
    payment.orderInformation['external_provider'] = $('#external-provider').val() || '';
    const vouchersArray = $('#external-input').length ? $('#external-input').val().split(",") : [''];
    const vouchersArrayTrimed = vouchersArray.map(item => item.trim());
    const uniqueVouchers = vouchersArrayTrimed.filter((voucher, index, self) => {
        return self.indexOf(voucher) === index;
    });
    payment.orderInformation['external_vouchers'] = uniqueVouchers;
}