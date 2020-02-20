$.extend($.validator.messages, { // Validation message
    required: "Thông tin bắt buộc",
    email: "Vui lòng điền đúng định dạng email.",
    digits: "Vui lòng chỉ nhập số.",
    maxlength: $.validator.format( "Quá {0} kí tự." ),
    minlength: $.validator.format( "Tối thiểu {0} kí tự." ),
    equalTo: "Vui lòng nhập đúng giá trị",
    extension: "Vui lòng tải chỉ file ở định dạng cho phép: jpg, jpeg, png"
});
$.validator.addMethod("email", function(value, element) { // Custom Email Format Validation
    if (element.value !== "") {
        return this.optional(element) || /^(("[\w-\s]+")|([\w-]+(?:\.[\w-]+)*)|("[\w-\s]+")([\w-]+(?:\.[\w-]+)*))(@((?:[\w-]+\.)*\w[\w-]{0,66})\.([a-z]{2,24}(?:\.[a-z]{2})?)$)|(@\[?((25[0-5]\.|2[0-4][0-9]\.|1[0-9]{2}\.|[0-9]{1,2}\.))((25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\.){2}(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\]?$)/i.test(value);
    } else {
        return true;
    }
});
let $win = $(window), 
	footerLogoSlider, 
	resizeTimeout, 
	peopleSliderInit, 
	videoSliderInit, 
	kolSliderInit,
	studentSliderInit,
	partnerSliderInit;
$(document).ready(function() {
	spr.lazyImages();
	spr.lazyVideo();
	spr.navButton();
	// spr.footerLogo();
	spr.peopleSlider();
	spr.videoSlider();
	spr.countdown();
	spr.boxHeight();
	spr.formValidation();
	spr.selectPackage();
	spr.partnerSlider();
});
$win.on('scroll',function(){
	spr.lazyImages();
	spr.lazyVideo();
});
$win.on('resize',function(){
	clearTimeout(resizeTimeout);
	resizeTimeout = setTimeout(function(){
		// spr.footerLogo();
		spr.peopleSlider();
		spr.videoSlider();
		spr.kolSlider();
		spr.studentSlider();
		spr.partnerSlider();
	},600)
});
$win.on("load",function(){
	spr.kolHeight();
	spr.kolSlider();
	spr.studentHeight();
	spr.studentSlider();
});
let spr = {
	selectPackage: function(){
		$(".btn-select").on("click",function(e){
			e.preventDefault();
			let $self = $(this);
			let selectedPackage = $self.data("select");
			$("#membership").prop("selectedIndex",selectedPackage).trigger("change");
			let $target = $("#elsa-form");
			if (!$("body").is(":animated") && $target.length > 0) {
				let offset = $target.offset().top - $(".header").height();
				$("body,html").animate({
					scrollTop: offset
				},600);
			}
		});
	},
	formValidation: function(){
		let $form = $("#elsa-form");
		if ($form .length > 0) {
	    	$form.validate({
	            errorElement: "div",
	            errorPlacement: function(error, element) {
	            	element.closest(".input-wrap").after( error );
	            },
	            rules: {
	                "name": {
						required: true,
						maxlength: 80
	                },
	                "phone": {
	                    required: true,
	                    digits: true
	                },
	                "email": {
	                    required: true,
	                    email: true
	                },
	                "membership": {
	                	required: true
	                }
	            },
	            submitHandler: function(form){
	            	$form.find("#btn-submit").prop("disabled",true);
					var phone = $('#mobile').val();
					var name = $('#name').val();
					let err_html_messages = {
						'empty_name': '<p>- Vui lòng nhập tên</p>',
						'max_name': '<p>- Vui lòng nhập tên ngắn hơn 80 kí tự</p>',
						"wrong_phone_format": '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>',
						'wrong_email_format': '<p>- Vui lòng nhập đúng định dạng email</p>'
					};
					let msg_error = ""
					$.ajax({
						type: "GET",
						url: '/check-payment',
						data: {phone: phone, name: name},
						dataType: 'json',
						success: function (results) {
							if (results.can_payment) {
								if(results.validate_status) {
									$(form)[0].submit();
								} else {
									for (let key in results.message) {
										msg_error += err_html_messages[results.message[key]];
									}
									var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
									$('#msg-err').html(html_error);
								}
							} else {
								var html_error = '<div class="error">' +
									'Đăng ký thành công!' +
									'</div>';
								$('#msg-err').html(html_error);
								setTimeout(function () {
									$this.button('reset');
								}, 5 * 60 * 1000);
							}
						}
					});
	            }
	        });
	    }
	},
	boxHeight: function(){
		if ($win.width() >= 1024) {
			let t=0; // the height of the highest element (after the function runs)
			let t_elem;  // the highest element (after the function runs)
			$(".package-box .box-content").each(function () {
			    $this = $(this);
			    if ( $this.outerHeight() > t ) {
			        t_elem=this;
			        t=$this.outerHeight();
			    }
			});
			$(".package-box .box-content").css("minHeight",t);
		}
	},
	countdown: function(){
		let today = moment();
	    let tomorrow = moment(today).add(1, 'days').format("YYYY/MM/DD");
	    $('#countdown').countdown(tomorrow, function (event) {
	        let html = '<div class="label-time">%D <div class="text">ngày</div></div>' +
	            '<div class="label-time">%H <div class="text">giờ</div></div>' +
	            '<div class="label-time">%M <div class="text">phút</div></div>' +
	            '<div class="label-time">%S <div class="text">giây</div></div>';
	        $(this).html(event.strftime(html));
	    });
	},
	partnerSlider: function(){
		let n = $win.width() >= 1024 ? 6 : 3;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: true,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".section-partner .slider-wrap").outerWidth() / n
		};
		if (typeof partnerSliderInit == "undefined") {
			partnerSliderInit = $(".section-partner ul").bxSlider(options);
		} else {
			partnerSliderInit.reloadSlider(options);
		}
	},
	studentHeight: function(){
		let t=0; // the height of the highest element (after the function runs)
		let t_elem;  // the highest element (after the function runs)
		$(".student-item .info").each(function () {
		    $this = $(this);
		    if ( $this.outerHeight() > t ) {
		        t_elem=this;
		        t=$this.outerHeight();
		    }
		});
		$(".student-item .info").css("minHeight",t);
	},
	studentSlider: function(){
		let n = 1;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: true,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".student-list .slider-wrap").outerWidth() / n,
			slideMargin: 10
		};
		if (typeof studentSliderInit == "undefined") {
			studentSliderInit = $(".student-list ul").bxSlider(options);
		} else {
			studentSliderInit.reloadSlider(options);
		}
	},
	kolSlider: function(){
		let n = $win.width() >= 1024 ? 3 : 1;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: true,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".kol-list .slider-wrap").outerWidth() / n,
			slideMargin: 10
		};
		if (typeof kolSliderInit == "undefined") {
			kolSliderInit = $(".kol-list ul").bxSlider(options);
		} else {
			kolSliderInit.reloadSlider(options);
		}
	},
	kolHeight: function(){
		let t=0; // the height of the highest element (after the function runs)
		let t_elem;  // the highest element (after the function runs)
		$(".kol-item .info").each(function () {
		    $this = $(this);
		    if ( $this.outerHeight() > t ) {
		        t_elem=this;
		        t=$this.outerHeight();
		    }
		});
		$(".kol-item .info").css("minHeight",t);
	},
	lazyVideo: function(){
		$(".video").each(function(){
            let $el = $(this);
            if (spr.inView($el) && !$el.hasClass("loading") && !$el.hasClass("loaded")) {
            	$el.addClass("loading");
            	let $id = $el.data("id");
                let $iframe = '<iframe width="560" height="315" src="https://www.youtube.com/embed/'+$id+'?showinfo=0&wmode=transparent&controls=1" frameborder="0" allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>';
                $el.html($iframe).addClass("loaded").removeClass("loading");
            }
        });
		
	},
	videoSlider: function(){
		let n =  1;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: true,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".video-list .slider-wrap").outerWidth() / n
		}
		if ($win.width() < 1023) {
			if (typeof videoSliderInit == "undefined") {
				videoSliderInit = $(".video-list ul").bxSlider(options);
			} else {
				videoSliderInit.reloadSlider(options);
			}
		} else {
			if (typeof videoSliderInit != "undefined") {
				videoSliderInit.destroySlider();
				$(".video-list ul").attr("style","");
			}
		}
	},
	peopleSlider: function(){
		let n = $win.width() >= 1024 ? 3 : 1;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: true,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".people-slider .slider-wrap").outerWidth() / n
		}
		if (typeof peopleSliderInit == "undefined") {
			peopleSliderInit = $(".people-slider ul").bxSlider(options);
		} else {
			peopleSliderInit.reloadSlider(options);
		}
	},
	footerLogo: function(){
		let n = 1;
		let options = {
			minSlides: n,
			maxSlides: n,
			moveSlides: n,
			infiniteLoop: false,
			hideControlOnEnd: true,
			pager: false,
			prevText: '<i class="icon icon-angle-left"></i>', 
			nextText: '<i class="icon icon-angle-right"></i>',
			slideWidth: $(".footer-right .slider-wrap").outerWidth() / n
		};
		if ($win.width() < 768) {
			if (typeof footerLogoSlider == "undefined") {
				footerLogoSlider = $(".footer-right ul").bxSlider(options);
			} else {
				footerLogoSlider.reloadSlider(options);
			}
		} else {
			if (typeof footerLogoSlider != "undefined") {
				footerLogoSlider.destroySlider();
				$(".footer-right ul").attr("style","");
			}
		}
		
	},
	navButton: function(){
		$(".btn-logo").on("click",function(e){
			if (!$("body").is(":animated")) {
				$("body,html").animate({
					scrollTop: 0
				},600);
			}
		});
		$(".btn-nav").on("click",function(e){
			e.preventDefault();
			let $self = $(this),
				$target = $($self.attr("href"));
			if (!$("body").is(":animated") && $target.length > 0) {
				let offset = $target.offset().top - $(".header").height();
				$("body,html").animate({
					scrollTop: offset
				},600);
			}
		});
	},
	inView: function($el, isEffect){
        let viewOffset = 100;
        let windowView =  $win.height() - $(".header").outerHeight();
        let offset = $el.offset().top;
        return offset - viewOffset <= $(window).scrollTop() + windowView;
    },
    lazyImages: function(){
        $(".spr-lazy-img").each(function(){
            let $el = $(this);
            if (spr.inView($el) && !$el.hasClass("loading") && !$el.hasClass("lazy-img-loaded")) {
                $el.addClass("loading");
                let realImgSrc = $el.data("img");
                let imgTitle = (typeof $el.data("alt") != "undefined") ? $el.data("alt") : '' ;
                if (typeof realImgSrc != "undefined") {
	                let newImg = new Image();
	                newImg.onload = function (){
	                    let realImg = '<img src="'+realImgSrc+'" class="lazy-img-loaded" alt="'+imgTitle+'"/>'
	                    $el.replaceWith(realImg);
	                }
	                newImg.src = realImgSrc;
                }
            }
        });
    }
}
