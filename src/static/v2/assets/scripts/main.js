/*!
 * elsa-speak
 * 
 * 
 * @author Hung Pham Do
 * @version 2.0.0
 * Copyright 2018. MIT licensed.
 */'use strict';

window.elsaScript = function () {
  var utils = {
    isMobile: function isMobile(agent) {
      return (/Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(agent || window.navigator.userAgent)
      );
    },
    fixIE: function fixIE() {
      if (navigator.userAgent.match(/IEMobile\/10\.0/)) {
        var msViewportStyle = document.createElement('style');
        msViewportStyle.appendChild(document.createTextNode('@-ms-viewport{width:auto!important}'));
        document.querySelector('head').appendChild(msViewportStyle);
      }
    }
  };

  var initCounterUp = function initCounterUp() {
    // $('.js-counter-up').each(function each() {
    //   const $this = $(this);
    //   $this.counterUp({
    //     delay: 10,
    //     time: 2000,
    //   });
    // });
  };

  var initTestimonial = function initTestimonial() {
    var $container = $('#js-testimonial');
    var mySwiper = new Swiper($container.find('.swiper-container'), {
      slidesPerView: 2,
      spaceBetween: 30,
      breakpoints: {
        // when window width is <= 320px
        991: {
          slidesPerView: 1,
          spaceBetween: 30
        }
      },
      navigation: {
        nextEl: $container.find('.swiper-button-next'),
        prevEl: $container.find('.swiper-button-prev')
      },
      pagination: {
        el: $container.find('.swiper-pagination'),
        type: 'bullets'
      }
    });
  };

  var initTest = function initTest() {
    $('#js-result-knob').knob({
      readOnly: true,
      height: 180,
      width: 180,
      displayInput: false,
      fgColor: '#12ce66',
      bgColor: '#e0e7ec',
      thickness: 0.1
    });

    $('#js-record').on('click', function onClick() {
      var $this = $(this);
      $this.removeClass('btn-info').addClass('active btn-success');

      setTimeout(function () {
        window.location.href = './test-2.html';
      }, 2000);
    });
  };

  var init = function init() {
    /* Fix IE */
    utils.fixIE();

    initCounterUp();
    initTestimonial();
    initTest();
  };

  return {
    init: init
  };
}();

$(document).ready(function () {
  window.elsaScript.init();
});