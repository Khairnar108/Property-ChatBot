function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
}
const csrftoken = getCookie('csrftoken');

const chatWindow = document.getElementById('chat-window');
const chatForm = document.getElementById('chat-form');
const chatText = document.getElementById('chat-text');
const cardTemplate = document.getElementById('property-card-template');
const micBtn = document.getElementById('mic-btn');
const micStatus = document.getElementById('mic-status');

const bookingModal = document.getElementById('booking-modal');
const bookingForm = document.getElementById('booking-form');
const cancelBooking = document.getElementById('cancel-booking');
const bookingImage = document.getElementById('booking-image');
const bookingTitle = document.getElementById('booking-title');

const detailModal = document.getElementById('detail-modal');
const closeDetail = document.getElementById('close-detail');

const PLACEHOLDER_IMAGE = 'data:image/svg+xml;utf8,' + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 260"><rect width="400" height="260" fill="#e4e1d6"/><text x="200" y="135" font-family="sans-serif" font-size="16" fill="#9a9686" text-anchor="middle">No photo yet</text></svg>'
);

let activePropertyId = null;
let activePropertyData = null;

function appendMessage(text, sender) {
    const div = document.createElement('div');
    div.className = `message ${sender}`;
    const p = document.createElement('p');
    p.textContent = text;
    div.appendChild(p);
    chatWindow.appendChild(div);
    chatWindow.scrollTop = chatWindow.scrollHeight;
    return div;
}

function speak(text) {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = 1;
    window.speechSynthesis.speak(utter);
}

// --- 3D tilt effect on card hover ---
function attachTilt(card) {
    card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        const rotateX = ((y / rect.height) - 0.5) * -10;
        const rotateY = ((x / rect.width) - 0.5) * 10;
        card.style.transform = `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale(1.02)`;
    });
    card.addEventListener('mouseleave', () => {
        card.style.transform = 'perspective(800px) rotateX(0) rotateY(0) scale(1)';
    });
}

async function toggleSave(propId, btn) {
    const res = await fetch(`/api/save/${propId}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrftoken },
    });
    const data = await res.json();
    btn.innerHTML = data.saved ? '&#9829;' : '&#9825;';
    btn.classList.toggle('saved', data.saved);
}

function openBookingModal(prop) {
    activePropertyId = prop.id;
    bookingTitle.textContent = `Schedule a visit - ${prop.title}`;
    if (prop.image) {
        bookingImage.src = prop.image;
        bookingImage.classList.remove('hidden');
    } else {
        bookingImage.classList.add('hidden');
    }
    detailModal.classList.add('hidden');
    bookingModal.classList.remove('hidden');
}

async function openDetailModal(propId) {
    const res = await fetch(`/api/property/${propId}/`);
    if (!res.ok) return;
    const prop = await res.json();
    activePropertyData = prop;

    document.getElementById('detail-image').src = prop.image || PLACEHOLDER_IMAGE;
    document.getElementById('detail-title').textContent = prop.title;
    document.getElementById('detail-meta').textContent =
        `${prop.type} - ${prop.purpose} - ${prop.city}${prop.area ? ', ' + prop.area : ''} - ${prop.bedrooms} BHK, ${prop.bathrooms} bath - ${prop.furnished}${prop.parking ? ' - Parking available' : ''}`;
    document.getElementById('detail-price').textContent = `Price: Rs. ${prop.price.toLocaleString()}`;
    document.getElementById('detail-description').textContent = prop.description || 'No description provided.';
    document.getElementById('detail-amenities').textContent =
        prop.amenities.length ? `Amenities: ${prop.amenities.join(', ')}` : '';

    const contactLink = document.getElementById('detail-contact');
    if (prop.contact_number) {
        contactLink.href = `tel:${prop.contact_number}`;
        contactLink.textContent = `Contact owner: ${prop.contact_number}`;
        contactLink.classList.remove('hidden');
    } else {
        contactLink.classList.add('hidden');
    }

    document.getElementById('detail-book-btn').onclick = () => openBookingModal(prop);

    detailModal.classList.remove('hidden');
}

closeDetail.addEventListener('click', () => detailModal.classList.add('hidden'));
detailModal.addEventListener('click', (e) => { if (e.target === detailModal) detailModal.classList.add('hidden'); });

function renderProperties(properties) {
    if (!properties.length) return;
    const wrap = document.createElement('div');
    wrap.className = 'message bot property-results';
    properties.forEach(prop => {
        const card = cardTemplate.content.cloneNode(true);
        const cardEl = card.querySelector('.property-card');

        const img = card.querySelector('.p-image');
        img.src = prop.image || PLACEHOLDER_IMAGE;

        const badge = card.querySelector('.score-badge');
        badge.textContent = `${prop.match_score}%`;
        if (prop.is_suggestion) badge.classList.add('suggestion');
        else if (prop.match_score < 70) badge.classList.add('low');

        const saveBtn = card.querySelector('.save-btn');
        if (prop.is_saved) {
            saveBtn.innerHTML = '&#9829;';
            saveBtn.classList.add('saved');
        }
        saveBtn.addEventListener('click', () => toggleSave(prop.id, saveBtn));

        card.querySelector('.p-title').textContent = prop.title + (prop.is_suggestion ? ' (suggestion)' : '');
        card.querySelector('.p-meta').textContent =
            `${prop.type} - ${prop.purpose} - ${prop.city}${prop.area ? ', ' + prop.area : ''} - ${prop.bedrooms} BHK - ${prop.furnished}`;
        card.querySelector('.p-price').textContent = `Rs. ${prop.price.toLocaleString()}`;
        card.querySelector('.p-matched').textContent = prop.matched.length ? `Matched: ${prop.matched.join(', ')}` : '';
        card.querySelector('.p-missed').textContent = prop.missed.length ? `Missed: ${prop.missed.join(', ')}` : '';

        card.querySelector('.details-btn').addEventListener('click', () => openDetailModal(prop.id));
        card.querySelector('.book-btn').addEventListener('click', () => openBookingModal(prop));

        wrap.appendChild(card);
    });
    chatWindow.appendChild(wrap);
    chatWindow.scrollTop = chatWindow.scrollHeight;

    // attach 3D tilt after the cards are actually in the DOM
    wrap.querySelectorAll('.property-card').forEach(attachTilt);
}

async function sendMessage(text) {
    appendMessage(text, 'user');
    chatText.value = '';

    const res = await fetch('/api/chat/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrftoken },
        body: JSON.stringify({ message: text }),
    });
    const data = await res.json();
    if (data.error) {
        appendMessage('Sorry, something went wrong: ' + data.error, 'bot');
        return;
    }
    appendMessage(data.reply, 'bot');
    speak(data.reply);
    renderProperties(data.properties || []);
}

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = chatText.value.trim();
    if (text) sendMessage(text);
});

// --- Voice input (Web Speech API) ---
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognizer = null;
if (SpeechRecognition) {
    recognizer = new SpeechRecognition();
    recognizer.lang = 'en-IN';
    recognizer.interimResults = false;
    recognizer.maxAlternatives = 1;

    recognizer.onstart = () => {
        micBtn.classList.add('listening');
        micStatus.textContent = 'Listening...';
    };
    recognizer.onerror = (e) => {
        micStatus.textContent = 'Voice input error: ' + e.error;
        micBtn.classList.remove('listening');
    };
    recognizer.onend = () => {
        micBtn.classList.remove('listening');
    };
    recognizer.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        micStatus.textContent = 'Heard: "' + transcript + '"';
        sendMessage(transcript);
    };

    micBtn.addEventListener('click', () => {
        try { recognizer.start(); } catch (err) { /* already started */ }
    });
} else {
    micBtn.disabled = true;
    micStatus.textContent = 'Voice input not supported in this browser - try Chrome.';
}

// --- Booking modal ---
cancelBooking.addEventListener('click', () => {
    bookingModal.classList.add('hidden');
    bookingForm.reset();
});
bookingModal.addEventListener('click', (e) => { if (e.target === bookingModal) { bookingModal.classList.add('hidden'); bookingForm.reset(); } });

bookingForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        visit_date: document.getElementById('visit-date').value,
        visit_time: document.getElementById('visit-time').value,
        phone_number: document.getElementById('phone-number').value,
    };
    const res = await fetch(`/api/book/${activePropertyId}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrftoken },
        body: JSON.stringify(payload),
    });
    const data = await res.json();
    bookingModal.classList.add('hidden');
    bookingForm.reset();
    if (data.success) {
        appendMessage('Your visit has been booked. Booking ID #' + data.booking_id, 'bot');
        speak('Your visit has been booked.');
    } else {
        appendMessage('Booking failed: ' + (data.error || 'unknown error'), 'bot');
    }
});
