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
	payment.method = $('.payment-gr > ul > li.active .payment-type').attr('data-type');
	check_discount_30();
};
//Collapse Payment Type
let collapsePaymentType = function(){
	let paymentType = $('.payment-gr > ul > li .payment-type');

	paymentType.on('click', function(e){
		e.preventDefault();
		let $self = $(this);
		payment.method = $self.attr('data-type');
		check_discount_30();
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
let getMembership = function () {
	return buildMembership();
}
let allowOnePackages = () => {
	return sumQuantity() <= 1 ? true : false;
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
			url: '/payment/ajax-payment',
			data: payment.information,
			dataType: 'json',
			success: function (result) {
				// loading.hide()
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
				stopLoadingL()
			}
		});
	}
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
})
