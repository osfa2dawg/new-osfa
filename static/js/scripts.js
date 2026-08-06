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

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function attachStatusHoverHandlers(container) {
    container.querySelectorAll('.status-item').forEach((item) => {
        const trigger = item.querySelector('.status-trigger');
        const popup = item.querySelector('.status-hover-card');

        if (!trigger || !popup) {
            return;
        }

        let hideTimeout;

        const showPopup = () => {
            clearTimeout(hideTimeout);
            popup.classList.add('show');
        };

        const hidePopup = () => {
            hideTimeout = window.setTimeout(() => {
                if (!item.matches(':hover') && !popup.matches(':hover')) {
                    popup.classList.remove('show');
                }
            }, 120);
        };

        trigger.addEventListener('mouseenter', showPopup);
        trigger.addEventListener('mouseleave', hidePopup);
        popup.addEventListener('mouseenter', showPopup);
        popup.addEventListener('mouseleave', hidePopup);
        item.addEventListener('mouseleave', hidePopup);
    });
}

updateTime();

// Update every second so the minute rolls over exactly on time
setInterval(updateTime, 1000);

const isHomePage = window.location.pathname === '/' || window.location.pathname === '/home/' || window.location.pathname === '';

if (isHomePage) {
    buildLiveStatus();
}

function buildLiveStatus(){
    const container = document.getElementById("live-status");

    if (!container) {
        return;
    }

    container.innerHTML = "";

    fetch('/api/users/by-department', {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(async response => {
        if(!response.ok){
            throw new Error('Failed to fetch employees.');
        }
        const data = await response.json();

        const colWidth = (100 / data.length).toFixed(1);

        data.forEach(element => {
            let userHtml = ``;

            element.users.forEach(user => {
                console.log("user", user);
                const statusText = user.live_status_record
                    ? `
                        <table class="table">
                            <tr>
                                <th>
                                    ${escapeHtml(user.live_status_record.status_text)}
                                </th>
                            </tr>
                            <tbody>
                                <tr>
                                    <td> 
                                        <a href="mailto:${user.email}">${user.email}</a> <i class="bi bi-copy" style="cursor:pointer" onclick="navigator.clipboard.writeText('${user.email}')"></i>
                                    </td>
                                </tr>
                                <tr>
                                    <td>
                                        ${user.phone_number}
                                    </td>
                                </tr>
                                <tr>
                                    <td>
                                        ${user.username} <i class="bi bi-copy" style="cursor:pointer" onclick="navigator.clipboard.writeText('${user.username}')"></i>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    `
                    : 'Hello world';
                const iconClass = user.live_status_record
                    ? `bi ${escapeHtml(user.live_status_record.status_icon)}`
                    : 'bi-info-circle';

                if(user.live_status_record){
                    
                    let icon_color = "live-status-gray"

                    console.log("user.live_status_record.status_text.trim()", user.live_status_record.status_text.trim())

                    switch (user.live_status_record.status_text.trim()) {
                        case "Available":
                        case "Working From Home":
                        case "Not On Call":
                            icon_color = "live-status-green";
                            break;
                        case "At Desk": 
                        case "In Call Center": 
                        case "In Lobby":
                        case "Reception":
                            icon_color = "live-status-blue";
                            break;
                        case "At Lunch": 
                        case "Out of Office":
                            icon_color = "live-status-gray";
                            break;
                        case "Away From Desk": 
                        case "In Meeting": 
                        case "On The Phone": 
                        case "With Student":
                            icon_color = "live-status-red";
                            break;
                        case "Tate Center":
                            icon_color = "live-status-orange";
                            break;
                        default:
                            break;
                    }

                    userHtml += `<li class="list-group-item text-danger status-item">
                        <div class="row align-items-center">
                            <div class="col fw-bold">${escapeHtml(user.first_name)}</div>
                            <div class="col-auto">
                                <span class="status-trigger" role="button" tabindex="0" aria-label="Show status details">
                                    <i class="${iconClass} fs-5 ${icon_color}"></i>
                                </span>
                                <div class="status-hover-card container border-2 border-danger" role="tooltip">${statusText}</div>
                            </div>
                        </div>
                    </li>`;
                } else {
                    userHtml += `<li class="list-group-item text-primary">${escapeHtml(user.first_name)}</li>`;
                }
            });

            const deptHtml = `
                <div class="ps-1" style="width:${colWidth}%">
                    <div class="card text-white bg-danger">
                        <div class="card-header justify-content-center">
                            ${escapeHtml(element.department_name)}
                        </div>
                        <div class="card-body p-1">
                            <ul class="list-group list-group-flush">
                                ${userHtml}
                            </ul>
                        </div>
                    </div>
                </div>
            `;
            container.insertAdjacentHTML('beforeend', deptHtml);
        });

        attachStatusHoverHandlers(container);
    })
    .catch(error => {
        console.error('Error:', error);
        container.innerHTML = '<p>Could not load employees at this time.</p>';
    });
}
