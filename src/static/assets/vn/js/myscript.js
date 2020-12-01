$(document).ready(function () {
    $('.partner').owlCarousel({
        loop: true,
        margin: 0,
        padding: 10,
        responsiveClass: true,
        responsive: {
            320: {
                items: 2,
                nav: false
            },
            600: {
                items: 2,
                nav: false
            },
            1000: {
                items: 4,
                nav: false,
                loop: false
            }
        }
    });

    $('.customer').owlCarousel({
        loop: true,
        margin: 0,
        padding: 10,
        items: 1,
        nav: true,
        responsiveClass: true,
        responsive: {
            320: {
                items: 1
            }
        }
    });

    $('.loop').owlCarousel({
        items: 3,
        loop: true,
        responsive: {
            320: {
                items: 1
            },
            600: {
                items: 3
            }
        }
    });
    $(".scrollToDangKy").click(function () {
        $('html,body').animate({scrollTop: $("#dangki").offset().top - 310}, 'slow');
    });
    $('#load').on('click', function () {
        let current_lang = $('input[name="language_current"]').val()
        var msg_error = ''
        var phone = $('#mobile').val()
        var name = $('#name').val()
        var email = $('#email').val()
        let err_html_messages = {
            'empty_name': current_lang == 'en' ? '<p>- Please enter your name</p>' : '<p>- Vui lòng nhập tên</p>',
            'max_name': current_lang == 'en' ? '<p>- Please enter your name less than 80 characters</p>' : '<p>- Vui lòng nhập tên ngắn hơn 80 kí tự</p>',
            "wrong_phone_format": current_lang == 'en' ? '<p>- Please enter your phone</p>' : '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>',
            'wrong_email_format': current_lang == 'en' ? '<p>- Please enter right format email</p>' : '<p>- Vui lòng nhập đúng định dạng email</p>'
        };
        if (!isPhoneValid(phone)) {
            msg_error += err_html_messages['wrong_phone_format']
        }
        if (!name) {
            msg_error += err_html_messages['empty_name']
        }
        if(name.length > 80) {
            msg_error += err_html_messages['max_name']
        }
        if (!validateEmail(email)) {
            msg_error += err_html_messages['wrong_email_format']
        }
        if (msg_error) {
            var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
            $('#msg-err').html(html_error);
            return
        }
        $('#msg-err').html('');
        var $this = $(this);
        $this.button('loading');

        $.ajax({
            type: "GET",
            url: '/check-payment',
            data: {phone: phone, name: name},
            dataType: 'json',
            success: function (results) {
                if (results.can_payment) {
                    if(results.validate_status) {
                        $('#payment-form').submit();
                    } else {
                        for (let key in results.message) {
                            msg_error += err_html_messages[results.message[key]];
                        }
                        var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
                        $('#msg-err').html(html_error);
                        $this.button('reset');
                    }
                } else {
                    // TODO: get crm_id (update crm package) and redirect user to link payment or payment-lead
                    var html_error = '<div class="alert alert-success">' +
                        'Đăng ký thành công!' +
                        '</div>';
                    $('#msg-err').html(html_error);
                    setTimeout(function () {
                        $this.button('reset');
                    }, 5 * 60 * 1000);
                }
            }
        });
    });

    $("#submit_lead").click(function(event){
        event.preventDefault();
        var msg_error = ''
        let current_lang = $('input[name="language_current"]').val()
        var email = $('#email').val()
        let err_html_messages = {
            'wrong_email_format': current_lang == 'en' ? '<p>- Please enter right format email</p>' : '<p>- Vui lòng nhập đúng định dạng email</p>'
        };
        if (!validateEmail(email)) {
            msg_error += err_html_messages['wrong_email_format']
        }
        if (msg_error) {
            var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
            $('#msg-err').html(html_error);
            return
        }
        $('#msg-err').html('');
		var $this = $(this);
        $this.button('loading');
        saveLeadGlobal(email);
	})
})
function validateEmail(email) {
    var re = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
    return re.test(String(email).toLowerCase());
}

function isPhoneValid(phone) {
    var flag = false;
    phone = phone.replace('(+84)', '0');
    phone = phone.replace('+84', '0');
    phone = phone.replace('0084', '0');
    phone = phone.replace(/ /g, '');
    if (phone !== '') {
        if (phone.length === 10) {
            flag = true;
        }
    }
    return flag;
}


function selectMembership(package) {
    var membership = 'lifetime_membership';
    if(package === 'one_year'){
        membership = 'one_year_credit';
    } else if(package === 'six_months'){
        membership = 'six_months_credit';
    } else if(package === 'three_months'){
        membership = 'three_months_credit';
    } else if(package === 'one_month'){
        membership = 'one_month_credit';
    } else if(package === 'two_years'){
        membership = 'two_years_credit';
    }
    let map = {
        'lifetime_membership': 'life_time',
        'one_year_credit': 'one_year',
        'six_months_credit': 'six_months',
        'three_months_credit': 'three_months',
        'one_month_credit': 'one_month',
        'two_years_credit': 'two_years',
    }
    if (package in map) membership = package;
    $('#membership').val(membership);
    $('input[name="package_current"]').val(package);
    // $('html,body').animate({
    //     scrollTop: $("#register-form").offset().top + 300 + 360
    // }, 'slow');
}

let saveLeadGlobal = function(email) {
    //next step
    let information = {
        email: email,
        membership: $('input[name="membership"]').val(),
        discount_code: $('input[name="discount_code"]').val(),
        lead_source: $('input[name="lead_source"]').val(),
        search: $('input[name="search"]').val(),
        language_current: $('input[name="language_current"]').val(),
        currency: $('input[name="currency"]').val(),
    };
    $.ajax({
        type: "POST",
        url: '/payment/ajax-global-lead',
        data: information,
        dataType: 'json',
        success: function (result) {
            $("#submit_lead").button('reset');
            if (result.record_id) {
                $('#crm_id').val(result.record_id);
                paypal($('input[name="package_current"]').val());
            }else{
                var html_error = '<div class="alert alert-danger">' +
                        'Register Unsuccessful' +
                        '</div>';
                    $('#msg-err').html(html_error);
                    setTimeout(function () {
                        $("#submit_lead").button('reset');
                    }, 5 * 60 * 1000);
            }
        }
    });
}
