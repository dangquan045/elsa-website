if ($("html").attr("lang") == "vi") {
	$.extend($.validator.messages, { // Validation message
	    required: "Thông tin bắt buộc",
	    email: "Vui lòng điền đúng định dạng email.",
	    digits: "Vui lòng chỉ nhập số.",
	    maxlength: $.validator.format( "Quá {0} kí tự." ),
	    minlength: $.validator.format( "Tối thiểu {0} kí tự." ),
	    equalTo: "Vui lòng nhập đúng giá trị",
	    extension: "Vui lòng tải chỉ file ở định dạng cho phép: jpg, jpeg, png"
	});
}
$.validator.addMethod("email", function(value, element) { // Custom Email Format Validation
    if (element.value !== "") {
        return this.optional(element) || /^(("[\w-\s]+")|([\w-]+(?:\.[\w-]+)*)|("[\w-\s]+")([\w-]+(?:\.[\w-]+)*))(@((?:[\w-]+\.)*\w[\w-]{0,66})\.([a-z]{2,24}(?:\.[a-z]{2})?)$)|(@\[?((25[0-5]\.|2[0-4][0-9]\.|1[0-9]{2}\.|[0-9]{1,2}\.))((25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\.){2}(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[0-9]{1,2})\]?$)/i.test(value);
    } else {
        return true;
    }
});
let $win = $(window), 
	resizeTimeout;
let challengeSliderInit;
let solutionSliderInit;
let aboutSliderInit;
let clientSliderInit;
$(document).ready(function() {
	spr.lazyImages();
	spr.lazyVideo();
	spr.navButton();
	spr.headerScroll();
	spr.lazyBackground();
	spr.lazyEffect();
	spr.formValidation();
	if ($win.width() < 1024) {
		spr.challengeSlider();
		spr.solutionSlider();
		spr.aboutSlider();
	}
	
});
$win.on('scroll',function(){
	spr.lazyImages();
	spr.lazyVideo();
	spr.lazyBackground();
	spr.lazyEffect();
	spr.headerScroll();
	spr.balanceItem();
});
$win.on("load",function(){
	spr.boxHeight();
});
let spr = {
	clientSlider: function(){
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
			slideWidth: $(".section-client .list-wrap").outerWidth() / n,
			slideMargin: 10
		};
		//clientSliderInit = $(".section-client .list").bxSlider(options);
	},
	aboutSlider: function(){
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
			slideWidth: $(".section-about .list-wrap").outerWidth() / n,
			slideMargin: 10
		};
		//aboutSliderInit = $(".section-about .list").bxSlider(options);
	},
	challengeSlider: function(){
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
			slideWidth: $(".section-challenge .list-wrap").outerWidth() / n,
			slideMargin: 10
		};
		//challengeSliderInit = $(".section-challenge .list").bxSlider(options);
	},
	solutionSlider: function(){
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
			slideWidth: $(".section-solution .list-wrap").outerWidth() / n,
			slideMargin: 10
		};
		//solutionSliderInit = $(".section-solution .list").bxSlider(options);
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
	                "field-name": {
	                    required: true
	                },
	                "field-phone": {
	                    required: true,
	                    digits: true
	                },
	                "field-email": {
	                    required: true,
	                    email: true
	                },
	                "field-org": {
	                	required: true
	                },
	                "field-title": {
	                	required: true
	                }
	            },
	            submitHandler: function(form){
	            	$form.find("#btn-submit").prop("disabled",true);
					$(form)[0].submit();
	            }
	        });
	    }
	},
	boxHeight: function(){
		if ($win.width() < 1024) {
			let t=0; // the height of the highest element (after the function runs)
			let t_elem;  // the highest element (after the function runs)
			$(".section-client .item-wrap").each(function () {
			    $this = $(this);
			    if ( $this.outerHeight() > t ) {
			        t_elem=this;
			        t=$this.outerHeight();
			    }
			});
			//$(".section-client .item-wrap").css("minHeight",t);
			spr.clientSlider();
		}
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
	navButton: function(){
		let $wrapNav = $('.wrap-nav'),
			$btnNavBar = $('#js-menu-toggle');

		$(".btn-nav").on("click",function(e){
			e.preventDefault();
			let $self = $(this),
				$target = $($self.attr("href"));
			if (!$("body").is(":animated") && $target.length > 0) {
				let offset = $target.offset().top - $(".header").height();
				$("body,html").animate({
					scrollTop: offset
				},600);

				$btnNavBar.removeClass('active');
				$wrapNav.removeClass('display');
			}
		});

		//attach toggle event to icon bars
		$('#js-menu-toggle').on('click', function(e){
			e.preventDefault();
			let $self = $(this);

			$self.toggleClass('active');
			$wrapNav.toggleClass('display');
		})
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
    lazyBackground: function(){
		$(".has-background").each(function(){
            let $el = $(this);
            if (spr.inView($el) && !$el.hasClass("loaded")){
                $el.addClass("loaded");
            }
        });
	},
	lazyEffect: function(){
		$(".lazy-load-box.trigger").each(function(){
            let $el = $(this);
            if (spr.inView($el)){
                $el.removeClass("trigger");
            }
        });
	},
	headerScroll: function(){
		let $margin = $(".main-wrapper").offset().top;
		if ($win.scrollTop() >= $margin) {
			$("body").addClass("scrolled");
		} else {
			$("body").removeClass("scrolled");
		}
	},
	balanceItem: function(){
		if($win.width() < 768){return false;}
		
		let $itemLeft = $('.balance-item-left'),
			$itemRight = $('.balance-item-right'),
			$itemLeftMinH = $itemLeft.outerHeight(true),
			$itemRightMinH = $itemRight.outerHeight(true);

		if($itemLeftMinH > $itemRightMinH) {
			$itemRight.css('minHeight', $itemLeftMinH);
		} else {
			$itemLeft.css('minHeight', $itemRightMinH);
		}
	}
}