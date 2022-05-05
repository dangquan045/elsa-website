function handleResponse(data) {
    if ('elsa_info' in data) {
        Object.entries(data.elsa_info).forEach(([key, value]) => {
            let haystackText = document.getElementById(key);
            if (haystackText != null) {
                haystackText.innerText = value;
            }
        });
    }
}

fetch('/api/elsa-config')
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not reach website.");
        }
        return response.json();
    })
    .then(json => handleResponse(json))
    .catch(err => console.error(err));