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

let activePropertyId = null;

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

function renderProperties(properties) {
    if (!properties.length) return;
    const wrap = document.createElement('div');
    wrap.className = 'message bot';
    properties.forEach(prop => {
        const card = cardTemplate.content.cloneNode(true);
        const badge = card.querySelector('.score-badge');
        badge.textContent = `${prop.match_score}% match`;
        if (prop.is_suggestion) badge.classList.add('suggestion');
        else if (prop.match_score < 70) badge.classList.add('low');

        card.querySelector('.p-title').textContent = prop.title + (prop.is_suggestion ? ' (suggestion)' : '');
        card.querySelector('.p-meta').textContent =
            `${prop.type} - ${prop.purpose} - ${prop.city}${prop.area ? ', ' + prop.area : ''} - ${prop.bedrooms} BHK - ${prop.furnished}`;
        card.querySelector('.p-price').textContent = `Price: Rs. ${prop.price.toLocaleString()}`;
        card.querySelector('.p-matched').textContent = prop.matched.length ? `Matched: ${prop.matched.join(', ')}` : '';
        card.querySelector('.p-missed').textContent = prop.missed.length ? `Missed: ${prop.missed.join(', ')}` : '';

        const btn = card.querySelector('.book-btn');
        btn.addEventListener('click', () => {
            activePropertyId = prop.id;
            bookingModal.classList.remove('hidden');
        });

        wrap.appendChild(card);
    });
    chatWindow.appendChild(wrap);
    chatWindow.scrollTop = chatWindow.scrollHeight;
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
