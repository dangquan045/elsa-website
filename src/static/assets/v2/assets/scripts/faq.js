$( document ).ready(function() {
    $('.elsa-faq-content').show();
    if(window.location.hash) {
       faq.changeHash()
    } else {
      faq.showFaq('start');
    }
});
$(window).on('hashchange', function() {
    faq.changeHash()
});
faq = {};
faq.showFaq = function (faq) {
    $('.btn-category').removeClass('active');
    $('.btn-for-'+faq).addClass('active');
    $('.question').hide();
    $('.answer').hide();
    $('.for-'+faq).show();
    $('li[data-id="'+faq+'-support-1"] a').click();
}

faq.openAnswer = function (faq, id) {
    $('.btn-category').removeClass('active');
    var elmBtn = $('.btn-for-'+faq);
    elmBtn.addClass('active');
    elmBtn.click();
    $('li[data-id="'+faq+'-support-'+id+'"] a').click();
};

faq.changeHash = function () {
     var hash = window.location.hash.substring(1);
        if(hash === 'payment'){
            faq.openAnswer('start', 5)
        }else{
            faq.showFaq('learn')
        }
}