resetPassword = {}
resetPassword.hash = ''

resetPassword.submitReset = function () {
    const passwordInput = $("#newPassword").val();
    const confirmPassword = $("#confirmPassword").val();
    let msg = '';
    if ((passwordInput).search(/^[^ \n\t]{6,}$/) == -1) {
        msg = "The password must have at least 6 characters.";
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
                    msg = "Password must contain at least 8 characters, at least one uppercase letter and at least one special character !\"#$%&'()*+,-./:;<=>?";
                    resetPassword.showError(true, msg);
                },
                200: function () {
                    let url = new URL(window.location.href);
                    let redirect_url = url.searchParams.get("redirect_url") || '/login';
                    $('#login-screen').html(new EJS({url: '/assets/v2/tpl/resetpass.ejs?v=1.0.0'}).render({url: redirect_url}));
                },
                500: function (event) {
                    var newDoc = document.open("text/html", "replace");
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
});
