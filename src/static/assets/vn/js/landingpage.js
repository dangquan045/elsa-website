
$(document).ready(function () {
    $('#btn-submit').on('click', function () {
        var msg_error = ''
        var phone = $('#mobile').val()
        var name = $('#name').val()
        var email = $('#email').val()
        let err_html_messages = {
            'empty_name': '<p>- Vui lòng nhập tên</p>',
            'max_name': '<p>- Vui lòng nhập tên ngắn hơn 80 kí tự</p>',
            "wrong_phone_format": '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>',
            'wrong_email_format': '<p>- Vui lòng nhập đúng định dạng email</p>'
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
                        $('#elsa-form').submit();
                    } else {
                        for (let key in results.message) {
                            msg_error += err_html_messages[results.message[key]];
                        }
                        var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
                        $('#msg-err').html(html_error);
                        $this.button('reset');
                    }
                    
                } else {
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
    }
     $('#membership').val(membership);
    $('html,body').animate({
        scrollTop: $("#register-form").offset().top + 300
    }, 'slow');
}