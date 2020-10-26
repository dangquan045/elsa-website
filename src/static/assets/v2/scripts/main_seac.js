var seac_membership = "";
var showModal = function(){
    var e=$(this).data("type");
    if (!e) {
        e = $(this).attr('data-type');
    }
    paypal(e);
    try {
        seac_membership = e;
        if (!seac_membership) {
            seac_membership = 'lifetime_membership';
        }
    } catch (error) {
        var seac_membership = e;
        if (!seac_membership) {
            seac_membership = 'lifetime_membership';
        }
    }
    var t=$("#js-elsa-plan");
    t.find(".item.active").removeClass("active"),
    $(".item").filter('[data-type="'+e+'"]').addClass("active")
    // $("#js-elsa-upgrade").modal("show")
    $("#js-elsa-information").modal("show")
}
$(".select-plan").on("click",showModal);

var payment_seac = {}
payment_seac.information = {
    name: '',
    email: '',
    phone: '',
    membership: '',
	discount_code: DISCOUNT_CODE,
	lead_source: LEAD_SOURCE || DISCOUNT_CODE,
    search: window.location.search,
    language_current: prices.lang.toUpperCase(),
    currency: prices.currency.toUpperCase()
}

payment_seac.isPhoneValid = function () {
	var flag = false;
	var phone = payment_seac.information.phone;
	// phone = phone.replace('(+84)', '0');
	// phone = phone.replace('+84', '0');
	// phone = phone.replace('0084', '0');
	phone = phone.replace(/ /g, '');
	if (phone != '') {
		if (phone.length == 10) {
			if (phone.match(/^\d{10}/)) {
				flag = true;
			}
		} else if (phone.length == 11) {
			if (phone.match(/^\d{11}/)) {
				flag = true;
			}
		}
	}
	return flag;
}
payment_seac.isEmailValid = function () {
	var reg = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,24}))$/
	return (payment_seac.information.email == "") ? "" : (reg.test(payment_seac.information.email)) ? true : false;
}
function getDataForm() {
    payment_seac.information.name = $('#name_infor').val()
    payment_seac.information.email = $('#email_infor').val()
    payment_seac.information.phone = $('#phone_infor').val()
}
function loading (value) {
    if (value) {
        $('.modal-infor').css('opacity', '0.3')
        $('#loading').show()
    } else {
        $('.modal-infor').css('opacity', '1')
        $('#loading').hide()
    }
    
}
$('#btn-continute').on('click', function() {
    payment_seac.information.membership = seac_membership
    var msg_error = ''
    getDataForm()
    let err_html_messages = {
        'empty_name': '<p>- กรุณาใส่ชื่อ</p>',
        'max_name': '<p>- กรุณาใส่ชื่อที่สั้นกว่า 80 ตัวอักษร</p>',
        "wrong_phone_format": '<p>- โปรดป้อนรูปแบบหมายเลขโทรศัพท์ที่ถูกต้อง</p>',
        'wrong_email_format': '<p>- โปรดป้อนรูปแบบอีเมลที่ถูกต้อง</p>'
    };
    if (!payment_seac.isPhoneValid()) {
        msg_error += err_html_messages['wrong_phone_format']
    }
    if (!payment_seac.information.name) {
        msg_error += err_html_messages['empty_name']
    }
    if(payment_seac.information.name.length > 80) {
        msg_error += err_html_messages['max_name']
    }
    if (!payment_seac.isEmailValid()) {
        msg_error += err_html_messages['wrong_email_format']
    }
    if (msg_error) {
        var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
        $('#msg-err').html(html_error);
        return
    }
    $('#msg-err').html('');
    loading(true)
    $.ajax({
        type: "POST",
        url: '/payment/ajax-global-lead',
        data: payment_seac.information,
        dataType: 'json',
        success: function (result) {
            if (result.record_id) {
                loading(false)
                $("#js-elsa-information").modal("hide")
                $('#crm_id').val(result.record_id);
                $("#js-elsa-upgrade").modal("show")
            }else{
                loading(false)
                var html_error = '<div class="alert alert-danger">' +
                        'Register Unsuccessful' +
                        '</div>';
                    $('#msg-err').html(html_error);
            }
        }
    });
})
