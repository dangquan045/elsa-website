$( document ).ajaxComplete(function() {
	stopLoadingL();
});
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------
// Handle shopping cart
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------
var urlSite = window.location.href
var newTempUrlSite = new URL(urlSite)

function checkGetParamURL(param) {
	if (urlSite.includes(param)) {
		return newTempUrlSite.searchParams.get(param)
	} else {
		return '';
	}
}
var order = checkGetParamURL('order') ? JSON.parse(checkGetParamURL('order')) : ''
var total_money = 0;
var quantity = {
	'one_year_credit':  0,
	'two_years_credit': 0,
	'lifetime_membership': 0,
	'six_months_credit': 0,
	'three_months_credit': 0,
	'one_month_credit': 0,
}

function calculateTotalMoney(discount_money) {
	let temp = 0;
	$.each(quantity, (key, val) => {
		if (val > 0) {
			temp = temp + val * price_membership[key];
		}
	})
	return Math.max(0, temp + discount_money);
}
var sumOrder = []
var updateMembershipItem = (membership, quantity_item) => {
	sumOrder.push(membership)
	if (sumOrder.includes('one_month_credit')){
		payment.changeMethod('one_month_credit')
	}
	$("#" + membership).val(quantity_item);
	var subtotal_mem = quantity_item * price_membership[membership];
	// cart-item-end
	$("#" + membership).parent().parent().parent().parent().next().text(subtotal_mem.toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));
}
var createMembershipItem = (membership) => {
	payment.changeMethod(membership)
	$("#" + membership + "_package").show();
}
var removeMembershipItem = (membership) => {
	payment.changeMethod(membership)
	$("#" + membership + "_package").hide();
}
var sumQuantity = () => {
	let sumQuanity = 0;
	$.each(quantity, (key, val) => {
		sumQuanity = sumQuanity + parseInt(val);
	})
	return sumQuanity;
}
function getOneMembership() {
	for (let o in quantity) {
		if(quantity.hasOwnProperty(o)) {
			if (quantity[o] > 0) {
				return o;
			}
		}
	}
	quantity[MEMBERSHIPS[0]] = 1;
	createMembershipItem(MEMBERSHIPS[0]);
	updateMembershipItem(MEMBERSHIPS[0], 1);
	update_total_money();
	return MEMBERSHIPS[0];
}

function get_discount_amount() {
	return parseInt($('#discount').text().replace(/\./g, '').replace(' ₫', ''));
}
function update_total_money() {
	var discount_money = get_discount_amount();
	var total_money = calculateTotalMoney(discount_money);
	$('.total').text(total_money.toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));
}
let check_discount = function() {
	$('#discount').text('0 ₫');
	update_total_money();
}
function initQuality() {
	$.each(quantity, (key, val) => {
		if (val > 0) {
			createMembershipItem(key);
			updateMembershipItem(key, val);
		}
	});
	update_total_money();
}
$('.quantity > div > a').on('click', function () {
	let tmp = $(this);
	let membership;
	if (tmp.hasClass('plus')) {
		let count = tmp.parent().prev().children().children();
		membership = count.attr("id");
		quantity[membership] = parseInt(quantity[membership]) + 1;
	} else {
		if (sumQuantity() == 1) {
			alert("Bạn phải chọn ít nhất một gói học");
			return false;
		}
		let count = tmp.parent().next().children().children();
		membership = count.attr("id");
		quantity[membership] = parseInt(quantity[membership]) - 1;
		if (quantity[membership]  == 0)
			removeMembershipItem(membership);
	}
	updateMembershipItem(membership, quantity[membership]);
	update_total_money();
	check_discount();
})

let getMembership = function () {
	return getOneMembership();
}
let allowOnePackages = () => {
	return sumQuantity() <= 1 ? true : false;
}
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------
// Handle Landing Page
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------


let firstCall = true;
//Collapse content tab
let changeTabSection = function(){
	let registerSection = $('.section-1'),
		paymentSection = $('.section-2'),
		tabBarSection1 = $('.tab-bar li[data-section="1"]'),
		tabBarSection2 = $('.tab-bar li[data-section="2"]'),
		customerInfo = $('.customer-info'),
		mainContainer = $('main');
		discount = $("#discount_quantity");

	registerSection.addClass('hidden');
	paymentSection.removeClass('hidden');
	tabBarSection1.removeClass('active');
	discount.removeClass('hidden');
	tabBarSection2.addClass('active');
	customerInfo.removeClass('hidden');
	mainContainer.addClass('pd-134');
	payment.method = $('.payment-gr > ul > li.active').attr('data-type');
	check_discount();
};

//Collapse Payment Type
let collapsePaymentType = function(){
	let paymentType = $('.payment-gr > ul > li .payment-type');

	paymentType.on('click', function(e){
		e.preventDefault();
		let $self = $(this);
		payment.method = $self.attr('data-type');
		check_discount();
		paymentType.parent().removeClass('active');
		$self.parent().addClass('active');
		$('body,html').animate({
			scrollTop: $self.offset().top
		},300)
	});
}

//Collapse Tab Content in payment Gr
let collapsetabContent = function(){
	let tabSelect = $('.tab a');

	tabSelect.on('click', function(e){
		e.preventDefault();
		let $self = $(this);

		tabSelect.removeClass('active');
		$self.addClass('active');
		$('.tab-content').removeClass('active');
		$('.tab-' + $self.data('tab')).addClass('active');
	});
}

//Open Customer Form
let handleChoseMem = function(){
	let cardSelect = $('input[name="price-select"]');
	cardSelect.on('change', function(){
		let $self = $(this);
		if (!MULTIPLE) {
			for (const package in quantity) {
				if (quantity.hasOwnProperty(package)) {
					quantity[package] = 0;
					removeMembershipItem(package);
				}
			}

		}
		quantity[$self.val()] = parseInt(quantity[$self.val()]) + 1;
		createMembershipItem($self.val());
        updateMembershipItem($self.val(), quantity[$self.val()]);
		update_total_money();
	})
};

//Clipboart Button - Copy text
let clipBoartCopyBtn = function(){
	let btnClipboart = $('.clipboart'),
		bankId = $('.bank-id');

	btnClipboart.on('click', function(e){
		e.preventDefault();
		let $self = $(this);

		$self.addClass('active');
		setTimeout(function(){
			$self.removeClass('active');
		},200)
		bankId.select();
		document.execCommand("copy");
	})
}

//Update customer info
let handleCustomerInfo = function(){
	let fNameCustomerForm = $('input[name="fNameCsf"]'),
		lNameCustomerForm = $('input[name="lNameCsf"]'),
		emailCustomerForm = $('input[name="emailCsf"]'),
		fNameCustomerInfo = $('input[name="fNameCsi"]'),
		lNameCustomerInfo = $('input[name="lNameCsi"]'),
		emailCustomerInfo = $('input[name="emailCsi"]'),

		fNameCustomerCOD = $('input[name="name"]'),
		lNameCustomerCOD = $('input[name="phone"]'),
		emailCustomerCOD = $('input[name="Email"]'),
		btnNextStep = $('.btn-next-step');
	//Process to next step - payment and update customer info cart
	btnNextStep.on('click', function(e){
		// if (!allowOnePackages()) {
		// 	alert("Hiện tại bạn chỉ có thể mua một gói học cho một lần");
		// 	return false;
		// }
		e.preventDefault();
		let name = fNameCustomerForm.val(),
			phone = lNameCustomerForm.val(),
			email = emailCustomerForm.val();
		fNameCustomerInfo.val(name);
		lNameCustomerInfo.val(phone);
		emailCustomerInfo.val(email);

		fNameCustomerCOD.val(name);
		lNameCustomerCOD.val(phone);
		emailCustomerCOD.val(email);
		saveLead(name, phone, email, changeTabSection);
		
	});

	//Edit customer info cart Event
	let iconEdit = $('.icon-edit');

	iconEdit.on('click', function(e){
		e.preventDefault();

		let $self = $(this);

		$self.parent().addClass('enable');
		$self.parent().find('input').removeAttr('disabled');
		$self.parent().find('input').get(0).focus();
	});

	//update data after edit
	let customerInfoInput = $('.customer-info .field-wrap input');

	customerInfoInput.on('blur', function(e){
		let $self = $(this);

		$self.parent().removeClass('enable');
		$self.attr('disabled','');
	})
};

$(document).ready(function(){
	handleChoseMem();
	handleCustomerInfo();
	collapsePaymentType();
	clipBoartCopyBtn();
	collapsetabContent();
	initQuality();
});

// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// Payment part
// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// --------------------------------------------------------------------------
// --------------------------------------------------------------------------

function getParam(p) {
	var match = RegExp('[?&]' + p + '=([^&]*)').exec(window.location.search);
	return match && decodeURIComponent(match[1].replace(/\+/g, ' '));
}
var urlSite = window.location.href
var newTempUrlSite = new URL(urlSite)

function checkGetParamURL(param) {
	if (urlSite.includes(param)) {
		return newTempUrlSite.searchParams.get(param)
	} else {
		return '';
	}
}
payment = {}
payment.method = 'payoo';
payment.payWithPaypal = payWithPaypal;
payment.payWithPayoo = payWithPayoo;
payment.payWithMomo = payWithMomo;
payment.submitCod = submitCod;
// payment.orderInformation = {
//     record_id: RECORD_ID,
//     email: RECORD_EMAIL,
//     name: RECORD_NAME,
//     phone: RECORD_PHONE,
//     discount_code: DISCOUNT_CODE,
//     lead_source: LEAD_SOURCE,
//     web_tracking_lead_source: WEB_TRACKING_LEAD_SOURCE,
//     type: 'LEAD',
//     membership: MEMBERSHIP[0],
//     momo_url: ''
// }
payment.showBank = function (bank) {
	if (bank === 'ACB') {
		$('#acb-info').show();
		$('#vcb-info').hide();
	} else {
		$('#vcb-info').show();
		$('#acb-info').hide();
	}
}
payment.process = function () {
	let name = fNameCustomerForm.val(),
		phone = lNameCustomerForm.val(),
		email = emailCustomerForm.val();
	saveLead(name, phone, email, payment.Order);
}

payment.Order = function () {
	// if (!allowOnePackages()) {
	// 	alert("Hiện tại bạn chỉ có thể mua một gói học cho một lần");
	// 	return false;
	// }
	if (payment.method === 'payoo') {
		payment.payWithPayoo(payment.orderInformation);
	} else if (payment.method === 'momo') {
		payment.payWithMomo(payment.orderInformation);
	} else if (payment.method === 'paypal') {
		payment.payWithPaypal(payment.orderInformation);
	} else if (payment.method === 'cod') {
		$('#cod_price').val(payment.price);if (!$('#cod_price').val()) $('#cod_price').val(payment.price || calculateTotalMoney(0));
		payment.submitCod()
	} else if (payment.method === 'qr-code'){
		payment.payWithQRCode();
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

$('#pay-btn').on('click', payment.Order);

//TODO list membership need show: one_month_credit,three_months_credit,six_months_credit,one_year_credit,lifetime_membership
//Default: one_year_credit,lifetime_membership
var membership = checkGetParamURL('membership') ? checkGetParamURL('membership') : '';
var order = checkGetParamURL('order') ? JSON.parse(checkGetParamURL('order')) : ''
var method = {
	cod: checkGetParamURL('cod') ? JSON.parse(checkGetParamURL('cod')) : true,
	payoo: checkGetParamURL('payoo') ? JSON.parse(checkGetParamURL('payoo')) : true,
	bank: checkGetParamURL('bank') ? JSON.parse(checkGetParamURL('bank')) : true,
	momo: checkGetParamURL('momo') ? JSON.parse(checkGetParamURL('momo')) : true,
	qr_code: checkGetParamURL('qr_code') ? JSON.parse(checkGetParamURL('qr_code')) : true,
	paypal: checkGetParamURL('paypal') ? JSON.parse(checkGetParamURL('paypal')) : true
}
var choosePackage = ''
if (order) {
	for (let o of MEMBERSHIPS) {
		if (o in order) {
			choosePackage = o
		}
	}
	
}
payment.changeMethod = function (plan) {
	let tempMethod = {...method}
	if (plan !== choosePackage) {
		tempMethod.bank = true
		tempMethod.cod = true
		tempMethod.payoo = true
		tempMethod.paypal = true
		tempMethod.momo = true
	} else {
		tempMethod.bank = method.bank
		tempMethod.cod = method.cod
		tempMethod.payoo = method.payoo
		tempMethod.paypal = method.paypal
		tempMethod.momo = method.momo
	}
	if (plan === 'one_month_credit') {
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

let saveLead = function(name, phone, email, callback) {
	if (validate(name, phone, email)) {
		//next step
		loadingL();
		payment.information = {
			name: name,
			phone: phone,
			email: email,
			membership: getMembership(),
			memberships: quantity,
			discount_code: $('input[name="discount_code"]').val(),
			lead_source: $('input[name="lead_source"]').val(),
			source: $('input[name="source"]').val(),
			facebook_adset: $('input[name="facebook_adset"]').val(),
			campaign: $('input[name="campaign"]').val(),
			term: $('input[name="term"]').val(),
			content: $('input[name="content"]').val(),
			campaign_id: $('input[name="campaign_id"]').val(),
			adset_id: $('input[name="adset_id"]').val(),
			ad_id: $('input[name="ad_id"]').val(),
			adset_id: $('input[name="adset_id"]').val(),
		};
		$.ajax({
			type: "POST",
			url: '/payment/ajax-payment', //TODO: check-discount-multiple
			data: payment.information,
			dataType: 'json',
			success: function (result) {
				stopLoadingL();
				payment.record_id = result.record_id
				if (result.record_id) {
					payment.orderInformation = {
						record_id: result.record_id,
						email: payment.information.email,
						name: payment.information.name,
						phone: payment.information.phone,
						discount_code: payment.information.discount_code,
						type: 'LEAD',
						membership: payment.information.membership,
						lead_source: payment.information.lead_source,
					}
					$('input[name=record_id]').val(result.record_id);
					callback();
				}
			}
		});
	}
}

$(document).ready(function () {
	// payment.showPackageNextStep(membership)
	payment.tooglePackage(MEMBERSHIPS);
	payment.changeMethod(choosePackage)
	var error = checkGetParamURL('error');
	console.log(error);
	if (error) {
		var errors = error.split(',');
		var error_map = {
			'empty_name': 'Chưa điền tên',
			'max_name': 'Tên dài hơn 80 ký tự',
			'wrong_phone_format': 'Số điện thoại không hợp lệ',
		}
		var error_message = '';
		for (let i = 0; i < errors.length; i++) {
			const element = errors[i];
			if (i > 0) error_message += ', '
			error_message += error_map[element] || element;
		}
		swal({
			title: "Cám ơn quý học viên đã tin dùng ELSA Speak!",
			text: "Thông tin bạn điền không hợp lệ [" + error_message +  "], xin hãy thử lại tại đây!",
			icon: "warning"
		});
	}
	$("#discount-button").click(function () {
		payment.price = calculateTotalMoney(0);
		$('#apply-discount-message').text('');
		$('#apply-discount-message').hide();
		voucher = $('#discount-input').val();
		loadingL();
		$.post(
			payment.method == 'paypal'?'/payment/check-discount-paypal': '/payment/check-discount',  //TODO: check-discount-multiple
			{
				'voucher': voucher,
				'currency': 'vnd',
				'discount_code': DISCOUNT_CODE,
				'lead_source': LEAD_SOURCE,
				'membership': getOneMembership(),
				'memberships': quantity,
				'price': payment.price,
				'email': payment.information.email,
				'phone': payment.information.phone,
				'crm_id': payment.orderInformation.record_id,
				'name': payment.information.name,
				'type': payment.orderInformation.type,
				'method': payment.method
			},
			function(data, status, xhr) {
				// alert(data);
				stopLoadingL();
				let total_amount_discount = 0;
				if (data['is_valid']) {
					payment.orderInformation['voucher'] = voucher;
					payment.orderInformation['voucher_apply_price'] = data['new_price'];
					$('#total_pay').text(parseInt(data['new_price']).toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));
					if (data['momo_url'] != ""){
						payment.orderInformation['momo_url'] = data['momo_url']
					}
					if(data['order_for_payoo']  != "") {
						$('form#frmPayByPayoo input[name=OrdersForPayoo]').val(data.order_for_payoo);
						$('form#frmPayByPayoo input[name=CheckSum]').val(data.payoo_checksum);
					}
					let message = data['is_valid'];
					message = message.replace('Applied', 'Áp dụng thành công!')
		
					total_amount_discount = data['new_price'] - payment.price;
					if (total_amount_discount == 0) {
						message = 'Rất tiếc, mã giảm giá không giảm trên gói học này!'
					} else {
						$('#cod_price_reducing_code').val(voucher);
						$('#cod_price').val(data['new_price']);
					}
					$('#apply-discount-message').text(message);
					$('#apply-discount-message').css("color", "green");
					$('#apply-discount-message').show();
				} else {
					let message = data['message'];
					message = message.replace('Non-existed code', 'Mã giảm giá không tồn tại')
					message = message.replace('The discount code', 'Mã giảm giá')
					message = message.replace(' is out of number', ' đã được dùng hết')
					message = message.replace(' not work for', ' không áp dụng cho')
					message = message.replace(' the lead_source', ' chương trình')
					message = message.replace(' the prefix', ' chương trình')
					message = message.replace(' the currency', ' đồng tiền')
					message = message.replace(' the method', ' phương thức')
					message = message.replace(' now', ' hiện tại')
					message = message.replace(' cod', ' thanh toán khi nhận hàng')
					$('#apply-discount-message').text(message);
					$('#apply-discount-message').css("color", "red");
					$('#apply-discount-message').show();
					$('#total_pay').text(parseInt(payment.pay_price).toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));	
				}
				$('#discount').text(total_amount_discount.toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));
				update_total_money();
				// $('.total').text(data['new_price'].toLocaleString('it-IT', {style: 'currency', currency: 'VND'}));
				if (data['new_price'] && payment.method === 'paypal') {
					// -------- paypal -------------
					$('#paypal-form input[name="currency_code"]').val('USD');
					$('#paypal-form input[name="amount"]').val(data['new_price']);
					$("#total_pay").text(data['new_price'] + 'USD');
					$('#discount').text(total_amount_discount.toLocaleString('it-IT', {style: 'currency', currency: 'USD'}));
					// $('#paypal-form input[name="item_number"]').val(data['order_no']);
					$('#paypal-form input[name="item_number"]').val(`${data['discount_code']}-ELSASPEAK-${data['order_no']}`);
					$('#paypal-form input[name="custom"]').val(data['signature']);
					// -----------------------------
				}
			}
		);
	});
});


payment.tooglePackage = function (list_plan) {
	for (let plan of list_plan) {
		console.log(plan)
		$(`.pg_${plan}`).show()
	}
}

payment.showPackageNextStep = function (list_plan) {
	if (list_plan) {
		let tempPlan = list_plan.split(',')
		payment.tooglePackage(tempPlan)	
	} else {
		let tempPlan = ['one_year_credit','lifetime_membership']
		payment.tooglePackage(tempPlan)
	}
}

//TODO change type QR code
$(document).on('change', ".change-payment__label input[type=radio]", function() {
	payment.qr_method = $(".change-payment__label input[type='radio']:checked").val()
	$('#paynow').prop("disabled", false);
	$('#btn_buy_now_mobile').prop('disabled', false);
	$('h5.text_bank').removeClass('checked');
	$(this).parents('.change-payment-template__bank-control').find('h5.text_bank').addClass('checked');
})
//QR code

payment.payWithQRCode = function () {
	// TODO: discount con QR code
	loadingL();
	$.ajax({
		type: "GET",
		url: '/payment/get-qr-code',
		data: payment.orderInformation,
		dataType: 'json',
		success: function (result) {
			stopLoadingL();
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
				} catch(e) {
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
				var nameAPP =  payment.qr_method == 'PAYOO' ? 'Internet Banking' : obj_need.AppSupportModels[0].ApplicationName
				swal({
					title: `Quét mã QR dưới đây bằng ứng dụng ${nameAPP} để thanh toán!`,
					text: alert_text,
					icon: "success"
				});
				
				$('.swal-text').html(
					'<center><img style="width:250px;height:250px"src = "'+linkQR+'"></img></center><br> \n' + 
					'<div style="text-align:center"><span>Lưu ý: Mã QR này sẽ hết hạn sau 10 phút kể từ lúc tạo</span><br> \n' +
					'<span>Số hoá đơn: '+payment.orderInformation.record_id+'</span></div>')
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
