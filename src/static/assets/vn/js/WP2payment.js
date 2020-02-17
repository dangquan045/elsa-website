$( document ).ready(function() {
    var urlPaymentRedirect = "https://elsaspeak.com/quantity-payment?"
    var lead_source = $("#lead_source").val();
    var lifetime_membership = $("#lifetime_membership").val();
    var quantity_lifetime = $("#quantity_lifetime").val();
    var oneyear_membership = $("#one_year_credit").val();
    var quantity_oneyear = $("#quantity_oneyear").val();
    var member_quantity = {};
    if (lifetime_membership)
        member_quantity[lifetime_membership] = quantity_lifetime;
    if (oneyear_membership)
        member_quantity[oneyear_membership] = quantity_oneyear;
    var urlParams = new URLSearchParams(window.location.search);
    
    $("#ordernow").click(function(){
        document.location.href = urlPaymentRedirect + "lead_source=" + lead_source + "&member_quantity=" + JSON.stringify(member_quantity) + "&" + urlParams
    })
});