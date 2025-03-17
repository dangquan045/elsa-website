function getCookie(name) {
    const cookies = document.cookie.split('; ');
    for (const cookie of cookies) {
        const [key, value] = cookie.split('=');
        if (key === name) {
            return decodeURIComponent(value);
        }
    }
    return null;
}


async function getUserProfile(accessToken) {
      
    return $.ajax({
        "url": "https://staging.elsanow.co/user/api/v1/account",
        "method": "GET",
        "timeout": 0,
        "headers": {
            "x-session-token": accessToken,
            "Accept": "application/json"
        },
    });
}



$('document').ready(async () => {

    const sessionToken = localStorage.getItem('session_token');
    if (sessionToken) {
        console.log('sessionToken is existed')
        return;
    }
    
    const encodedAuthData = getCookie("auth_data");

    if (!encodedAuthData) {
        console.log('encodedAuthData not found in cookie')
        return;
    }

    const decodedAuthData = atob(encodedAuthData.replaceAll('"', ''));
    const authData = JSON.parse(decodedAuthData);
    const accessToken = authData['access_token'];
    setLoadingStatus(true);
    
    const profile = await getUserProfile(accessToken);

    const type = 'login';
    const event = 'confirmed_login';
    const label = 'email';

    const _email = profile?.email || '';
    const user_id = profile?.external_id || '';
    if (profile?.is_b2b_user) {
        const b2b_notice_message = window.B2B_USERS_IS_NOT_ALLOW_PAYMENT_MESSAGE || "Your account is associated with an organization. Please contact your organization's administrator for assistance instead of making an individual purchase.";
        showLoginMessageModal(type, b2b_notice_message)
        setLoadingStatus(false);
        return;
    }
    const nova_mode = profile?.nova_mode;
    try {
        sendSuccessEvent(type, user_id, label);
    } catch (error) {
        slog('error', error.message);
    }
    setLoadingStatus(false);
    try {
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({
            'event': event,
            'label': label
        });
        if(_email) $('#email').val(_email);
        saveSessionInfo(accessToken, user_id, _email, type, nova_mode);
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
})