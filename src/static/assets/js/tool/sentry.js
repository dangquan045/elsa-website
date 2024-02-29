(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "/wp-content/themes/elsatheme/pages/assets/js/sentry-browser.js?v=0.1";
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'sentry-script'));