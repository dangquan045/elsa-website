/*!
 * elsa-speak
 * 
 * 
 * @author Hung Pham Do
 * @version 2.0.0
 * Copyright 2018. MIT licensed.
 */'use strict';

$(document).ready(function () {
  $('.else-list-question li').click(function () {
    var id_answer = $(this).data('id');
    $('.else-list-question li').removeClass('active');
    $(this).addClass('active');
    $('.elsa-answer div').hide();
    $('.elsa-answer #' + id_answer + '').show();
  });

  $(".else-list-question").find("a").click(function (e) {
    e.preventDefault();
    var section = $('.elsa-answer');
    $("html, body").animate({ scrollTop: $(section).offset().top - 60 }, 'slow');
  });
});