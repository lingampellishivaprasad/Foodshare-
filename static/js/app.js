/* FoodShare Interactivity & Dynamic Workflow Logic */

document.addEventListener('DOMContentLoaded', () => {
    initFreshnessTimers();
    initSearchAndFilter();
    initRatingStars();
});

// --- Modal Handlers ---
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = 'auto';
    }
}

// Close modal when clicking backdrop
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
        e.target.classList.remove('active');
        document.body.style.overflow = 'auto';
    }
});

// --- Freshness Countdown Timers ---
function initFreshnessTimers() {
    const timerElements = document.querySelectorAll('.freshness-timer[data-expiry]');
    
    function updateTimers() {
        const now = new Date().getTime();
        
        timerElements.forEach(el => {
            const expiryStr = el.getAttribute('data-expiry');
            if (!expiryStr) return;
            
            const expiryDate = new Date(expiryStr).getTime();
            const diff = expiryDate - now;
            
            if (isNaN(expiryDate)) return;
            
            if (diff <= 0) {
                el.textContent = "EXPIRED";
                el.className = "freshness-badge badge-expired";
            } else {
                const hours = Math.floor(diff / (1000 * 60 * 60));
                const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
                
                if (hours < 2) {
                    el.textContent = `Expiring in ${hours}h ${minutes}m`;
                    el.className = "freshness-badge badge-warning";
                } else {
                    el.textContent = `Fresh (${hours}h ${minutes}m left)`;
                    el.className = "freshness-badge badge-fresh";
                }
            }
        });
    }
    
    updateTimers();
    setInterval(updateTimers, 60000); // Update every minute
}

// --- Live Search & Filter ---
function initSearchAndFilter() {
    const searchInput = document.getElementById('search-input');
    const categorySelect = document.getElementById('category-filter');
    const freshnessSelect = document.getElementById('freshness-filter');
    const cards = document.querySelectorAll('.filterable-food-card');

    if (!cards.length) return;

    function filterCards() {
        const query = searchInput ? searchInput.value.toLowerCase().trim() : '';
        const cat = categorySelect ? categorySelect.value : 'ALL';
        const fresh = freshnessSelect ? freshnessSelect.value : 'ALL';

        cards.forEach(card => {
            const title = card.getAttribute('data-title') || '';
            const category = card.getAttribute('data-category') || '';
            const status = card.getAttribute('data-status') || '';
            const expiryStr = card.getAttribute('data-expiry') || '';
            
            const now = new Date().getTime();
            const expiryDate = new Date(expiryStr).getTime();
            const diffHours = (expiryDate - now) / (1000 * 60 * 60);

            let isFreshMatch = true;
            if (fresh === 'FRESH' && diffHours <= 2) isFreshMatch = false;
            if (fresh === 'EXPIRING_SOON' && (diffHours > 2 || diffHours <= 0)) isFreshMatch = false;
            if (fresh === 'EXPIRED' && diffHours > 0) isFreshMatch = false;

            const isTitleMatch = title.includes(query) || category.toLowerCase().includes(query);
            const isCatMatch = cat === 'ALL' || category === cat;

            if (isTitleMatch && isCatMatch && isFreshMatch) {
                card.style.display = 'flex';
            } else {
                card.style.display = 'none';
            }
        });
    }

    if (searchInput) searchInput.addEventListener('input', filterCards);
    if (categorySelect) categorySelect.addEventListener('change', filterCards);
    if (freshnessSelect) freshnessSelect.addEventListener('change', filterCards);
}

// --- Interactive Rating Stars ---
function initRatingStars() {
    const stars = document.querySelectorAll('.star-rating-select i');
    const ratingInput = document.getElementById('rating-input');
    if (!stars.length || !ratingInput) return;

    stars.forEach(star => {
        star.addEventListener('click', function() {
            const val = parseInt(this.getAttribute('data-value'));
            ratingInput.value = val;
            
            stars.forEach((s, idx) => {
                if (idx < val) {
                    s.style.color = '#f59e0b';
                } else {
                    s.style.color = '#cbd5e1';
                }
            });
        });
    });
}

// --- AJAX API Calls ---

// 1. Create Donation
function submitCreateDonation(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    fetch('/api/donations', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('Success: ' + data.message);
            window.location.reload();
        } else {
            alert('Error: ' + data.message);
        }
    })
    .catch(err => {
        console.error(err);
        alert('An unexpected error occurred.');
    });
}

// 2. Claim Food (NGO)
function claimFood(donationId) {
    if (!confirm('Are you sure you want to claim this food donation for your shelter?')) return;
    
    const formData = new FormData();
    formData.append('donation_id', donationId);
    
    fetch('/api/claim', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('Claimed! ' + data.message);
            window.location.reload();
        } else {
            alert('Error: ' + data.message);
        }
    });
}

// 3. Delivery Status Update
function updateDeliveryStatus(deliveryId, newStatus) {
    const formData = new FormData();
    formData.append('delivery_id', deliveryId);
    formData.append('status', newStatus);
    
    fetch('/api/delivery/status', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('Delivery updated: ' + data.message);
            window.location.reload();
        } else {
            alert('Error: ' + data.message);
        }
    });
}

// 4. Open Receiver Verification Modal
function openVerifyModal(donationId, foodName) {
    document.getElementById('verify-donation-id').value = donationId;
    document.getElementById('verify-food-name').textContent = foodName;
    openModal('verifyModal');
}

// 5. Submit Receiver Verification & Feedback
function submitVerification(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    
    fetch('/api/verify', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('Verified! ' + data.message);
            window.location.reload();
        } else {
            alert('Error: ' + data.message);
        }
    });
}

// 6. Simulated OTP Trigger
function triggerSimulatedOTP() {
    const mobile = document.getElementById('mobile-input').value;
    if (!mobile || mobile.length < 10) {
        alert('Please enter a valid 10-digit mobile number first.');
        return;
    }
    
    const otpDisplay = document.getElementById('simulated-otp-box');
    if (otpDisplay) {
        otpDisplay.style.display = 'block';
        otpDisplay.innerHTML = `<div class="alert alert-info" style="margin-top: 10px;">
            <strong>Simulated SMS OTP Sent:</strong> <span style="font-size: 1.2rem; letter-spacing: 2px;">123456</span><br>
            <small>(Prototype Mode: Enter 123456 below to complete registration)</small>
        </div>`;
    }
    document.getElementById('otp-input').value = '123456';
}

// 7. Admin NGO Verification Toggle
function adminVerifyNGO(ngoId, status) {
    const formData = new FormData();
    formData.append('ngo_id', ngoId);
    formData.append('status', status);
    
    fetch('/api/admin/ngo/verify', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('NGO verification updated.');
            window.location.reload();
        }
    });
}
