resetPassword = {}
resetPassword.hash = ''

resetPassword.submitReset = function () {
    const passwordInput = $("#newPassword").val();
    const confirmPassword = $("#confirmPassword").val();
    const invalid_msg = "Password must contain at least 8 characters, at least one uppercase character and at least one number or one special character @!&#34;#$&#37;&'()*+,-./:;<=>?";
    let msg = '';
    if ((passwordInput).search(/^(?=.*[A-Z])(?=.*[0-9(@^!"#$%&'()*+,-./:;<=>?])(?=\S+$).{8,}$/) == -1) {
        msg = invalid_msg;
        resetPassword.showError(true, msg);
    } else if (passwordInput !== confirmPassword) {
        msg = "Password don't match.";
        resetPassword.showError(true, msg);
    } else {
        resetPassword.showError();
        $.ajax({
            type: "POST",
            data: {
                password: passwordInput
            },
            statusCode: {
                404: function () {
                    msg = "Invalid link.";
                    resetPassword.showError(true, msg);
                },
                400: function () {
                    msg = "Missing password and/or hash.";
                    resetPassword.showError(true, msg);
                },
                422: function () {
                    msg = invalid_msg;
                    resetPassword.showError(true, msg);
                },
                200: function () {
                    let url = new URL(window.location.href);
                    let redirect_url = url.searchParams.get("redirect_url") || '/login';
                    $('#login-screen').html(new EJS({url: '/assets/v2/tpl/resetpass.ejs?v=20240815'}).render({url: redirect_url}));
                },
                500: function (event) {
                    const newDoc = document.open("text/html", "replace");
                    newDoc.write(event.responseText);
                    newDoc.close();
                }
            }
        });
    }
}
resetPassword.showError = function (isShowError = false, msg = '') {
    const errorBox = $("#error");
    errorBox.html(msg);
    errorBox.hide();
    if (isShowError) {
        errorBox.show();
    }
}
$(document).ready(function () {
    $('.alert-danger').hide();
    resetPassword.hash = $('.hash').val();
    $('.js-toggle-password').on('click', function(e) {
        $(this).toggleClass('show');
        const formInput = $(this).closest('.form-input');
        const input = formInput.find('input');
        if( $(input).attr('type') == 'password' ) {
            $(input).attr('type', 'text');
        } else {
            $(input).attr('type', 'password');
        }
    })
});
