const logs = {};
logs.send = function (message) {

}
function setCookie(cname, cvalue, exdays) {
    var d = new Date();
    d.setTime(d.getTime() + (exdays*24*60*60*1000));
    var expires = "expires="+ d.toUTCString();
    document.cookie = cname + "=" + cvalue + ";" + expires + ";path=/";
}

function getCookie(cname) {
    var name = cname + "=";
    var decodedCookie = decodeURIComponent(document.cookie);
    var ca = decodedCookie.split(';');
    for(var i = 0; i <ca.length; i++) {
      var c = ca[i];
      while (c.charAt(0) == ' ') {
        c = c.substring(1);
      }
      if (c.indexOf(name) == 0) {
        return c.substring(name.length, c.length);
      }
    }
    return "";
}

var cookieExdays = 365;
var newPricePages = ['/promo/new-package', '/vi/promo/new-package']
// var oldPricePages = ['/vn']
var excludePages = ['/vn-special', '/appspecial', '/emailspecial', '/holidayspecial', '/welcomespecial',
'/promo/appspecial', '/promo/emailspecial', '/promo/holidayspecial', '/promo/welcomespecial',
'/vi/promo/appspecial', '/vi/promo/emailspecial', '/vi/promo/holidayspecial', '/vi/promo/welcomespecial']
var trustedHostName = ['elsaspeak.com', 'blog.elsaspeak.com', '0.0.0.0']
function checkCookie() {
    var pathname  = window.location.pathname;
    if (excludePages.includes(pathname)) return;
    var search = window.location.search;
    var page = getCookie("pathname");
    var queryString = getCookie("search") || search;
    if (page != "") {
        var changed = pathname != page;
        var isCurrentNewPrice = newPricePages.includes(pathname);
        var isHistoryNewPrice = newPricePages.includes(page);
        if (changed) { 
            //1 If the user visit LP /new-packge then visit another LP, we should redirect the user back to LP /new-package.
            //2 If the user visit any LP except /new-package then visit LP /new-package, we should redirect the user back to previous LP.
            if (isCurrentNewPrice && !isHistoryNewPrice) {  // curent page is new-prices-page (case 2)
                window.location.replace("https://elsaspeak.com" + page + queryString);
            } else if (!isCurrentNewPrice && isHistoryNewPrice) {  // historical page is new-prices-page  (case 1)
                window.location.replace("https://elsaspeak.com" + page + queryString);
            }
        }
    } else {
        var hostname = window.location.hostname;
        if (trustedHostName.includes(hostname)) {
            setCookie("pathname", pathname, cookieExdays);
            setCookie("search", search, cookieExdays);
            setCookie("hostname", hostname, cookieExdays);
        }
        
    }
}
// checkCookie()
