// Industrial Attachment & Internship System JavaScript Helper

document.addEventListener('DOMContentLoaded', () => {
    initModals();
    initLeafletMap();
    initDemoFab();
});

// Floating Demo FAB Drawer Handler
function initDemoFab() {
    const fabBtn = document.getElementById('demoFabBtn');
    const drawer = document.getElementById('demoFabDrawer');
    const closeBtn = document.getElementById('demoDrawerClose');

    if (fabBtn && drawer) {
        fabBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            drawer.classList.toggle('active');
        });
    }

    if (closeBtn && drawer) {
        closeBtn.addEventListener('click', () => {
            drawer.classList.remove('active');
        });
    }

    document.addEventListener('click', (e) => {
        if (drawer && drawer.classList.contains('active') && !drawer.contains(e.target) && e.target !== fabBtn) {
            drawer.classList.remove('active');
        }
    });
}

// Modal Handler
function initModals() {
    const modalTriggers = document.querySelectorAll('[data-modal-target]');
    modalTriggers.forEach(trigger => {
        trigger.addEventListener('click', (e) => {
            e.preventDefault();
            const targetId = trigger.getAttribute('data-modal-target');
            const modal = document.getElementById(targetId);
            if (modal) {
                modal.classList.add('active');

                // Dynamic data bindings if present
                const placementId = trigger.getAttribute('data-placement-id');
                const logbookId = trigger.getAttribute('data-logbook-id');
                const studentName = trigger.getAttribute('data-student-name');
                const action = trigger.getAttribute('data-action');

                if (placementId && action) {
                    const form = modal.querySelector('form');
                    if (form && action !== 'defense') {
                        form.action = `/coordinator/placement/action/${placementId}`;
                        const actionInput = form.querySelector('input[name="action"]');
                        if (actionInput) actionInput.value = action;
                    } else if (form && action === 'defense') {
                        form.action = `/coordinator/update_defense/${placementId}`;
                    }

                    const nameSpan = modal.querySelector('.modal-student-name');
                    if (nameSpan) nameSpan.textContent = studentName || 'Student';

                    const rejectGroup = modal.querySelector('.reject-feedback-group');
                    if (rejectGroup) {
                        rejectGroup.style.display = (action === 'reject') ? 'block' : 'none';
                    }
                }

                if (logbookId) {
                    const form = modal.querySelector('form');
                    if (form) form.action = `/coordinator/logbook/verify/${logbookId}`;
                }
            }
        });
    });

    const modalCloses = document.querySelectorAll('[data-modal-close]');
    modalCloses.forEach(closeBtn => {
        closeBtn.addEventListener('click', () => {
            const modal = closeBtn.closest('.modal-backdrop');
            if (modal) modal.classList.remove('active');
        });
    });

    window.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal-backdrop')) {
            e.target.classList.remove('active');
        }
    });
}

// Leaflet.js Interactive Deployment Map for Kenya
function initLeafletMap() {
    const mapElement = document.getElementById('attachmentMap');
    if (!mapElement || typeof L === 'undefined') return;

    // Center map on Kenya (Nairobi region: -1.286389, 36.817223, Zoom Level 6.5)
    const map = L.map('attachmentMap').setView([-1.286389, 36.817223], 6.5);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 18
    }).addTo(map);

    fetch('/api/map_data')
        .then(res => res.json())
        .then(pins => {
            pins.forEach(pin => {
                const statusColor = pin.status === 'approved' ? '#10b981' : pin.status === 'rejected' ? '#ef4444' : '#f59e0b';
                
                const popupContent = `
                    <div style="font-family: 'Inter', sans-serif; font-size: 0.88rem; padding: 2px;">
                        <div style="font-weight: 800; font-size: 0.98rem; color: #0f172a; margin-bottom: 3px;">
                            ${pin.company_name}
                        </div>
                        <div style="color: #2563eb; font-weight: 700; margin-bottom: 5px;">
                            📍 ${pin.city}, Kenya (${pin.sector})
                        </div>
                        <hr style="border: 0; border-top: 1px solid #cbd5e1; margin: 5px 0;"/>
                        <div><strong>Student:</strong> ${pin.student_name} (${pin.student_id})</div>
                        <div><strong>Program:</strong> ${pin.degree}</div>
                        <div style="margin-top: 6px;">
                            <span style="display: inline-block; padding: 2px 8px; border-radius: 12px; font-weight: 800; font-size: 0.72rem; text-transform: uppercase; background: ${statusColor}; color: #fff;">
                                ${pin.status}
                            </span>
                        </div>
                    </div>
                `;

                const marker = L.marker([pin.lat, pin.lng]).addTo(map);
                marker.bindPopup(popupContent);
            });
        })
        .catch(err => console.error("Failed to load GIS map markers:", err));
}
