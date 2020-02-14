
$( document ).ready(function() {
    var urlPaymentRedirect = "https://elsaspeak.com/quantity-payment?"    
    var urlParams = new URLSearchParams(window.location.search);
    
    $("#ordernow").click(function(){
        document.location.href = urlPaymentRedirect + urlParams
    })
 });