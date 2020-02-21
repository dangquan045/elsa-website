$( document ).ready(function() {
    var urlPaymentRedirect = "https://elsaspeak.com/quantity-payment?"
    var lead_source = $(".elsa_payment").attr("lead_source");
    var member_quantity = {};
    if ($(".elsa_payment").attr("lifetime_membership"))
        member_quantity["lifetime_membership"] = $(".elsa_payment").attr("lifetime_membership");
    if ($(".elsa_payment").attr("one_year_credit"))
        member_quantity["one_year_credit"] = $(".elsa_payment").attr("one_year_credit");
    var urlParams = new URLSearchParams(window.location.search);
    
    $(".elsa_payment").find( "a" ).click(function(){
        document.location.href = urlPaymentRedirect + "lead_source=" + lead_source + "&member_quantity=" + JSON.stringify(member_quantity) + "&" + urlParams
    })
});