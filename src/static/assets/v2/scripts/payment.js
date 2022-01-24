jQuery(document).ready(function () {
	payment.init()
})
// version = Math.floor(Date.now() / 1000);
version = '20220107_01';
try {
    env = ENVIRON? ENVIRON : 'PROD';
} catch (e) {
    env = 'PROD'
}
var STATIC_LINK = '/';
if (env == 'DEV') {
	STATIC_LINK = '/static/';
}


//TODO get query param:
var urlSite = window.location.href
var newTempUrlSite = new URL(urlSite)

function getParamURL(param) {
	if (urlSite.includes(param)) {
		return newTempUrlSite.searchParams.get(param)
	} else {
		return '';
	}
}
//TODO list membership need show: one_month_credit,three_months_credit,six_months_credit,one_year_credit,lifetime_membership
//Default: one_year_credit,lifetime_membership
var membership = getParamURL('membership') ? getParamURL('membership') : '';
try {
	// _membership: 'one_year_credit,lifetime_membership' to split to list of available memberships
	membership = membership? membership: _membership;
} catch (error) {
	console.log('Missing _membership variable, using default')
}
//TODO method payment: True is allowed, False is not allowed
var method = {
	cod: getParamURL('cod') ? JSON.parse(getParamURL('cod')) : true,
	payoo: getParamURL('payoo') ? JSON.parse(getParamURL('payoo')) : true,
	bank: getParamURL('bank') ? JSON.parse(getParamURL('bank')) : true,
	momo: getParamURL('momo') ? JSON.parse(getParamURL('momo')) : true,
	qr_code: getParamURL('qr_code') ? JSON.parse(getParamURL('qr_code')) : true,
	paypal: getParamURL('paypal') ? JSON.parse(getParamURL('paypal')) : true
}
//End method

var payment = {};
payment.discount_code = 'APPVI01';
payment.paypal_code = '';
payment.package = membership? membership.split(',')[0]:'lifetime_membership';
payment.online_code = 'APPVI';
payment.record_id = '';
payment.lead_source = '';
payment.web_tracking_lead_source = '';
payment.source = '';
payment.qr_method = ''
payment.information = {
	record_id: '',
	name: '',
	phone: '',
	email: '',
	membership: '',
	discount_code: '',
	lead_source: '',
	source: '',
	type: 'LEAD',
	web_tracking_lead_source: '',
};
payment.transaction_qr = ''
payment.configuration_global = {}
payment.init = function () {
	payment.discount_code = $('input[name=discount_code]').val();
	payment.paypal_code = $('input[name=paypal_code]').val();
	payment.online_code = $('input[name=online_code]').val();
	payment.lead_source = $('input[name=lead_source]').val();
	payment.web_tracking_lead_source = $('input[name=web_tracking_lead_source]').val() || payment.web_tracking_lead_source;
	payment.source = $('input[name=utm_source]').val();
	//TODO init package in page: 
	payment.showPackageNextStep(membership) // split membership to list of available memberships
	// Call API to get global configuration information
	$.ajax({
		type: "GET",
		url: '/config/get/global',
		dataType: 'json',
		success: function (result) {
			payment.configuration_global = result;
		}
	});
}
payment.step1 = function (select_package, step2 = false) {
	// console.log(select_package)
	if (select_package === 1) {
		payment.package = 'one_year_credit'
	} else if (select_package === 2){
		payment.package = 'group_membership'
	} else if (select_package === 3)  {
		payment.package = 'six_months_credit'
	} else if (select_package === 4)  {
		payment.package = 'three_months_credit'
	} else if (select_package === 5)  {
		payment.package = 'one_month_credit'
	} else if (select_package === 6)  {
		payment.package = 'two_years_credit'
	} else {
		payment.package = 'lifetime_membership'
	}
	// console.log(payment.package)
	if (payment.canNextToStep2() && !step2) {
		payment.step2()
	} else {
		popup.open('popup-step-1', '', new EJS({url: STATIC_LINK + `assets/v2/tpl/step1.ejs?v=${version}`}).render(payment.information))
	}

}
payment.backToStep1 = function () {
	popup.close('popup-step-2')
	setTimeout(function () {
		payment.step1(payment.package, true);
	}, 500);

}
payment.canNextToStep2 = function () {
	if (payment.information.name !== '' && payment.information.phone !== '' && payment.information.email !== '') {
		return true;
	}
	return false;
}

payment.getDataForm = function (id) {
	var data = {};
	$('#' + id).find('input, select, textarea').each(function () {
		if ($(this).attr('type') === 'checkbox') {
			if ($(this).is(':checked')) {
				data[$(this).attr('name')] = 1;
			} else {
				data[$(this).attr('name')] = 0;
			}
		} else if ($(this).attr('type') === 'radio') {
			if ($(this).is(':checked')) {
				data[$(this).attr('name')] = $(this).val();
			}
		} else {
			if (typeof $(this).attr('name') != 'undefined') {
				data[$(this).attr('name')] = $(this).val();
			}
		}
	});
	return data;
}
payment.isPhoneValid = function () {
	var flag = false;
	var phone = payment.information.phone;
	phone = phone.replace('(+84)', '0');
	phone = phone.replace('+84', '0');
	phone = phone.replace('0084', '0');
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
payment.isEmailValid = function () {
	var reg = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,24}))$/
	return (payment.information.email == "") ? "" : (reg.test(payment.information.email)) ? true : false;
}
payment.step2 = function () {
	var msg_error = ''
	payment.information = payment.getDataForm('step-1');
	let err_html_messages = {
		'empty_name': '<p>- Vui lòng nhập tên</p>',
		'max_name': '<p>- Vui lòng nhập tên ngắn hơn 80 kí tự</p>',
		"wrong_phone_format": '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>',
		'wrong_email_format': '<p>- Vui lòng nhập đúng định dạng email</p>'
	};
	if (!payment.isPhoneValid()) {
		msg_error += err_html_messages['wrong_phone_format']
	}
	if (!payment.information.name) {
		msg_error += err_html_messages['empty_name']
	}
	if(payment.information.name.length > 80) {
		msg_error += err_html_messages['max_name']
	}
	if (!payment.isEmailValid()) {
		msg_error += err_html_messages['wrong_email_format']
	}
	if (msg_error) {
		var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
		$('#msg-err').html(html_error);
		return
	}
	$('#msg-err').html('');

	payment.information.lead_source = payment.lead_source
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.source = payment.source

	payment.information.web_tracking_lead_source = payment.web_tracking_lead_source

	var data = {
		paypal_code: payment.paypal_code,
		discount_code: payment.discount_code,
		paypal_package: payment.package,
		env: env,
		configuration_global: payment.configuration_global
	}
	let step2Template = `assets/v2/tpl/step2.ejs?v=${version}`;

	if (payment.discount_code === "APPVI03") {
		step2Template = `assets/v2/tpl/step2-group.ejs?v=${version}`
	}

	$.ajax({
		type: "POST",
		url: '/payment/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			if (result.validate_status == false){
				for (let key in result.message) {
					msg_error += err_html_messages[result.message[key]];
				}
				var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
				$('#msg-err').html(html_error);
			} else {
				popup.close('popup-step-1')
				loading.hide()
				setTimeout(function () {
					popup.open('popup-step-2', '', new EJS({url: STATIC_LINK + step2Template}).render(data));
					payment.changePlan(payment.package)
					//TODO show package next step
					payment.showPackageNextStep(membership)
					//TODO init plan
					payment.initPackage = payment.package
					//TODO toogle method
					payment.toogleMethod(method)
				}, 500);
				payment.record_id = result.record_id
			}
		}
	});

}

payment.tooglePackage = function (list_plan) {
	for (let plan of list_plan) {
		$(`#${plan}`).show()
		$(`.package_${plan}`).show()
	}
}
payment.showPackageNextStep = function (list_plan) {
	if (list_plan) {
		// split membership to list of available memberships
		let tempPlan = list_plan.split(',')
		payment.tooglePackage(tempPlan)	
	} else {
		let tempPlan = ['one_year_credit','lifetime_membership']
		payment.tooglePackage(tempPlan)
	}
}

payment.changeMethod = function (plan) {
	let initPackage = payment.initPackage
	let tempMethod = {...method}
	if (plan !== initPackage) {
		tempMethod.bank = true
		tempMethod.cod = true
		tempMethod.payoo = true
		tempMethod.paypal = true
		tempMethod.momo = true
		tempMethod.qr_code = true
	} else {
		tempMethod.bank = method.bank
		tempMethod.cod = method.cod
		tempMethod.payoo = method.payoo
		tempMethod.paypal = method.paypal
		tempMethod.momo = method.momo
		tempMethod.qr_code = method.qr_code
	}
	if (payment.package === 'one_month_credit') {
		tempMethod.cod = false
	}
	payment.toogleMethod(tempMethod)
}

payment.toogleMethod = function(method) {
	let inactiveMethod = []
	for (let o in method) {
		$(`#method_${o}`).show()
		if (method.hasOwnProperty(o)) {
			if (method[o] === false) {
				inactiveMethod.push(o)
			}
		}
	}
	
	for (let u of inactiveMethod) {
		$(`#method_${u}`).hide()
	}
}

payment.changePlan = function (plan) {
	$('#js-elsa-plan').find('.item.active').removeClass('active');
	$('div[data-type=' + plan + ']').addClass('active');
	$('#paypal-form input[name="os0"]').val(plan);
	// $('#paypal-form input[name="item_name"]').val(plan);
	payment.package = plan;
	payment.changeMethod(plan);
	paypal(plan)
}

payment.submitPaypal = function () {
	if (!payment.validateVAT()) return;

	if (payment.paypal_code) {
		console.log("submit payapl called");
		$('#paypal-form').submit();
	} else {
		check_paypal(true, $( this ));
	}
	
}

payment.bankCopy = function (text) {
	const tempInput = document.createElement('input');
	tempInput.style = 'position: absolute; left: -1000px; top: -1000px; z-index:99999';
	tempInput.value = text;
	document.getElementById('js-elsa-upgrade').appendChild(tempInput);
	tempInput.select();
	document.execCommand('copy');
	document.getElementById('js-elsa-upgrade').removeChild(tempInput);
}

payment.step3 = function () {
	if (!payment.validateVAT()) return;

	popup.close('popup-step-2')
	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	payment.information.web_tracking_lead_source = payment.web_tracking_lead_source
	// if (payment.record_id) {
	// 	setTimeout(function () {
	// 		popup.open('popup-step-3', '', new EJS({url: STATIC_LINK + `assets/v2/tpl/step3.ejs?v=${version}`}).render());
	// 	}, 500);
	// } else {
		
	// }
	$.ajax({
		type: "POST",
		url: '/payment/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			loading.hide()
			setTimeout(function () {
				popup.open('popup-step-3', '', new EJS({url: STATIC_LINK + `assets/v2/tpl/step3.ejs?v=${version}`}).render());
			}, 500);
			payment.record_id = result.record_id
		}
	});
}

payment.finish = function () {
	var formAddress = payment.getDataForm('step-3');
	var address = 'Note: ' + formAddress['note'] + '. Address:' + formAddress['address'] + ',' + formAddress['ward'] + ',' + formAddress['district'] + ',' + formAddress['city'];
	window.location = `/payment?record_id=${payment.record_id}&Email=${payment.information.email}&Last+Name=${payment.information.name}&Phone=${payment.information.phone}&Street=${address}&amt=${payment.price?payment.price:0}`
}
payment.payWithMomo = function () {
	if (!payment.validateVAT()) return;

	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	payment.information.web_tracking_lead_source = payment.web_tracking_lead_source
	$.ajax({
		type: "POST",
		url: '/payment/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			payment.record_id = result.record_id
			var orderInformation = {
				record_id: result.record_id,
				email: payment.information.email,
				name: payment.information.name,
				phone: payment.information.phone,
				discount_code: payment.discount_code,
				type: 'LEAD',
				membership: payment.package,
				lead_source: payment.lead_source,
				web_tracking_lead_source: payment.web_tracking_lead_source,
			}
			payment.getMomoUrl(orderInformation);
		}
	});


}

payment.payWithPayoo = function () {
	if(!payment.validateVAT()) return
	
 	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	payment.information.web_tracking_lead_source = payment.web_tracking_lead_source
	$.ajax({
		type: "POST",
		url: '/payment/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			loading.hide()
			payment.record_id = result.record_id
			var orderInformation = {
				record_id: result.record_id,
				email: payment.information.email,
				name: payment.information.name,
				phone: payment.information.phone,
				discount_code: payment.discount_code,
				type: 'LEAD',
				membership: payment.package,
				lead_source: payment.lead_source,
				web_tracking_lead_source: payment.web_tracking_lead_source,
			}
			payment.getPayooForm(orderInformation);
		}
	});


}
payment.getMomoUrl = function (orderInformation) {
	$.ajax({
		type: "GET",
		url: '/payment/get-momo-url',
		data: orderInformation,
		dataType: 'json',
		success: function (result) {
			location.href = result.pay_url;
		}
	});
}
payment.getPayooForm = function (orderInformation) {
	$.ajax({
		type: "GET",
		url: '/payment/get-payoo-form',
		data: orderInformation,
		dataType: 'json',
		success: function (result) {
			$('input[name=OrdersForPayoo]').val(result.order_for_payoo);
			$('input[name=CheckSum]').val(result.payoo_checksum);
			$('#frmPayByPayoo').submit();
		}
	});
}

//TODO: add more action have promotion code in template
payment.haveCode = function () {
	loading.show()
	$('#frmHaveCode > input[name=membership]').val(payment.package);
	$('#frmHaveCode > input[name=name]').val(payment.information.name);
	$('#frmHaveCode > input[name=email]').val(payment.information.email);
	$('#frmHaveCode > input[name=phone]').val(payment.information.phone);
	$('#frmHaveCode > input[name=record_id]').val(payment.record_id);
	$('#frmHaveCode > input[name=lead_source]').val(payment.lead_source);
	$('#frmHaveCode > input[name=discount_code]').val(payment.discount_code);
	$('#frmHaveCode').submit();
}

payment.payWithQRCode = function () {
	if (!payment.validateVAT()) return;

	popup.close('popup-step-2')
	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source
	payment.information.record_id = payment.record_id

    $.ajax({
        type: "GET",
        url: '/payment/get-qr-code',
        data: payment.information,
        dataType: 'json',
        success: function (result) {
			loading.hide()
			setTimeout(function () {
				popup.open('popup-qr-code', '', new EJS({url: STATIC_LINK + `assets/v2/tpl/qr-code.ejs?v=${version}`}).render());
			}, 500);
			console.log('qr-code=', result)
            if (result.is_error === false) {
				var alert_text = 'Vui lòng đợi trong giây lát...';
				payment.transaction_qr = alert_text
                
                var linkQR = ""
                var obj_need = {}
                try {
                    for (var qr of result.response.MultiQRCodeLink) {
                        if (qr.AppSupportModels[0].AppCode === payment.qr_method) {
                            obj_need = qr
                        }
                    }
                    var linkQR = !obj_need ? result.response.QRCodeLink : obj_need.QRCodeLink
                } catch(e) {
                    var alert_text = '<p>Cám ơn quý học viên đã tin dùng ELSA Speak!</p>' +
					'<p><b>Thanh toán QR hiện đang gặp vấn đề.</b></p>' +
					'<p>Vui lòng thử lại sau hoặc liên hệ.</p>' +
                    '<p>Hotline: 0904 065 063 <i style="font-size="16px">(9:00 - 18:00 từ Thứ 2 - Thứ 6)</i></p>' +
                    '<p>Email: support@elsanow.io</p>';
					payment.transaction_qr = alert_text
                }
                //TODO lay name APP
				var nameAPP =  payment.qr_method == 'PAYOO' ? 'Internet Banking' : obj_need.AppSupportModels[0].ApplicationName
				if (linkQR !== '') {
					var alert_text = '<p style="font-size: 23px"><b>Quét mã QR dưới đây bằng ứng dụng ' +nameAPP+ ' để thanh toán!</b></p>\n' +
					'<center><img style="width:250px;height:250px"src = "'+linkQR+'"></img></center><br> \n' + 
                    '<div style="text-align:center"><span>Lưu ý: Mã QR này sẽ hết hạn sau 10 phút kể từ lúc tạo</span><br> \n' +
					'<span>Số hoá đơn: '+payment.record_id+'</span></div>'
					payment.transaction_qr = alert_text
				}

            } else {
                var alert_text = '<p>Cám ơn quý học viên đã tin dùng ELSA Speak!</p>' +
					'<p><b>Thanh toán QR hiện đang gặp vấn đề.</b></p>' +
					'<p>Vui lòng thử lại sau hoặc liên hệ.</p>' +
                    '<p>Hotline: 0904 065 063 <i style="font-size="16px">(9:00 - 18:00 từ Thứ 2 - Thứ 6)</i></p>' +
                    '<p>Email: support@elsanow.io</p>';
				payment.transaction_qr = alert_text
            }
        }
    });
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

payment.validateVAT = function () {
	if ($('#vat-checkbox').prop("checked")) {
		let msg_error = ''
		const err_html_messages = {
			'wrong_number': '<p>- Vui lòng điền Mã số thuế</p>',
			'wrong_company': '<p>- Vui lòng điền Tên doanh nghiệp</p>',
			"wrong_address": '<p>- Vui lòng điền Địa chỉ công ty</p>',
			'wrong_email': '<p>- Vui lòng nhập đúng định dạng Email nhận hóa đơn</p>'
		};
		if (!payment.validate('vat-number')) {
			msg_error += err_html_messages['wrong_number']
		}
		if (!payment.validate('vat-company')) {
			msg_error += err_html_messages['wrong_company']
		}
		if (!payment.validate('vat-address')) {
			msg_error += err_html_messages['wrong_address']
		}
		if (!payment.validateEmail('vat-email')) {
			msg_error += err_html_messages['wrong_email']
		}
		if (msg_error) {
			const html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
			$('#msg-err-vat').html(html_error);
			document.getElementById('msg-err-vat').scrollIntoView();
			return;
		}
		$('#msg-err-vat').html('');
        payment.saveVAT();
	}
	return true;
}

payment.saveVAT = function () {
    $.ajax({
        type: "POST",
        url: '/payment/ajax-vat',
        data: {
            number: $('#vat-number').val(),
            company: $('#vat-company').val(),
            name: $('#vat-name-input').val(),
            address: $('#vat-address').val(),
            email: $('#vat-email').val(),
            crm_id: payment.record_id,
        },
        dataType: 'json',
        // success: function (result) {
        //     console.log(result)
        // }
    });
}

//TODO change type QR code
$(document).on('change', ".change-payment__label input[type=radio]", function() {
    payment.qr_method = $(".change-payment__label input[type='radio']:checked").val()
    $('#paynow').prop("disabled", false);
    $('#btn_buy_now_mobile').prop('disabled', false);
    $('h5.text_bank').removeClass('checked');
	$(this).parents('.change-payment-template__bank-control').find('h5.text_bank').addClass('checked');
	if (payment.qr_method !== '') {
		$('#process-QR').attr('disabled', false)
	}
})
