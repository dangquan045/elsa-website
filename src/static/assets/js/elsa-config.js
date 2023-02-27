var elsa_info = JSON.parse(sessionStorage.getItem('elsa_info'));
function handleFetchElsaInfoResponse(data) {
    if ('elsa_info' in data && Object.keys(data.elsa_info).length > 0) {
        elsa_info = data.elsa_info;
        sessionStorage.setItem('elsa_info', JSON.stringify(elsa_info))
    }
    updateElsaInfo();
    updateFloatingCTA();
}

function updateElsaInfo() {
    if (!window.elsa_info) return;
    Object.entries(window.elsa_info).forEach(([key, value]) => {
        let haystackText = document.getElementById(key);
        if (haystackText != null) {
            haystackText.innerText = value;
        }
    });
}

function updateFloatingCTA() {
    if (!window.elsa_info) return;
    Object.entries(window.elsa_info).forEach(([key, value]) => {
        if(key == 'home_bottom_banner_setting') {
            let text = document.getElementById('floating-menu-text');
            let menu = document.getElementById('floating-menu');
            let body = document.getElementById('home-page');
            if(!value.display) {
                menu.style.display = "none";
                body.style.marginBottom = 0;
            }
            if(!value.display) {
                menu.style.display = "none";
            }
            if(value.text) {
                text.innerText = value.text
            }
            if(value.text_color) {
                menu.style.color = value.text_color
            }
            if(value.background_color) {
                menu.style.backgroundColor = value.background_color
            }
        }
    });
}

function fetchElsaInfo() {
    fetch('/api/elsa-config')
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not reach website.");
        }
        return response.json();
    })
    .then(json => handleFetchElsaInfoResponse(json))
    .catch(err => console.error(err));
}
if (!elsa_info){
    fetchElsaInfo();
} else {
    updateElsaInfo();
    updateFloatingCTA();
}