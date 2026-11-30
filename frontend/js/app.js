async function checkHealth() {
    const statusEl = document.getElementById("status");
    try {
        const response = await fetch("/health");
        const data = await response.json();
        statusEl.textContent = "Backend: " + data.status;
        statusEl.style.color = "#2e7d32";
    } catch (error) {
        statusEl.textContent = "Backend: ket noi that bai";
        statusEl.style.color = "#c62828";
    }
}

checkHealth();
