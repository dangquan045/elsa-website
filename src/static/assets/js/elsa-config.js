var elsa_info = JSON.parse(sessionStorage.getItem('elsa_info'));
function handleFetchElsaInfoResponse(data) {
    if ('elsa_info' in data && Object.keys(data.elsa_info).length > 0) {
        elsa_info = data.elsa_info;
        sessionStorage.setItem('elsa_info', JSON.stringify(elsa_info))
    }
    updateElsaInfo();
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
}