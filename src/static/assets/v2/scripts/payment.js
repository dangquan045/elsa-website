jQuery(document).ready(function () {
	payment.init()
})
env = 'prod';  // change to dev when you want to test it local
var STATIC_LINK = '/';
if (env == 'dev') {
	STATIC_LINK = '/static/';
}
var payment = {};
payment.discount_code = 'APPVI01';
payment.paypal_code = '';
payment.package = 'lifetime_membership';
payment.online_code = 'APPVI';
payment.record_id = false;
payment.lead_source = '';
payment.source = '';
payment.information = {
	name: '',
	phone: '',
	email: '',
	membership: '',
	discount_code: '',
	lead_source: '',
	source: '',
};

payment.init = function () {
	payment.discount_code = $('input[name=discount_code]').val();
	payment.paypal_code = $('input[name=paypal_code]').val();
	payment.online_code = $('input[name=online_code]').val();
	payment.lead_source = $('input[name=lead_source]').val();
	payment.source = $('input[name=utm_source]').val();
}
payment.step1 = function (select_package, step2 = false) {
	if (select_package === 1) {
		payment.package = 'one_year_credit'
	} else if (select_package === 2){
		payment.package = 'group_membership'
	} else {
		payment.package = 'lifetime_membership'
	}
	if (payment.canNextToStep2() && !step2) {
		payment.step2()
	} else {
		popup.open('popup-step-1', '', new EJS({url: STATIC_LINK + 'assets/v2/tpl/step1.ejs'}).render(payment.information))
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

	var data = {
		paypal_code: payment.paypal_code,
		discount_code: payment.discount_code,
		paypal_package: payment.package,
	}
	let step2Template = 'assets/v2/tpl/step2.ejs?v=1.7';

	if (payment.discount_code === "APPVI03") {
		step2Template = 'assets/v2/tpl/step2-group.ejs?v=1.7'
	}

	$.ajax({
		type: "POST",
		url: '/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			console.log(result)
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
				}, 500);
				payment.record_id = result.record_id
			}
		}
	});

}

payment.changePlan = function (plan) {
	$('#js-elsa-plan').find('.item.active').removeClass('active');
	$('a[data-type=' + plan + ']').addClass('active');
	$('#paypal-form input[name="os0"]').val(plan);
	$('#paypal-form input[name="item_name"]').val(plan);
	payment.package = plan;
}

payment.submitPaypal = function () {
	if (payment.paypal_code) {
		console.log("submit payapl called");
		$('#paypal-form').submit();
	} else {
		if ($('#paypal-form input[name="custom"]').val() == ""){
			check_paypal(true, $( this ));
		} else {
			$("#paypal-form").submit();
		}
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
	popup.close('popup-step-2')
	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.discount_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	if (payment.record_id) {
		setTimeout(function () {
			popup.open('popup-step-3', '', new EJS({url: STATIC_LINK + 'assets/v2/tpl/step3.ejs?v=1'}).render());
		}, 500);
	} else {
		$.ajax({
			type: "POST",
			url: '/ajax-payment',
			data: payment.information,
			dataType: 'json',
			success: function (result) {
				loading.hide()
				setTimeout(function () {
					popup.open('popup-step-3', '', new EJS({url: STATIC_LINK + 'assets/v2/tpl/step3.ejs?v=1'}).render());
				}, 500);
				payment.record_id = result.record_id
			}
		});
	}
}

payment.finish = function () {
	var formAddress = payment.getDataForm('step-3');
	var address = 'Note: ' + formAddress['note'] + '. Address:' + formAddress['address'] + ',' + formAddress['ward'] + ',' + formAddress['district'] + ',' + formAddress['city'];
	window.location = '/payment?record_id=' + payment.record_id + '&Email=' + payment.information.email + '&Last+Name=' + payment.information.name + '&Phone=' + payment.information.phone + '&Street=' + address
}
payment.payWithMomo = function () {
	loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.online_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	$.ajax({
		type: "POST",
		url: '/ajax-payment',
		data: payment.information,
		dataType: 'json',
		success: function (result) {
			payment.record_id = result.record_id
			var orderInformation = {
				record_id: result.record_id,
				email: payment.information.email,
				name: payment.information.name,
				phone: payment.information.phone,
				discount_code: payment.online_code,
				type: 'LEAD',
				membership: payment.package
			}
			payment.getMomoUrl(orderInformation);
		}
	});


}

payment.payWithPayoo = function () {
 loading.show()
	payment.information.membership = payment.package
	payment.information.discount_code = payment.online_code
	payment.information.lead_source = payment.lead_source
	payment.information.source = payment.source

	$.ajax({
		type: "POST",
		url: '/ajax-payment',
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
				discount_code: payment.online_code,
				type: 'LEAD',
				membership: payment.package
			}
			payment.getPayooForm(orderInformation);
		}
	});


}
payment.getMomoUrl = function (orderInformation) {
	$.ajax({
		type: "GET",
		url: '/get-momo-url',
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
		url: '/get-payoo-form',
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
	$('#frmHaveCode > input[name=discount_code]').val(payment.online_code);
	$('#frmHaveCode').submit();
}
