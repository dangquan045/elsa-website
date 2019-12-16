var loadPlanets = function () {
    var el = document.querySelectorAll('.p1, .p2, .p3, .p4, .p5, .phone, .elsa-ielts, h1, .button, .google-play');
    for (var i = 0; i < el.length; i++) {
        el[i].classList.add('show');
    }
}
var loader = function () {
    var loader = document.querySelector('.loader');
    loader.classList.add('hide')
}
setTimeout(() => {
    loader()
    loadPlanets();
}, 1000);

// var loadSliderMobile = (function () {
//     var width = $(window).width();
//     if (width <= 640) {
//         $('.slider').slick({
//             dots: true,
//             arrows: false
//         });
//     }
// })();

var scrollTo = (function () {
    var btn = $('.button');

    btn.on('click', moveTo);

    function moveTo() {
        $('html, body').animate({
            scrollTop: $("#prizes").offset().top
        }, 600);
    }
})();