// slick slider only on mobile
var additionOptions = {
  autoplay: true,
  arrows: false,
  autoplaySpeed: 5000,
  infinite: true,
  dots: true,
  slidesToShow: 1,
  slidesToScroll: 1
};

var mobileSlider = function(selector, additionOption = additionOptions) {
  if(!$(selector).length) return;
  $(selector).slick({
    draggable: true,
    mobileFirst: true,
    responsive: [
      {
        breakpoint: 767,
        settings: 'unslick',
      },
    ],
    ...additionOption
  });

  $(window).on('resize orientationchange', function () {
    $(selector).slick('resize');
  });
};

$(function () {

  // Smooth scroll for anchor links
  $('.js-scroll').on('click', function (event) {
    var target = $(this.getAttribute('href'));
    if (target.length) {
      event.preventDefault();
      $('html, body').stop().animate(
        {
          scrollTop: target.offset().top,
        },
        1000
      );
    }
  });

  mobileSlider('.js-header-coach-slider', {
    slidesToShow: 3,
    auto: false,
    arrows: true,
    variableWidth: true,
    infinite: false
  });

  mobileSlider('.js-soft-skill-slider');

  $('.js-trigger-purchase').on('click', function (event) {
    event.preventDefault();
    $('.js-init-purchase').trigger('click');
  });

});
