/*!
 * elsa-speak
 * 
 * 
 * @author Hung Pham Do
 * @version 2.0.0
 * Copyright 2018. MIT licensed.
 */'use strict';

$(document).ready(function () {
  $('.upload_cv input[type="file"]').on('change', function () {
    var fileName = $(this).val().split('\\').pop();
    $('.upload_cv label span').html(fileName);
  });
  $('.up_loadportfolio input[type="file"]').on('change', function () {
    var fileName = $(this).val().split('\\').pop();
    $('.up_loadportfolio label span').html(fileName);
  });

  $('.btn-view-job').on('click', function () {
    $('.elsa-positions-career').addClass('is_open');
    var job_id = $(this).data('id');
    var job_title = $(this).data('title');
    $('.list-job a').removeClass('active');
    $('.list-job a.' + job_title + '').addClass('active');
    $('.elsa-section-form > div').hide();
    $('.elsa-section-form #' + job_id + '').show();

    var section = $('.elsa-section-form');
    $("html, body").animate({ scrollTop: $(section).offset().top - 60 }, 'slow');
  });

  $('.back_list_job').on('click', function () {
    $('.elsa-positions-career').removeClass('is_open');
  });

  $('.list-job a').on('click', function () {
    var job_id = $(this).data('id');
    $('.list-job a').removeClass('active');
    $(this).addClass('active');
    $('.elsa-section-form >div').hide();
    $('.elsa-section-form #' + job_id + '').show();

    var section = $('.elsa-section-form');
    $("html, body").animate({ scrollTop: $(section).offset().top - 60 }, 'slow');
  });
});