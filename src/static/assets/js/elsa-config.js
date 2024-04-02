var elsa_info = JSON.parse(sessionStorage.getItem('elsa_info'));
function handleFetchElsaInfoResponse(data) {
    if ('elsa_info' in data && Object.keys(data.elsa_info).length > 0) {
        elsa_info = data.elsa_info;
        sessionStorage.setItem('elsa_info', JSON.stringify(elsa_info))
    }
    updateElsaInfo();
    updateFloatingCTA();
    updateRibbonContent();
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

function updateRibbonContent() {
    if (!window.elsa_info) return;
    Object.entries(window.elsa_info).forEach(([key, value]) => {
        if(key == 'home_ribbon_setting') {

            // Get the current date
            const currentDate = new Date();
            let countryCode = getCountry() || 'US';
            // Find the applicable ribbon settings
            const applicableSettings = value.filter(setting => {
                const startDate = new Date(setting.start);
                const endDate = new Date(setting.end);

                // Check if the current date is within the range
                return currentDate >= startDate && currentDate <= endDate;
            });

            // Filter settings based on location
            const filteredSettings = applicableSettings.filter(setting => {
                return setting.locations.includes(countryCode) || setting.locations.length === 0;
            });

            // If there are applicable settings
            if (filteredSettings.length > 0) {
                // Choose the first setting (can be modified to handle multiple)
                const ribbonSetting = filteredSettings[0];   
                // Set text and URL
                const ribbonTextElement = document.getElementById('ribbon-text');
                const ribbonCTAElement = document.getElementById('ribbon-CTA');
                const giftBanner = document.getElementById('gift-banner');

                // Check if it's a mobile device
                const isMobile = window.matchMedia('(max-width: 768px)').matches;
                if(ribbonSetting.background_color1 && ribbonSetting.background_color2) {
                    const linearGradient = `linear-gradient(to bottom, ${ribbonSetting.background_color1}, ${ribbonSetting.background_color2})`;
                    giftBanner.style.background = linearGradient;
                }
                if (isMobile && ribbonSetting.mobile_web_text) 
                    ribbonTextElement.textContent = ribbonSetting.mobile_web_text;
                else
                    ribbonTextElement.textContent = ribbonSetting.web_text;

                if(ribbonSetting.cta_url && ribbonCTAElement)
                    ribbonCTAElement.href = ribbonSetting.cta_url;
                if(ribbonSetting.cta_text && ribbonCTAElement)
                    ribbonCTAElement.textContent = ribbonSetting.cta_text;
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

function getCountry() {
    fetch('https://elsaspeak.com/api/get-ip')
    .then(response => {
        if (!response.ok) {
        throw new Error('Network response was not ok');
        }
        return response.json();
    })
    .then(data => {
        // Assuming `data` is an object with a `country` property
        return data.country;
    })
    .catch(error => {
        console.error('There was a problem with the fetch operation:', error);
    });
}
if (!elsa_info){
    fetchElsaInfo();
} else {
    updateElsaInfo();
    updateRibbonContent();
    updateFloatingCTA();
}