async function loadMap() {
    const container = document.getElementById("map-container");
    if (!container) return;
    try {
        const response = await fetch("/world/map");
        const data = await response.json();
        container.innerHTML = "";

        const grid = document.createElement("div");
        grid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;";

        for (const loc of data.locations) {
            const cell = document.createElement("div");
            cell.style.cssText = "padding:8px;border:1px solid #ccc;border-radius:4px;background:#fff;";
            cell.innerHTML = `<strong>${loc.name}</strong><br><small>${loc.location_type} (${loc.x},${loc.y})</small>`;
            grid.appendChild(cell);
        }

        if (data.locations.length === 0) {
            grid.innerHTML = "<p>Chua co dia diem.</p>";
        }

        container.appendChild(grid);
    } catch (error) {
        container.innerHTML = "<p>Khong tai duoc ban do.</p>";
    }
}

loadMap();