(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "/wp-content/themes/elsatheme/pages/assets/js/sentry-browser.js?v=0.1";
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'sentry-script'));
var widget1;
var widget2;
var widget3;
var widget4;
var widget5;
var widget6;
var widget7;
var widget8;
var sitekey = '6LdEoIQbAAAAAK_VnAw-BhV3n6EF3oatoFcPgvTW';
function slog(level, message) {
    try {
        if (!window.clog) return;
        window.clog(level, message);
    } catch (error) {
        // Do nothing
    }
    
}
var widgets  = {
    widget1, widget2, widget3, widget4, widget5, widget6, widget7, widget8
}
const issueWidgets  = {}
var reset_captcha = 0;
var check_captcha_ready = function(widget) {
    if (issueWidgets[widget] > 1) return alertCaptchaIssueAndRetry(widget);
    return true;
}
var resetCaptchaWidget = (widget) => {
    if (!issueWidgets[widget]) {
        issueWidgets[widget] = 1;
        grecaptcha.reset(widgets[widget]);
        reset_captcha += 1;
        // if (reset_captcha < 1) alert('Checking your connection. Please try again!')
    } else {
        issueWidgets[widget] += 1;
        if (reset_captcha == 1) slog('error', 'Captcha issue')
    }
}
var alertCaptchaIssueAndRetry =  function(widget=null) {
    alert('Please check your connection!')
    if (widget) {
        issueWidgets[widget] = 0;
        resetCaptchaWidget(widget);
    }
    return false;
}
var onloadCallback = function () {
    var element1 = document.getElementById('RecaptchaField1');
    if (element1 != null) {
        widget1 = grecaptcha.render('RecaptchaField1', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': onSubmitLogin,
            'error-callback': () => resetCaptchaWidget('widget1'),
            'expired-callback': () => resetCaptchaWidget('widget1')
        });
    }
    var element2 = document.getElementById('RecaptchaField2');
    if (element2 != null) {
        widget2 = grecaptcha.render('RecaptchaField2', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': onSubmitSignUp,
            'error-callback': () => resetCaptchaWidget('widget2'),
            'expired-callback': () => resetCaptchaWidget('widget2')
        });
    }
    var element3 = document.getElementById('RecaptchaField3');
    if (element3 != null) {
        try {
            widget3 = grecaptcha.render('RecaptchaField3', {
                'sitekey': sitekey,
                'size': "invisible",
                'callback': fbSubmitloginForm,
                'error-callback': () => resetCaptchaWidget('widget3'),
                'expired-callback': () => resetCaptchaWidget('widget3')
            });
        } catch (err) {
            slog('error', err.message);
        }
        
    } else {
        slog('error', 'RecaptchaField3 is null');
    }
    var element4 = document.getElementById('RecaptchaField4');
    if (element4 != null) {
        widget4 = grecaptcha.render('RecaptchaField4', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': fbSubmitSignupForm,
            'error-callback': () => resetCaptchaWidget('widget4'),
            'expired-callback': () => resetCaptchaWidget('widget4')
        });
    }
    var element5 = document.getElementById('RecaptchaField5');
    if (element5 != null) {
        widget5 = grecaptcha.render('RecaptchaField5', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': googleSubmitLoginForm,
            'error-callback': () => resetCaptchaWidget('widget5'),
            'expired-callback': () => resetCaptchaWidget('widget5')
        });
    }
    var element6 = document.getElementById('RecaptchaField6');
    if (element6 != null) {
        widget6 = grecaptcha.render('RecaptchaField6', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': googleSubmitSignupForm,
            'error-callback': () => resetCaptchaWidget('widget6'),
            'expired-callback': () => resetCaptchaWidget('widget6')
        });
    }
    var element7 = document.getElementById('RecaptchaField7');
    if (element7 != null) {
        widget7 = grecaptcha.render('RecaptchaField7', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': appleSubmitLoginForm,
            'error-callback': () => resetCaptchaWidget('widget7'),
            'expired-callback': () => resetCaptchaWidget('widget7')
        });
    }
    var element8 = document.getElementById('RecaptchaField8');
    if (element8 != null) {
        widget8 = grecaptcha.render('RecaptchaField8', {
            'sitekey': sitekey,
            'size': "invisible",
            'callback': appleSubmitSignupForm,
            'error-callback': () => resetCaptchaWidget('widget8'),
            'expired-callback': () => resetCaptchaWidget('widget8')
        });
    }
    widgets  = {
        widget1, widget2, widget3, widget4, widget5, widget6, widget7, widget8
    }
};

function renderLoginRecaptcha() {
    if (typeof grecaptcha !== 'undefined' && typeof widget1 !== 'undefined') {
        grecaptcha.reset(widget1);
    }
}

window.onload = function () {
    if (window.jQuery) {
        // jQuery is loaded
        jQuery.validator.addMethod("special_password", function (value, element) {
            return this.optional(element) || /^(?=.*[A-Z])(?=.*[0-9(@^!"#$%&'()*+,-./:;<=>?])(?=\S+$).{8,}$/.test(value);
        }, special_password_validate_msg);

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
    }
}

/* Try to handle Instagram Inapp issue: facebook popup can not be opened */
window.isInstagram = function () {
    try {
        var ua = navigator.userAgent || navigator.vendor || window.opera;
        return (ua.indexOf('Instagram') > -1) ? true : false;
    } catch (error) {
        // Do nothing
    }
    return false;
}

function manualFacebookLogin(type) {
    let query_string_obj = getQueryString()
    if (query_string_obj.access_token) {
        response = {authResponse: {accessToken: query_string_obj.access_token}}
        processResponse(response, type);
    } else {
        let app_id = '817185751731429';
        let redirect_uri = window.location.href;  // facebook redirect uri must be set on Facebook app -> can not use this flow for now
        window.location = `https://www.facebook.com/v15.0/dialog/oauth?client_id=${app_id}&redirect_uri=${redirect_uri}&response_type=token`;
    }
}
var _try_insta = false;
function checkLoginState(type) {
    // prompt user to login via facebook
    if(!fbInit) fbAsyncInit();
    if (window.isInstagram()) {
        // manualFacebookLogin(type)
        FB.getLoginStatus(function (response) {
            slog('critical', 'Check login status: ' + JSON.stringify(response));
            if (response.status !== 'connected') {
                FB.login(function (response) {
                    _try_insta = true;
                    slog('critical', 'Login response: ' + JSON.stringify(response));
                    if (response.authResponse) {
                        processResponse(response, type);
                    } else {
                        console.log('User cancelled login or did not fully authorize.');
                        slog('error', 'User cancelled login or did not fully authorize: ' + JSON.stringify(response));
                    }
                }, {
                    scope: 'email'
                });
                setTimeout(() => {
                    if (!_try_insta) {
                        let message = "Can not login? Instagram's in-app browser may not support Facebook signup/login. Please open this page on another browser (Chrome/Firefox/Safari/Edge ...).";
                        showLoginMessageModal(type, message);
                    } 
                }, 5000);
            } else {
                _try_insta = true;
                processResponse(response, type);
            }
        });
    } else {
        FB.getLoginStatus(function (response) {
            if (response.status !== 'connected') {
                FB.login(function (response) {
                    if (response.authResponse) {
                        processResponse(response, type);
                    } else {
                        console.log('User cancelled login or did not fully authorize.');
                        slog('error', 'User cancelled login or did not fully authorize: ' + JSON.stringify(response));
                    }
                }, {
                    scope: 'email'
                });
            } else {
                processResponse(response, type);
            }
        });
    }
}
/* End: Try to handle Instagram Inapp issue: facebook popup can not be opened */

// Load the SDK asynchronously
setLoadingStatus(true);
var firebaseInit = false;
var fbInit = false;
var appleInit = false;
var allInit = false;
var firebaseConfig = {
    apiKey: 'AIzaSyAL5KBZcTHro5PyD6pUxouywOHHgryKSwU',
    authDomain: 'elsa-app-bd2f8.firebaseapp.com',
    databaseURL: 'https://elsa-app-bd2f8.firebaseio.com',
    projectId: 'elsa-app-bd2f8',
    storageBucket: 'elsa-app-bd2f8.appspot.com',
    messagingSenderId: '413683105247',
    appId: '1:413683105247:web:9cf0e50e40c199e0df586a',
    measurementId: 'G-QKD8S98M2B',
};
var provider;
function firebaseJSLoaded() {
    console.log('firebaseJSLoaded')
    if(!window?.firebase) return setTimeout(firebaseJSLoaded, 500);
    setLoadingStatus(false);
    firebaseInit = true;
    window?.firebase.initializeApp(firebaseConfig); 
    provider = new window.firebase.auth.GoogleAuthProvider();
    provider.addScope('https://www.googleapis.com/auth/userinfo.email');
}
function loadFirebaseAuth() {
    (function (d, s, id) {
        var js, fjs = d.getElementsByTagName(s)[0];
        if (d.getElementById(id)) return;
        js = d.createElement(s);
        js.id = id;
        js.src = "https://www.gstatic.com/firebasejs/8.2.7/firebase-auth.js";
        js.addEventListener ("load", firebaseJSLoaded, false);
        // js.onload = firebaseJSLoaded;
        fjs.parentNode.insertBefore(js, fjs);
    }(document, 'script', 'firebase-auth-jssdk'));
}
(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "https://www.gstatic.com/firebasejs/8.2.7/firebase-app.js";
    js.addEventListener ("load", loadFirebaseAuth, false);
    // js.onload = loadFirebaseAuth;
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'firebase-app-jssdk'));

(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "//connect.facebook.net/en_US/sdk.js";
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'facebook-jssdk'));

window.fbAsyncInit = function () {
    console.log('fbAsyncInit')
    setLoadingStatus(false);
    fbInit = true;
    FB.init({
        appId: '817185751731429',
        cookie: true, // enable cookies to allow the server to access
        // the session
        xfbml: true, // parse social plugins on this page
        // version: 'v2.4' // use graph api version 2.5
        version          : 'v19.0'
    });
};
// Add access token as hidden fields, submit forms to backend
function processResponse(response, type) {
    document.getElementById('fb_login_token').value = response.authResponse.accessToken;
    document.getElementById('fb_signup_token').value = response.authResponse.accessToken;
    if (!response.authResponse.accessToken) {
        slog('error', 'response.authResponse.accessToken: ' + response.authResponse.accessToken)
    } else {
        // Get Email
        FB.api('/me', function (response2) {
            if (type === "login") {
                if (response2.email) document.getElementById('fb_login_email').value = response2.email;
                check_captcha_ready('widget3');
                grecaptcha.execute(widget3);
            } else if (type === "signup") {
                if (response2.email) document.getElementById('fb_signup_email').value = response2.email;
                check_captcha_ready('widget4');
                grecaptcha.execute(widget4);
            }
        });
    }
}
//apple login
function appleJSLoaded(){
    console.log('appleJSLoaded')
    if(!window?.AppleID) return setTimeout(appleJSLoaded, 500);
    setLoadingStatus(false);
    appleInit = true;
    AppleID.auth.init({
        clientId : 'com.elsaspeak.speechanalyzer',
        scope : 'email',
        redirectURI : window.location.origin + '/app/login',
        state : '',
        nonce : '[NONCE]',
        usePopup : true
    });
}
(function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0];
    if (d.getElementById(id)) return;
    js = d.createElement(s);
    js.id = id;
    js.src = "https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js";
    js.addEventListener ("load", appleJSLoaded, false);
    // js.onload = appleJSLoaded;
    fjs.parentNode.insertBefore(js, fjs);
}(document, 'script', 'apple-jssdk'));

var apple_event = 'login';
async function handleLoginAppleSuccess(evt) {
    setLoadingStatus(false);
    try {
        const {
        authorization: { code, id_token, email },
        } = evt?.detail
        console.log(id_token)
        document.getElementById('apple_login_token').value = id_token;
        document.getElementById('apple_login_code').value = code;
        document.getElementById('apple_login_email').value = email;
        document.getElementById('apple_signup_token').value = id_token;
        document.getElementById('apple_signup_code').value = code;
        document.getElementById('apple_signup_email').value = email;
        // document.getElementById("apple_login").submit();
        // document.getElementById("apple_signup").submit();
        if (apple_event === "login") {
            check_captcha_ready('widget7');
            grecaptcha.execute(widget7);
        } else if (apple_event === "signup") {
            check_captcha_ready('widget8');
            grecaptcha.execute(widget8);
        }
    } catch (error) {
        console.log('Apple login success', error);
        alertSomethingWentWrong(`handleLoginAppleSuccess ${error?.message}`)
    }
};
function handleLoginAppleFailed(evt) {
    setLoadingStatus(false);
    console.log('Apple login failed.', evt?.detail?.error);
    if (evt?.detail?.error === 'popup_closed_by_user') {
        return
    } else {
        alertSomethingWentWrong(`handleLoginAppleFailed ${evt?.detail?.error}`)
    }

};

// Listen for authorization success.
document.addEventListener('AppleIDSignInOnSuccess', handleLoginAppleSuccess);


// Listen for authorization failures.
document.addEventListener('AppleIDSignInOnFailure', handleLoginAppleFailed);

function authWithApple() {
    if(!appleInit) appleJSLoaded();
    try {
        // Listen for authorization success.
        document.addEventListener('AppleIDSignInOnSuccess', handleLoginAppleSuccess);

        // Listen for authorization failures.
        document.addEventListener('AppleIDSignInOnFailure', handleLoginAppleFailed);
        window?.AppleID.auth && window.AppleID.auth.signIn()
    } catch (error) {
        handleLoginAppleFailed(error)
    }
}
function signInWithApple() {
    setLoadingStatus(true);
    apple_event = 'login';
    authWithApple();
};
function signUpWithApple() {
    setLoadingStatus(true);
    apple_event = 'signup';
    authWithApple();
}
//apple login end

//google login
function SignInWithGoogle(type){
    setLoadingStatus(true);
    if(!provider) firebaseJSLoaded();
    window?.firebase.auth()
    .signInWithPopup(provider)
    .then((result) => {
        setLoadingStatus(false);
        /** @type {firebase.auth.OAuthCredential} */
        console.log(result)
        var user = result.user.toJSON();
        // This gives you a Google Access Token. You can use it to access the Google API.
        var email = result.additionalUserInfo.profile.email || '';
        var id_token = user.stsTokenManager.accessToken;
        handleGoogleLoginSuccess(email, id_token, type)

    }).catch((error) => {
        setLoadingStatus(false);
        // Handle Errors here.
        var errorCode = error.code;
        var errorMessage = error.message;
        // The email of the user's account used.
        // var email = error.email;
        console.log('googlerror')
        console.log(errorCode)
        console.log(errorMessage)
        // ...
        alertSomethingWentWrong(`google error ${error.message}`)
    });
}

function handleGoogleLoginSuccess(email, idToken, type) {
    document.getElementById('google_login_access_token').value = email;
    document.getElementById('google_signup_access_token').value = email;
    document.getElementById('google_login_id_token').value = idToken;
    document.getElementById('google_signup_id_token').value = idToken;
    document.getElementById('google_login_email').value = email;
    document.getElementById('google_signup_email').value = email;
    if (type === "login") {
        check_captcha_ready('widget5');
        grecaptcha.execute(widget5);
    } else if (type === "signup") {
        check_captcha_ready('widget6');
        grecaptcha.execute(widget6);
    }
}
//google login end


function alertSomethingWentWrong(error=null) {
    if (error) slog('error', error)
    alert('Something went wrong. Please refresh your browser and try again!')
}

function amplitudeEvent(email, event, label) {
    if (event == "confirmed_signup")
        amp_event = "On Sign Up";
    else
        amp_event = "On Login";
    if (label == "fb")
        amp_user_type = "FACEBOOK_USER";
    else
        amp_user_type = "EMAIL_USER"
    // Removed PII: Email
    // Only sending non-PII user properties
    var userProperties = {
        'User Type': amp_user_type
    };
    if (window.amplitude) {
        amplitude.getInstance().setUserProperties(userProperties);
        amplitude.getInstance().logEvent(amp_event);
    }
}

//amplitude event tracking through GTM dataLayer
function productAmplitudeEvent(event, label, error=null, user_id) {
    try {
        var cookieContent = document.cookie.match(/SessionUser[^;]+/)[0];
        var session_id = cookieContent.substring(cookieContent.indexOf("=") + 1);
        var eventProperties = {    
            'session_id': session_id,
            'URL': window.location.href,
            login_option: null,
            register_option: null,
            event_time: null,
            error: null,
            user_id: null
        };
            
        if (label == "fb")
            amp_option = "FACEBOOK";
        else
            amp_option = "EMAIL"

        if (event == "confirmed_signup") {
            eventType = "[Web] Product Page :: On Signup" + (error!=null ? " Fail" : " Successed");
            eventProperties['event_time'] = new Date().toISOString();
            eventProperties['register_option'] = amp_option;
        }
        else {
            eventType = "[Web] Product Page :: On Login"  + (error!=null ? " Fail" : " Successed");
            eventProperties['login_option'] = amp_option;
        }

        if(error) {
            eventProperties['error'] = error;
        }
        else {
            eventProperties['user_id'] = user_id;
            dataLayer.push({'event': 'setUserId', 'userId': user_id});
        }
        dataLayer.push({'event': 'logEvent', 'eventType': eventType, 'eventProperties': eventProperties});
    } catch (error) {
        // Do nothing
    }
}

async function sendSuccessEvent(type, user_id, label) {
    let userTier = await getUserTier();
    let code = 'free';
    let selected_package = localStorage.getItem("selected_package") || null;
    if(userTier)  code = userTier.code || 'free';
    var auth_type = 'Email';
    if(label == 'fb') 
        auth_type = 'Facebook';
    else if(label == 'google') 
        auth_type = 'Google';
    else if(label == 'apple')
        auth_type = 'Apple';
    else
        auth_type = 'Email';
    localStorage.setItem("authType", auth_type);
    if(type == 'login') {
        if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('on_login_successfull', selected_package, user_id, code, auth_type);
        const nova_mode = getSessionNovaMode();
        if (window.sendGTMEvent) sendGTMEvent('on_login_successfull', selected_package, user_id, auth_type, null, null, null, null, null, nova_mode);
    } else {
        if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('af_complete_registration', selected_package, user_id, code, auth_type);
        if (window.sendGTMEvent) sendGTMEvent('af_complete_registration', selected_package, user_id, auth_type);
    }
}

async function update_email(session_token, email) {
    $.ajax({
        url: `${be_api}/user/api/v1/account/email`,
        dataType: 'json',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({
            email
        }),
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', session_token);
        },
        success: function (data, _textStatus, _jQxhr) {
            console.log('success')
        },
        error: function (jqXhr, _textStatus, _errorThrown) {
            console.log('failed')
            slog('error', `update email failed: ${jqXhr.responseText}`);
        }
    });
}

function callWebApi(type, url, data, email, event, label) {
    $.ajax({
        type: "POST",
        url: url,
        data: JSON.stringify(data),
        success: function (response) {
            try {
                window.dataLayer = window.dataLayer || [];
                window.dataLayer.push({
                    'event': event,
                    'label': label
                });
                let _email = response.user_email;
                if (email && !response.user_email) {
                    update_email(response.session_token, email)
                    _email = email
                }
                if(_email) $('#email').val(_email);
                amplitudeEvent(_email, event, label)
                setLoadingStatus(false);
                if (response.profile?.is_b2b_user) {
                    let b2b_notice_message = window.B2B_USERS_IS_NOT_ALLOW_PAYMENT_MESSAGE || "Your account is associated with an organization. Please contact your organization's administrator for assistance instead of making an individual purchase.";
                    showLoginMessageModal(type, b2b_notice_message)
                    setLoadingStatus(false);
                    return;
                }
                let nova_mode = response.profile?.nova_mode || false;
                saveSessionInfo(response.session_token, response.user_id, _email, type, nova_mode);
                productAmplitudeEvent(event, label, null, response.user_id)
                sendSuccessEvent(type, response.user_id, label);
                afterLoginCallback();
            } catch (err) {
                slog('error', err.message);
            } 
        },
        contentType: 'application/json',
        statusCode: {
            403: function() {
              alert( "Server disconnected. Please try again!" );
              window.location.reload();
            }
            // TODO: POST https://web-stag.elsanow.co/api/login 502 (Bad Gateway)
        },
        error: function (jqXHR, textStatus, errorMessage) {
            if(jqXHR.status == 403) return;
            setLoadingStatus(false);
            grecaptcha.reset(widget1);
            grecaptcha.reset(widget2);
            if (jqXHR.responseJSON && jqXHR.responseJSON.msg) {
                var amp_error = textStatus + ':' + jqXHR.status + '-' + jqXHR.statusText + '-' + jqXHR.responseJSON.msg;
                showLoginMessageModal(type, jqXHR.responseJSON.msg)
            } else {
                var amp_error = textStatus + ':' + errorMessage;
                slog('error', 'textStatus: ' + textStatus + ' errorMessage: ' + errorMessage);
            }
            productAmplitudeEvent(event, label, amp_error, null)
        }

    });
}

function callBackendApi(type, url, data, email, event, label) {
    if (data.type == 'fb_login' || data.type == 'fb_signup')
        body = {"facebook_token": data.facebook_token, 'email': data.email}
    else if (data.type == 'apple_login' || data.type ==  'apple_signup')
        body = {
            'apple_token': data.apple_code,
            'email': data.email,
            'apple_client_id': 'com.elsaspeak.speechanalyzer'
        }
    else if (data.type == 'google_login' || data.type ==  'google_signup')
        body = {
            'google_token': data.google_id_token,
            'email': data.email,
            "google_client_id": "111373558431945137776"
        }
    else
        body = {"email": data.email, "password": data.password}
    $.ajax({
        type: "POST",
        url: url,
        data: JSON.stringify(body),
        // success: function (response) {
            
        // },
        contentType: 'application/json',
        statusCode: {
            200: function(response) {
                // login will return 200
                handleBE2xx(response, type, data, email, event, label)
            },
            201: function(response) {
                // signup will return 201: {"message": "The user was successful created.","user_id": ""}
                handleBE2xx(response, type, data, email, event, label)
            },
            204: function(response) {
                // related signup?
                handleBE2xx(response, type, data, email, event, label)
            },
            403: function() {
              alert( "Server disconnected. Please try again!" );
              window.location.reload();
            },
            400: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            404: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            409: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            441: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            442: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            443: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            444: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
            422: function(jqXHR, textStatus, errorMessage) {
                handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
            },
        },
        error: function (jqXHR, textStatus, errorMessage) {
            if([403, 404, 409, 441, 441, 443, 444, 422].includes(jqXHR.status)) return;
            handleBE5xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label);
            slog('error', 'status: ' + jqXHR.status + ' errorMessage: ' + errorMessage);
        }

    });
}
function handleBE2xx(response, type, data, email, event, label) {
    let _email = response.profile?.email || '';
    let user_id = response.profile?.external_id || '';
    if (response.profile?.is_b2b_user) {
        let b2b_notice_message = window.B2B_USERS_IS_NOT_ALLOW_PAYMENT_MESSAGE || "Your account is associated with an organization. Please contact your organization's administrator for assistance instead of making an individual purchase.";
        showLoginMessageModal(type, b2b_notice_message)
        setLoadingStatus(false);
        return;
    }
    let nova_mode = response.profile?.nova_mode;
    try {
        sendSuccessEvent(type, user_id, label);
    } catch (error) {
        slog('error', error.message);
    }
    if (type=='signup' && !response.session) return callBackendApi('login', document.getElementById('login_url').value, data, email, event, label);
    setLoadingStatus(false);
    try {
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({
            'event': event,
            'label': label
        });
        // console.log(response);
        if (email && !_email) {
            update_email(response.session, email)
            _email = email
        } else if (data.email && !_email) {
            update_email(response.session, data.email)
            _email = data.email
        }
        if(_email) $('#email').val(_email);
        saveSessionInfo(response.session, user_id, _email, type, nova_mode);
        try {
            amplitudeEvent(_email, event, label)
            productAmplitudeEvent(event, label, null, user_id)
        } catch (error) {
            slog('error', error.message);
        }
        
        afterLoginCallback();
    } catch (err) {
        slog('error', err.message);
        throw err;
    } 
}

function handleBE5xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label) {
    handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label)
}

function handleBE4xxError(jqXHR, textStatus, errorMessage, type, data, email, event, label) {
    setLoadingStatus(false);
    if (data.type == 'fb_login' || data.type == 'fb_signup') {
        grecaptcha.reset(widget3);
        grecaptcha.reset(widget4);
    }  
    else if (data.type == 'apple_login' || data.type ==  'apple_signup'){
        grecaptcha.reset(widget7);
        grecaptcha.reset(widget8);
    }
    else if (data.type == 'google_login' || data.type ==  'google_signup'){
        grecaptcha.reset(widget5);
        grecaptcha.reset(widget6);
    }
    else {
        grecaptcha.reset(widget1);
        grecaptcha.reset(widget2);
    }
    
    // console.log(jqXHR.responseJSON)
    if (jqXHR.responseJSON && jqXHR.responseJSON.message) {
        var amp_error = textStatus + ':' + jqXHR.status + '-' + jqXHR.statusText + '-' + jqXHR.responseJSON.message;
        // console.log(amp_error)
        showLoginMessageModal(type, jqXHR.responseJSON.message)
    } else {
        var amp_error = textStatus + ':' + errorMessage;
        showLoginMessageModal(type, 'Server error. Please try again.')
        slog('error', 'textStatus: ' + textStatus + ' errorMessage: ' + errorMessage);
    }
    productAmplitudeEvent(event, label, amp_error, null)
}

function submitGetTokenRequest(type, url, data, email, event, label) {
    setLoadingStatus(true);
    var login_url = '';
    var signup_url = '';
    try {
        login_url = document.getElementById('login_url').value || '';
        signup_url = document.getElementById('signup_url').value || '';
    } catch (error) {
        slog('error', `get login url: ${error.message}`);
    }

    if (login_url) {
        data['login_url'] = login_url;
    }
    if (signup_url) {
        data['signup_url'] = signup_url;
    } 
    if(login_url && type == 'login') {
        callBackendApi(type, login_url, data, email, event, label)
    } else if (signup_url && type == 'signup') {
        callBackendApi(type, signup_url, data, email, event, label)
    } else {
        callWebApi(type, url, data, email, event, label)
    }
}

function fbSubmitSignupForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Facebook');
    if (window.sendGTMEvent) sendGTMEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Facebook');
    submitGetTokenRequest("signup", "/api/signup", {
        password: '',
        username: '',
        email: document.getElementById('fb_signup_email').value,
        type: 'fb_signup',
        finish_onboard: false,
        facebook_token: document.getElementById('fb_signup_token').value,
        server: '',
        token: captcha_token,
    }, document.getElementById('fb_signup_email').value, 'confirmed_signup', 'fb')
}

function fbSubmitloginForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Facebook');
    if (window.sendGTMEvent) sendGTMEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Facebook');
    submitGetTokenRequest("login", "/api/login", {
        password: '',
        username: '',
        email: document.getElementById('fb_login_email').value,
        type: 'fb_login',
        finish_onboard: false,
        facebook_token: document.getElementById('fb_login_token').value,
        server: '',
        token: captcha_token,
    }, document.getElementById('fb_login_email').value, 'confirmed_login', 'fb')
}

function googleSubmitSignupForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Google');
    if (window.sendGTMEvent) sendGTMEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Google');
    submitGetTokenRequest("signup", "/api/signup", {
        password: '',
        username: '',
        // email: '',
        type: 'google_signup',
        finish_onboard: false,
        email: document.getElementById('google_signup_access_token').value,
        google_id_token: document.getElementById('google_signup_id_token').value,
        server: '',
        token: captcha_token,
    }, '', 'confirmed_signup', 'google')
}

function googleSubmitLoginForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Google');
    if (window.sendGTMEvent) sendGTMEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Google');
    submitGetTokenRequest("login", "/api/login", {
        password: '',
        username: '',
        // email: '',
        type: 'google_login',
        finish_onboard: false,
        email: document.getElementById('google_login_access_token').value,
        google_id_token: document.getElementById('google_login_id_token').value,
        server: '',
        token: captcha_token,
    }, document.getElementById('google_login_access_token').value, 'confirmed_login', 'google')
}


function appleSubmitLoginForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Apple');
    if (window.sendGTMEvent) sendGTMEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Apple');
    submitGetTokenRequest("login", "/api/login", {
        password: '',
        username: '',
        email: document.getElementById('apple_login_email').value,
        type: 'apple_login',
        finish_onboard: false,
        apple_token: document.getElementById('apple_login_token').value,
        apple_code: document.getElementById('apple_login_code').value,
        server: '',
        token: captcha_token,
    }, document.getElementById('apple_login_email').value, 'confirmed_login', 'apple')
}

function appleSubmitSignupForm(captcha_token) {
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Apple');
    if (window.sendGTMEvent) sendGTMEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Apple');
    submitGetTokenRequest("signup", "/api/signup", {
        password: '',
        username: '',
        email: document.getElementById('apple_signup_email').value,
        type: 'apple_signup',
        finish_onboard: false,
        apple_token: document.getElementById('apple_signup_token').value,
        apple_code: document.getElementById('apple_signup_code').value,
        server: '',
        token: captcha_token,
    }, document.getElementById('apple_signup_email').value, 'confirmed_signup', 'apple')
}

function isUppercase(str) {
    return str == str.toLowerCase() && str != str.toUpperCase();
}

function isLowerCase(str) {
    return str == str.toLowerCase() && str != str.toUpperCase();
}

function getQueryString() {
    const uRLSearchParams = new URLSearchParams(window.location.search);
    const entries = uRLSearchParams.entries();
    let queryObject = {};
    for(const entry of entries) {
        queryObject[entry[0]] = entry[1];
    }
    return queryObject;
}

var saveSessionInfo = function (sessionToken, userId, email, type, nova_mode = false) {
    window.session_token = sessionToken
    const object = {
        value: sessionToken,
        profile: {
            email: email,
            userId: userId,
            type: type,
            nova_mode: nova_mode
        },
        timestamp: new Date().getTime(),
        lead_source: LEAD_SOURCE,
        discount_code: DISCOUNT_CODE,
        query_string: getQueryString(),
        page: {
            pathname: location.pathname,
            pageId: window.pageId || '',
            language: window.LANGUAGE_CODE || '',
            country: window.country || '',
            currency: window.currency || prices.currency || '',
            prices: prices,
            media_source_app: window.media_source_app || '',
            source_url: window.location.href
        },
        promo: prices.promo?.code || {}
    }
    localStorage.setItem("session_token", JSON.stringify(object));
}

var removeSessionInfo = function () {
    localStorage.removeItem("session_token");
}

var getActiveSession = function () {
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        if (object.profile && object.profile.type && object.profile.type === 'guest') {
            return null;
        }
        var dateString = object.timestamp;
        var now = new Date().getTime();
        if (now - dateString < 15 * 60000) {
            return object;
        }

    }
    return null;
}

var getSessionInfo = function () {
    return getActiveSession();
}

var getSessionToken = function () {
    var object = getActiveSession();
    if (object && object.value) {
        return object.value;
    } else {
        return '';
    }
}
var is_b2b_user = function () {
    var object = getActiveSession();
    if (object && object.profile && object.profile.is_b2b_user) {
        return object.profile.is_b2b_user;
    }
    return false;
}
var is_nova_mode = function () {
    var object = getActiveSession();
    if (object && object.profile && object.profile.nova_mode) {
        return object.profile.nova_mode;
    }
    return false;
}
var getSessionProfile = function () {
    var object = getActiveSession();
    if (object && object.profile) {
        return object.profile;
    } else {
        return '';
    }
}

var getSessionEmail = function () {
    var object = getActiveSession();
    if (object && object.profile && object.profile.email) {
        return object.profile.email;
    }
    return '';
}

var getSessionNovaMode = function () {
    var object = getActiveSession();
    if (object && object.profile && object.profile.nova_mode) {
        return object.profile.nova_mode;
    }
    return '';
}

var getSessionUserId = function () {
    var object = getActiveSession();
    if (object && object.profile && object.profile.userId) {
        return object.profile.userId;
    }
    return '';
}

var getSessionEmailOrUserId = function () {
    var profile = getSessionProfile();
    if (profile) {
        if (profile.email) {
            return profile.email
        } else if (profile.userId) {
            return profile.userId
        }
    }
    return '';
}

var showLoginMessageModal = function (type, message) {
    if (type == "login") {
        $('#login-error').removeClass('hidden');
        $('#login-error').show();
        $('#login-error').text(message);
        setTimeout(function () {
            $("#login-error").fadeOut(1500);
        }, 4000);
    } else if (type == "signup") {
        $('#signup-error').removeClass('hidden');
        $('#signup-error').show();
        $('#signup-error').text(message);
        setTimeout(function () {
            $("#signup-error").fadeOut(1500);
        }, 4000);
    }
}

var onSubmitLogin = function (token) {
    // const email = document.getElementById('login_email').value;
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Email');
    if (window.sendGTMEvent) sendGTMEvent('start_login', localStorage.getItem("selected_package") || null, null, null, 'Email');
    submitGetTokenRequest("login", "/api/login", {
        password: document.getElementById('login_password').value,
        username: '',
        email: document.getElementById('login_email').value,
        type: 'login',
        finish_onboard: false,
        facebook_token: '',
        server: '',
        token: token,
    }, document.getElementById('login_email').value, 'confirmed_login', 'email');
    // $('#email').val(email);
}

var onSubmitSignUp = function (token) {
    // const email = document.getElementById('login_email').value;
    if (window.sendAppsFlyerEvent) sendAppsFlyerEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Email');
    if (window.sendGTMEvent) sendGTMEvent('start_signup', localStorage.getItem("selected_package") || null, null, null, 'Email');
    submitGetTokenRequest("signup", "/api/signup", {
        password: document.getElementById('signup_password').value,
        username: document.getElementById('signup_username').value,
        email: document.getElementById('signup_email').value,
        type: 'signup',
        finish_onboard: false,
        facebook_token: '',
        server: '',
        token: token,
    }, document.getElementById('signup_email').value, 'confirmed_signup', 'email');
    // $('#email').val(email);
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
                // notContainEmailPart: {
                //     target: "#signup_email",
                //     length: 5
                // },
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
        messages: {
            username: {
                required: required_validate_msg
            },
            password: {
                required: required_validate_msg,
                minlength: min_length_validate_msg,
                special_password: special_password_validate_msg,
                // notContainEmailPart: notContainEmailPart_validate_msg
            },
            email: {
                required: required_validate_msg,
                email: email_validate_msg
            },
            confirm_password: {
                equalTo: equalTo_validate_msg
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
                minlength: 6,
                normalizer: function (value) {
                    return $.trim(value);
                }
            },
            email: {
                required: true,
                email: true
            },
        },
        messages: {
            password: {
                required: required_validate_msg,
                minlength: min_length_validate_msg,
            },
            email: {
                required: required_validate_msg,
                email: email_validate_msg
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

    $('#signup-btn').click(function (event) {
        event.preventDefault();
        if ($("#signup-form").valid()) {
            check_captcha_ready('widget2');
            grecaptcha.execute(widget2);
        }
    });

    $('#login-btn').click(function (event) {
        event.preventDefault();
        if ($("#login-form").valid()) {
            check_captcha_ready('widget1');
            grecaptcha.execute(widget1);
        }
    });

    $('#change2-login-btn').click(function (event) {
        event.preventDefault();
        $('#js-elsa-signup-container').hide();
        $('#js-elsa-login-container').show(400, function () {
            $(this).trigger('show');
        });
    });

    $('#change2-signup-btn').click(function (event) {
        event.preventDefault();
        $('#js-elsa-login-container').hide();
        $('#js-elsa-signup-container').show(400, function () {
            $(this).trigger('show');
        });
    });
});
// Forgot password
$('#password-button').click(function (event) {
    event.preventDefault();
    var email = document.getElementsByName('forgot_email')[0].value
    if (!email) {
        showForgotPasswordMessage('error', 'Please enter your email address');
        return;
    }
    $.ajax({
        type: "GET",
        url: `${be_api}/user/api/v1/password/reset?e=${encodeURIComponent(email)}`,
        contentType: 'application/json',
        success: function (response) {
            showForgotPasswordMessage('success', response.message);
        },
        error: function (jqXHR, textStatus, errorMessage) {
            if (jqXHR.responseJSON && jqXHR.responseJSON.message) {
                showForgotPasswordMessage('error', jqXHR.responseJSON.message, jqXHR.status);
            } else {
                showForgotPasswordMessage('error', 'Server error. Please try again.');
            }
        }
    });
});

var showForgotPasswordMessage = function (type, message, status='') {
    if (type == "success") {
        $('#forgot-message').css('color', 'green');
        $('#forgot-message').show();
        $('#forgot-message').text(message + ' Please check your email and the Spam folder.');
    } else {
        $('#forgot-message').css('color', 'red');
        $('#forgot-message').show();
        if (status == 400) {
            $('#forgot-message').text('Missing or invalid Email');
        } else if (status == 404) {
            $('#forgot-message').text('Account does not exist. Please check your email!');
        }
        else {
            $('#forgot-message').text(message);
        }
    }
    setTimeout(function () {
        $("#forgot-message").fadeOut(1500);
    }, 4000);
    document.getElementsByName('forgot_email')[0].value = '';
}
