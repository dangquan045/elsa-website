// Require jquery.js
function check_payment(phone, name, success_callback, fail_callback) {
    let msg_error = ""
    let err_html_messages = {
        'empty_name': '<p>- Vui lòng nhập tên</p>',
        'max_name': '<p>- Vui lòng nhập tên ngắn hơn 80 kí tự</p>',
        "wrong_phone_format": '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>',
        'wrong_email_format': '<p>- Vui lòng nhập đúng định dạng email</p>'
    };
    $.ajax({
        type: "GET",
        url: '/check-payment',
        data: {
            phone: phone,
            name: name
        },
        dataType: 'json',
        success: function (results) {
            if (results.can_payment) {
                if(results.validate_status) {
                    success_callback();
                } else {
                    for (let key in results.message) {
                        msg_error += err_html_messages[results.message[key]];
                    }
                    var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
                    $('#msg-err').html(html_error);
                }
            } else {
                fail_callback();
            }
        }
    });
}