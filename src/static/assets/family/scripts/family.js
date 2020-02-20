var family = {};
family.errors = '';

family.scrollTo = function (id) {
    if (id){
     $("html, body").animate({ scrollTop: $('#'+id).offset().top }, 1000);
    }
}

family.changePlan = function (plan) {
    $('a.active').removeClass('active');
    $(this).addClass('active');
    if(plan === 1){
        $('a[for=one_year]').addClass('active');
        $('#membership').val('one_year_credit');
    }else{
        $('a[for=life_time]').addClass('active');
        $('#membership').val('lifetime_membership');
    }
}
family.submit = function () {
    var email = $('#email').val();
    family.errors = '';
    if($('#name').val() === ''){
        family.errors += '<li>Vui lòng điền tên đăng nhập</li>';
    }

    if($('#name').val().length > 80){
        family.errors += '<li>Vui lòng điền tên ít hơn 80 kí tự</li>';
    }

    if(!family.isPhoneValid($('#phone').val())){
        family.errors += '<li>Vui lòng điền đúng định dạng số điện thoại</li>';
    }

    if(!(family.isEmailValid(email))){
        family.errors += '<li>Vui lòng điền đúng định dạng email</li>';
    }
    if(family.errors){
        $('#error').show();
        $('#error ul').html(family.errors);
        return;
    }
    $('#register-form').submit();
}
family.isEmailValid = function(email) {
    var reg = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,24}))$/
    return (email == "")? "" : (reg.test(email)) ? true : false;
}
family.isPhoneValid = function(phone) {
    var reg = /^0([3,5,7,8,9])([0-9]{8})$/;
    return (phone == "")? "" : (reg.test(phone)) ? true : false;
}