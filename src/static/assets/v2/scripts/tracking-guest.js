function tracking_login_show_up() {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({
        'event': 'Authentication',
        'Action': 'Login Popup Show',
    });
}

function tracking_signup_show_up() {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({
        'event': 'Authentication',
        'Action': 'Signup Popup Show',
    });
}

function tracking_autologin_show_up() {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({
        'event': 'Authentication',
        'Action': 'Auto Login Popup Show',
    });
}

function tracking_error(error) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({
        'event': 'Error',
        'ErrorType': error.errorMessage || 'Unknown error',
    });
    setTimeout(function(){
        if (typeof window.sentryLogMessage === 'function') {
            window.sentryLogMessage(error.errorMessage, error)
        }
    }, 2000)
}

window.login_modal_id = window.login_modal_id || '#js-elsa-signup';
window.auto_login_modal_id = window.auto_login_modal_id || '#js-elsa-account-confirm'
window.signup_container_id = window.signup_container_id || '#js-elsa-signup'

document.addEventListener('DOMContentLoaded', function(){
    $(document).ready(function () {
        if ($(window.login_modal_id).length > 0) {
            $(window.login_modal_id).on('shown.bs.modal', function () {
                tracking_login_show_up();
            });
        }
        
        if ($(window.auto_login_modal_id).length > 0) {
            $(window.auto_login_modal_id).on('shown.bs.modal', function () {
                tracking_autologin_show_up();
            });
        }
        
        if ($(window.signup_container_id).length > 0) {
            $(window.signup_container_id).bind('show', tracking_signup_show_up);
        }
        
    })
})