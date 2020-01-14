validate = function (name, phone, email) {
    var msg_error = ''

    if (!isPhoneValid(phone)) {
        msg_error += '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>'
    }
    if (!name) {
        msg_error += '<p>- Vui lòng nhập tên</p>'
    }
    if (!validateEmail(email)) {
        msg_error += '<p>- Vui lòng nhập đúng định dạng email</p>'
    }
    console.log('hhhhh')
    if (msg_error) {
        console.log('hhhhh')
        var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
        $('#msg-err').html(html_error);
        return false
    }
    $('#msg-err').html('');
    return true;
};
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
    if (phone != '') {
		if (phone.length == 10) {
			if (phone.match(/^\d{10}/)) {
				flag = true;
			}
		} else if (phone.length == 11) {
			if (phone.match(/^\d{11}/)) {
				flag = true;
			}
		}
	}
	return flag;
}