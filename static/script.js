// Emotion emojis and descriptions
const emotionData = {
    'happy': {
        icon: '😊',
        description: "You're feeling great! Let's play some upbeat music!"
    },
    'sad': {
        icon: '😢',
        description: "It's okay to feel down. Here's some comforting music."
    },
    'angry': {
        icon: '😠',
        description: "Let's channel that energy! Here's some powerful music."
    },
    'neutral': {
        icon: '😐',
        description: "Feeling balanced? Here's some chill music for you."
    },
    'surprise': {
        icon: '😲',
        description: "Wow! Let's match that energy with exciting music!"
    },
    'fear': {
        icon: '😨',
        description: "Don't worry! Here's some empowering music for courage."
    },
    'disgust': {
        icon: '😖',
        description: "Let's shake it off! Here's some edgy music."
    }
};

// Start emotion detection
async function startDetection() {
    const detectBtn = document.getElementById('detectBtn');
    const cameraPlaceholder = document.getElementById('cameraPlaceholder');
    const videoContainer = document.getElementById('videoContainer');
    const emotionDisplay = document.getElementById('emotionDisplay');
    const songsSection = document.getElementById('songsSection');

    // Hide previous results
    emotionDisplay.style.display = 'none';
    songsSection.style.display = 'none';

    // Show video feed
    cameraPlaceholder.style.display = 'none';
    videoContainer.style.display = 'block';
    detectBtn.disabled = true;
    detectBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Detecting...';

    try {
        // Start detection
        const response = await fetch('/start_detection', {
            method: 'POST',
        });

        if (response.ok) {
            // Start video feed and poll for results
            startVideoFeed();
            pollForEmotion();
        } else {
            throw new Error('Failed to start detection');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to start detection. Please try again.');
        resetUI();
    }
}

// Stream video feed
let videoFeedInterval;
function startVideoFeed() {
    const videoFeed = document.getElementById('videoFeed');
    const currentEmotionEl = document.getElementById('currentEmotion');
    
    videoFeedInterval = setInterval(async () => {
        try {
            const response = await fetch('/video_feed');
            const data = await response.json();
            
            if (data.frame) {
                videoFeed.src = 'data:image/jpeg;base64,' + data.frame;
            }
        } catch (error) {
            console.error('Error fetching video feed:', error);
        }
    }, 100); // Update every 100ms
}

function stopVideoFeed() {
    if (videoFeedInterval) {
        clearInterval(videoFeedInterval);
        videoFeedInterval = null;
    }
}

// Poll for emotion detection results
async function pollForEmotion() {
    const maxAttempts = 120; // 120 attempts * 500ms = 60 seconds
    let attempts = 0;
    const currentEmotionEl = document.getElementById('currentEmotion');

    const interval = setInterval(async () => {
        attempts++;

        try {
            const response = await fetch('/get_emotion');
            const data = await response.json();

            // Update current emotion display
            if (data.detecting && data.current_emotion) {
                currentEmotionEl.textContent = `Detecting: ${data.current_emotion.toUpperCase()}`;
            }

            if (data.detected && data.emotion) {
                clearInterval(interval);
                stopVideoFeed();
                displayResults(data.emotion, data.songs, data.has_local_songs);
            } else if (attempts >= maxAttempts) {
                clearInterval(interval);
                stopVideoFeed();
                alert('Detection timeout. Please try again and make sure your face is visible to the camera.');
                resetUI();
            }
        } catch (error) {
            console.error('Error polling:', error);
            clearInterval(interval);
            stopVideoFeed();
            alert('An error occurred. Please try again.');
            resetUI();
        }
    }, 500);
}

// Display detection results
function displayResults(emotion, songs, hasLocalSongs) {
    const emotionIcon = document.getElementById('emotionIcon');
    const emotionText = document.getElementById('emotionText');
    const emotionDescription = document.getElementById('emotionDescription');
    const emotionDisplay = document.getElementById('emotionDisplay');
    const songsSection = document.getElementById('songsSection');
    const songsGrid = document.getElementById('songsGrid');
    const videoContainer = document.getElementById('videoContainer');
    const detectBtn = document.getElementById('detectBtn');

    // Hide video container
    videoContainer.style.display = 'none';

    // Update emotion display
    const emotionInfo = emotionData[emotion] || emotionData['neutral'];
    emotionIcon.textContent = emotionInfo.icon;
    emotionText.textContent = emotion.charAt(0).toUpperCase() + emotion.slice(1);
    
    if (hasLocalSongs) {
        emotionDescription.textContent = `Playing from your ${emotion} playlist!`;
    } else {
        emotionDescription.textContent = `No songs found in your ${emotion} folder. Please add some songs!`;
    }
    
    emotionDisplay.style.display = 'block';

    // Display songs
    songsGrid.innerHTML = '';
    if (songs.length > 0) {
        songs.forEach((song, index) => {
            const songCard = createSongCard(song, index, emotion, hasLocalSongs);
            songsGrid.appendChild(songCard);
        });
        songsSection.style.display = 'block';

        // Auto-play first song immediately
        playLocalSong(emotion, songs[0].filename);
    } else {
        songsSection.style.display = 'none';
    }

    // Update button
    detectBtn.disabled = false;
    detectBtn.innerHTML = '<i class="fas fa-redo"></i> Detect Again';
    detectBtn.onclick = resetDetection;
}

// Create song card element
function createSongCard(song, index, emotion, isLocal) {
    const card = document.createElement('div');
    card.className = 'song-card';
    card.style.animationDelay = `${index * 0.1}s`;
    
    const displayTitle = song.title.length > 30 ? song.title.substring(0, 30) + '...' : song.title;
    
    card.innerHTML = `
        <div class="song-image-placeholder">
            <i class="fas fa-music fa-4x"></i>
        </div>
        <div class="song-info">
            <div class="song-title" title="${song.title}">${displayTitle}</div>
            <div class="song-artist">Local File</div>
            <button class="play-btn" onclick="playLocalSong('${emotion}', '${song.filename}')">
                <i class="fas fa-play"></i> Play Now
            </button>
        </div>
    `;
    
    return card;
}

// Current audio player
let currentAudio = null;

// Play local song
function playLocalSong(emotion, filename) {
    // Stop current audio if playing
    if (currentAudio) {
        currentAudio.pause();
        currentAudio = null;
    }
    
    // Create new audio element
    currentAudio = new Audio(`/play_song/${emotion}/${filename}`);
    currentAudio.play().catch(error => {
        console.error('Error playing audio:', error);
        alert('Failed to play the song. Make sure the file exists and is a valid audio format.');
    });
    
    // Show notification
    showNotification(`Now Playing: ${decodeURIComponent(filename)}`);
}

// Show notification
function showNotification(message) {
    const notification = document.createElement('div');
    notification.className = 'notification';
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        bottom: 30px;
        right: 30px;
        background: var(--accent-color);
        color: #000000;
        padding: 15px 25px;
        border-radius: 5px;
        box-shadow: 0 0 20px rgba(0, 255, 0, 0.5);
        z-index: 10000;
        font-weight: 600;
        animation: slideIn 0.3s ease;
        border: 2px solid var(--border-color);
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Reset detection
async function resetDetection() {
    try {
        await fetch('/reset', {
            method: 'POST',
        });
        resetUI();
    } catch (error) {
        console.error('Error resetting:', error);
        resetUI();
    }
}

// Reset UI to initial state
function resetUI() {
    const detectBtn = document.getElementById('detectBtn');
    const cameraPlaceholder = document.getElementById('cameraPlaceholder');
    const videoContainer = document.getElementById('videoContainer');
    const emotionDisplay = document.getElementById('emotionDisplay');
    const songsSection = document.getElementById('songsSection');

    stopVideoFeed();
    
    cameraPlaceholder.style.display = 'block';
    videoContainer.style.display = 'none';
    emotionDisplay.style.display = 'none';
    songsSection.style.display = 'none';

    detectBtn.disabled = false;
    detectBtn.innerHTML = '<i class="fas fa-play"></i> Detect My Emotion';
    detectBtn.onclick = startDetection;

    // Stop any playing audio
    if (currentAudio) {
        currentAudio.pause();
        currentAudio = null;
    }

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Add CSS animation for song cards
const style = document.createElement('style');
style.textContent = `
    .song-card {
        animation: fadeInUp 0.5s ease forwards;
        opacity: 0;
    }
`;
document.head.appendChild(style);
