 function updateTime() {
    const now = new Date();

    document.getElementById('current-time').textContent =
        now.toLocaleString('en-US', {
            month: '2-digit',
            day: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
            hour12: true
        });
}

updateTime();

// Update every second so the minute rolls over exactly on time
setInterval(updateTime, 1000);