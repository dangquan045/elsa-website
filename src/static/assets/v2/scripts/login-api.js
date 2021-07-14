window.fbAsyncInit = function () {
    FB.init({
        appId: '817185751731429',
        cookie: true, // enable cookies to allow the server to access
        // the session
        xfbml: true, // parse social plugins on this page
        version: 'v2.4' // use graph api version 2.5
    });
};

function checkLoginState(type) {
    // prompt user to login via facebook
    FB.login(function (response) {
        if (response.authResponse) {
            processResponse(response, type);
        } else {
            console.log('User cancelled login or did not fully authorize.');
        }
    }, {
        scope: 'email'
    });
}

// Load the SDK asynchronously
(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "//connect.facebook.net/en_US/sdk.js";
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'facebook-jssdk'));

// Add access token as hidden fields, submit forms to backend
function processResponse(response, type) {

    document.getElementById('fb_login_token').value = response.authResponse.accessToken;
    document.getElementById('fb_signup_token').value = response.authResponse.accessToken;

    FB.api('/me', function (response) {
        if (type === "login") {
            document.getElementById("fb_login").submit();
            fbSubmitloginForm(response.authResponse.accessToken);
        } else if (type === "signup") {
            document.getElementById("fb_signup").submit();
            fbSubmitSignupForm(response.authResponse.accessToken);
        }
    });
}


function submitGetTokenRequest(type, url, data, email) {
    setLoadingStatus(true);
    $.ajax({
        type: "POST",
        url: url,
        data: data,
        success: function (response) {
            setLoadingStatus(false);

            saveSessionInfo(response.session_token, email);
            afterLoginCallback();
        },
        contentType: 'application/json',
        error: function (jqXHR, textStatus, errorMessage) {
            setLoadingStatus(false);
            if (jqXHR.responseJSON && jqXHR.responseJSON.msg) {
                showLoginMessageModal(type, jqXHR.responseJSON.msg)

            }
        }
    });
}

function fbSubmitSignupForm(facebook_token) {
    submitGetTokenRequest("signup", "/api/signup", JSON.stringify({
        password: '',
        username: '',
        email: '',
        type: 'fb_signup',
        finish_onboard: false,
        facebook_token: facebook_token,
        server: '',
    }), '')
}

function fbSubmitloginForm(facebook_token) {
    submitGetTokenRequest("login", "/api/login", JSON.stringify({
        password: '',
        username: '',
        email: '',
        type: 'fb_login',
        finish_onboard: false,
        facebook_token: facebook_token,
        server: '',
    }), '')
}

function isUppercase(str) {
    return str == str.toLowerCase() && str != str.toUpperCase();
}


function isLowerCase(str) {
    return str == str.toLowerCase() && str != str.toUpperCase();
}

jQuery.validator.addMethod("special_password", function (value, element) {
    return this.optional(element) || /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$/i.test(value);
}, "The password must contain at least eight characters, at least one number and both lower and uppercase letters");

jQuery.validator.addMethod("notContainEmailPart", function (value, element, param) {
    if (this.optional(element)) {
        return this.optional(element);
    }
    var parts = [];
    var length = param.length;
    var target = $(param.target).val();
    for (var startPos = 0; startPos <= target.length - length; startPos++) {
        parts.push(target.substr(startPos, length));
    }
    var checked = true;
    if (target.split("@").length > 0) {
        if (value.includes(target.split("@")[0])) {
            checked = false;
        }
    }
    for (var i = 0; i < parts.length && checked; i++) {
        if (value.includes(parts[i])) {
            checked = false;
        }
    }
    return checked;
}, "The password can not contain any part of you provided email address.");

var saveSessionInfo = function (sessionToken, email) {
    window.session_token = sessionToken
    var object = { value: sessionToken, email: email, timestamp: new Date().getTime() }
    localStorage.setItem("session_token", JSON.stringify(object));
}

var getSessionInfo = function () {
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        var dateString = object.timestamp;
        var now = new Date().getTime();
        if (now - dateString > 15 * 60000)
        //if (now - dateString > 1000)
        {
            return null;
        }
        return object.value;
    } else {
        return null;
    }
}

var getSessionToken = function () {
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        var dateString = object.timestamp;
        var now = new Date().getTime();
        if (now - dateString > 15 * 60000)
        //if (now - dateString > 1000)
        {
            return null;
        }
        if (object.value) {
            return object.value;
        } else {
            return ''
        }
    } else {
        return null;
    }
}

var getSessionEmail = function () {
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        var dateString = object.timestamp;
        var now = new Date().getTime();
        if (now - dateString > 15 * 60000)
        //if (now - dateString > 1000)
        {
            return null;
        }
        if (object.email) {
            return object.email;
        } else {
            return ''
        }

    } else {
        return null;
    }
}

var getSessionEmailOrEmailPaymentForm = function () {
    var email_payment_form_val = $("#email").val();
    var email_payment_form = email_payment_form_val ? email_payment_form_val : null;
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        var dateString = object.timestamp;
        var now = new Date().getTime();
        if (now - dateString > 15 * 60000)
        //if (now - dateString > 1000)
        {
            return email_payment_form;
        }
        if (object.email) {
            return object.email;
        } else {
            return email_payment_form
        }

    } else {
        return email_payment_form;
    }
}






var showLoginMessageModal = function (type, message) {
    if (type == "login") {
        $('#login-error').show();
        $('#login-error').text(message);
        setTimeout(function () {
            $("#login-error").fadeOut(1500);
        }, 4000);
    } else if (type == "signup") {
        $('#signup-error').show();
        $('#signup-error').text(message);
        setTimeout(function () {
            $("#signup-error").fadeOut(1500);
        }, 4000);
    }

}

$("document").ready(function () {
    $("#signup-form").validate({
        rules: {
            username: {
                required: true,
                normalizer: function (value) {
                    return $.trim(value);
                }
            },
            password: {
                required: true,
                minlength: 8,
                special_password: true,
                notContainEmailPart: {
                    target: "#signup_email",
                    length: 5
                },
                normalizer: function (value) {
                    return $.trim(value);
                }
            },
            email: {
                required: true,
                email: true
            },
            confirm_password: {
                equalTo: "#signup_password"
            }
        },
        errorElement: "em",
        errorPlacement: function (error, element) {
            error.addClass("invalid-tooltip");
            error.insertAfter(element);
        },
        success: function (label, element) {
            $(element).addClass("is-valid").removeClass("is-invalid");
            $(label).remove();
        },
        highlight: function (element, errorClass, validClass) {
            $(element).addClass("is-invalid"); //.removeClass( "is-invalid" );
        },
        unhighlight: function (element, errorClass, validClass) {
            $(element).removeClass("is-invalid"); //addClass( "is-invalid" )
        }
    });

    $("#login-form").validate({
        rules: {
            password: {
                required: true,
                minlength: 8,
                normalizer: function (value) {
                    return $.trim(value);
                }
            },
            email: {
                required: true,
                email: true
            },
        },
        errorElement: "em",
        errorPlacement: function (error, element) {
            error.addClass("invalid-tooltip");
            error.insertAfter(element);
        },
        success: function (label, element) {
            $(element).addClass("is-valid").removeClass("is-invalid");
            $(label).remove();
        },
        highlight: function (element, errorClass, validClass) {
            $(element).addClass("is-invalid"); //.removeClass( "is-invalid" );
        },
        unhighlight: function (element, errorClass, validClass) {
            $(element).removeClass("is-invalid"); //addClass( "is-invalid" )
        }
    });


    $('#signup-btn').click(function (event) {
        event.preventDefault();
        const email = document.getElementById('login_email').value;
        if ($("#signup-form").valid()) {
            submitGetTokenRequest("signup", "/api/signup", JSON.stringify({
                password: document.getElementById('signup_password').value,
                username: document.getElementById('signup_username').value,
                email: document.getElementById('signup_email').value,
                type: 'signup',
                finish_onboard: false,
                facebook_token: '',
                server: '',
            }), document.getElementById('signup_email').value);
            $('#email').val(email);
        }
    });


    $('#login-btn').click(function (event) {
        event.preventDefault();
        const email = document.getElementById('login_email').value;
        if ($("#login-form").valid()) {
            submitGetTokenRequest("login", "/api/login", JSON.stringify({
                password: document.getElementById('login_password').value,
                username: '',
                email: document.getElementById('login_email').value,
                type: 'login',
                finish_onboard: false,
                facebook_token: '',
                server: '',
            }), document.getElementById('login_email').value);
            $('#email').val(email);
        }
    });

    $(".select-plan").on("click", showLoginModal);
    $('#change2-login-btn').click(function (event) {
        event.preventDefault();
        $('#js-elsa-signup-container').hide();
        $('#js-elsa-login-container').show();
    });

    $('#change2-signup-btn').click(function (event) {
        event.preventDefault();
        $('#js-elsa-login-container').hide();
        $('#js-elsa-signup-container').show();
    });
});