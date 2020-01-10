let firstCall = true;
//init Selectric plugin
let initSelectric = function(){
	let $select = $('select');

	$select.each(function(i,elm){
		$(elm).selectric();
	});
};

//Collapse content tab
let changeTabSection = function(){
	console.log('xxxxx')
	let registerSection = $('.section-1'),
		paymentSection = $('.section-2'),
		tabBarSection1 = $('.tab-bar li[data-section="1"]'),
		tabBarSection2 = $('.tab-bar li[data-section="2"]'),
		customerInfo = $('.customer-info'),
		mainContainer = $('main');

	registerSection.addClass('hidden');
	paymentSection.removeClass('hidden');
	tabBarSection1.removeClass('active');
	tabBarSection2.addClass('active');
	customerInfo.removeClass('hidden');
	mainContainer.addClass('pd-134');
};

//Collapse Payment Type
let collapsePaymentType = function(){
	let paymentType = $('.payment-gr > ul > li');

	paymentType.on('click', function(e){
		e.preventDefault();
		let $self = $(this);

		paymentType.removeClass('active');
		$self.addClass('active');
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
let displayCustomerForm = function(){
	let customerForm = $('.customer-form'),
		cardSelect = $('input[name="price-select"]'),
		packageSelect = $('.package-list select');

	cardSelect.on('change', function(){
		let $self = $(this);

		customerForm.removeClass('hidden');
		packageSelect.val('package-' + $self.val()).selectric('refresh');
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

let saveLead = function(name, phone, email) {
	if (validate(name, phone, email)) {
		//next step
		// $.ajax({
		// 	type: "GET",
		// 	url: '/check-payment',
		// 	data: {phone: phone},
		// 	dataType: 'json',
		// 	success: function (results) {
		// 		if (results.can_payment) {
		// 			$('#payment-form').submit();
		// 		} else {
		// 			var html_error = '<div class="alert alert-success">' +
		// 				'Đăng ký thành công!' +
		// 				'</div>';
		// 			$('#msg-err').html(html_error);
		// 			setTimeout(function () {
		// 				$this.button('reset');
		// 			}, 5 * 60 * 1000);
		// 		}
		// 	}
		// });
		changeTabSection();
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
		btnNextStep = $('.btn-next-step');
	//Process to next step - payment and update customer info cart
	btnNextStep.on('click', function(e){
		e.preventDefault();

		fNameCustomerInfo.val(fNameCustomerForm.val());
		lNameCustomerInfo.val(lNameCustomerForm.val());
		emailCustomerInfo.val(emailCustomerForm.val());
		saveLead(fNameCustomerInfo.val(), lNameCustomerInfo.val(), emailCustomerInfo.val());
		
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
	// initSelectric();
	displayCustomerForm();
	handleCustomerInfo();
	collapsePaymentType();
	clipBoartCopyBtn();
	collapsetabContent();
})