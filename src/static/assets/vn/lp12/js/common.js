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
	peopleSliderInit,
	resizeTimeout;
$(document).ready(function() {
	spr.lazyImages();
	spr.navButton();
	spr.countdown();
	spr.formValidation();
	spr.selectPackage();
	spr.lazyCount();
	spr.lazyAnimated();
	spr.section4Active();
	spr.packagePrice();
});
$win.on('scroll',function(){
	spr.lazyImages();
	spr.lazyCount();
	spr.lazyAnimated();
	// spr.peopleSliderAuto();
});
$win.on('resize',function(){
	clearTimeout(resizeTimeout);
	resizeTimeout = setTimeout(function(){
		spr.peopleSlider();
	},600)
});
$win.on("load",function(){
	spr.peopleHeight();
	spr.peopleSlider();
});
let spr = {
	packagePrice: function(){
		$('.input-option').on("change",function(){
			if ($(this).prop("checked") === true) {
				let $index = $(this).data("index");
				let $price = $(".package-"+$index+" .price").clone();
				let $parent = $(this).closest(".input-wrap");
				if ($parent.next(".price").length === 0) {
					$parent.after($price);
				} else {
					$parent.next(".price").replaceWith($price);
				}
			} 
		});
	},
	peopleSliderAuto: function(){
		let $el = $(".people");
		if (spr.inView($el)) {
			if (typeof peopleSliderInit != "undefined") {
				peopleSliderInit.startAuto();
			}
		}
	},
	section4Active: function(){
		$(".section-04 .btn-img").on("click",function(e){
			e.preventDefault();
			let $self = $(this);
			let $index = $self.data("index") - 1;
			$(".section-04 .img img").removeClass("active");
			if ($index === 2) {
				$(".section-04 .img img").eq($index).removeClass("hide").addClass("active");
			} else {
				$(".section-04 .img img").eq(2).addClass("hide");
				$(".section-04 .img img").eq($index).addClass("active");
			}
		});
		$(".section-04 .btn-img").hover(function(e){
			e.preventDefault();
			let $self = $(this);
			let $index = $self.data("index") - 1;
			$(".section-04 .img img").removeClass("active");
			if ($index === 2) {
				$(".section-04 .img img").eq($index).removeClass("hide").addClass("active");
			} else {
				$(".section-04 .img img").eq(2).addClass("hide");
				$(".section-04 .img img").eq($index).addClass("active");
			}
		});
	},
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
		let $forms = $(".form-elsa");
		if ($forms .length > 0) {
			$forms.each(function(){
				let $form = $(this);
				$form.validate({
		            errorElement: "div",
		            errorPlacement: function(error, element) {
		            	element.closest(".input-wrap").after( error);
		            },
		            rules: {
		                "name": {
		                    required: true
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
					messages: {
						"name": {
		                    required: "Vui lòng cho chúng tôi biết tên của bạn"
		                },
		                "phone": {
		                    required: "Vui lòng cho chúng tôi sdt của bạn để tiện liên lạc"
		                },
		                "email": {
							required: "Vui lòng cho chúng tôi email của bạn để tiện liên lạc",
		                },
		                "membership": {
							required: "Vui lòng cho chúng tôi biết gói học bạn quan tâm",
		                }
					},
		            submitHandler: function(form){
						console.log($(form))
						$(form).find('p.submit-message').hide();
						$form.find(".btn-submit").prop("disabled",true);
						let phone = $(form).find('input[name=phone].input-text').value;
						check_payment(
							phone,
							() => {$(form).submit();},
							() => {$(form).find('p.submit-message').show();}
						);
		            }
		        });
			});
	    	
	    }
	},
	countdown: function(){
		let today = moment();
	    let tomorrow = moment(today).add(1, 'days').format("YYYY/MM/DD");
	    $('#countdown').countdown(tomorrow, function (event) {
	        let html = '<div class="label-time"><div class="text">ngày</div><span>%D</span></div><span class="sep">:</span>' +
	            '<div class="label-time"><div class="text">giờ</div><span>%H</span></div><span class="sep">:</span>' +
	            '<div class="label-time"><div class="text">phút</div><span>%M</span></div><span class="sep">:</span>' +
	            '<div class="label-time"><div class="text">giây</div><span>%S</span></div>';
	        $(this).html(event.strftime(html));
	    });
	},
	peopleHeight: function(){
		let t=0; // the height of the highest element (after the function runs)
		let t_elem;  // the highest element (after the function runs)
		$(".people .item-wrap").each(function () {
		    $this = $(this);
		    if ( $this.outerHeight() > t ) {
		        t_elem=this;
		        t=$this.outerHeight();
		    }
		});
		$(".people .item-wrap").css("minHeight",t);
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
			autoDelay: 12000,
			pause: 6000,
			stopAutoOnClick: true,
			slideWidth: $(".people .list").outerWidth() / n
		}
		if (typeof peopleSliderInit == "undefined") {
			peopleSliderInit = $(".people .slider").bxSlider(options);
		} else {
			peopleSliderInit.reloadSlider(options);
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
		$(".btn-reg").on("click",function(e){
			let offset = $(".section-08").offset().top - $(".header").outerHeight();
			if (!$("body").is(":animated")) {
				$("body,html").animate({
					scrollTop: offset
				},600);
			}
		});
		$(".btn-package").on("click",function(e){
			e.preventDefault();
			let $self = $(this);
			let $index = $self.data("index");
			$("#bot-option-"+$index).prop('checked', true);
			$('.input-option').change();
			let offset = $(".form-bottom").offset().top - $(".header").outerHeight();
			if (!$("body").is(":animated")) {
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
    },
    lazyCount: function(){
    	$(".count").each(function(){
    		let $el = $(this);
			if (spr.inView($el) && !$el.hasClass("loading")) {
				$el.addClass("loading");
				$el.prop('Counter',0).animate({
			        Counter: $el.text()
			    }, {
			        duration: 2000,
			        easing: 'swing',
			        step: function (now) {
			            $el.text(Math.ceil(now));
			        }
			    });
			}
    	});
    },
    lazyAnimated: function(){
    	$(".lazy-animate").each(function(){
    		let $el = $(this);
			if (spr.inView($el) && !$el.hasClass("animated")) {
				$el.addClass("animated");
			}
    	});
    }
}