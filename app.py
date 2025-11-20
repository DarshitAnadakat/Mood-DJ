from flask import Flask, render_template, Response, jsonify, request
import cv2
from deepface import DeepFace
import threading
import time
import json
import os
import random
import base64

app = Flask(__name__)

# Global variables
current_emotion = None
emotion_detected = False
camera_active = False
video_frame = None
current_detected_emotion = None

# Path to local song folders
SONGS_BASE_PATH = os.path.join(os.path.dirname(__file__), 'songs')

# Supported audio formats
AUDIO_FORMATS = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac'}

def get_local_songs(emotion):
    """Get list of songs from local folder based on emotion"""
    emotion_folder = os.path.join(SONGS_BASE_PATH, emotion)
    songs = []
    
    if os.path.exists(emotion_folder):
        for file in os.listdir(emotion_folder):
            file_ext = os.path.splitext(file)[1].lower()
            if file_ext in AUDIO_FORMATS:
                songs.append({
                    'title': os.path.splitext(file)[0],
                    'path': os.path.join(emotion_folder, file),
                    'filename': file
                })
    
    return songs

song_recommendations = {
    'happy': [
        {'title': 'Happy', 'artist': 'Pharrell Williams', 'url': 'https://www.youtube.com/results?search_query=happy+pharrell+williams', 'image': 'https://img.youtube.com/vi/ZbZSe6N_BXs/maxresdefault.jpg'},
        {'title': 'Good Vibrations', 'artist': 'The Beach Boys', 'url': 'https://www.youtube.com/results?search_query=good+vibrations+beach+boys', 'image': 'https://img.youtube.com/vi/Eab_beh07HU/maxresdefault.jpg'},
        {'title': 'Walking on Sunshine', 'artist': 'Katrina and the Waves', 'url': 'https://www.youtube.com/results?search_query=walking+on+sunshine', 'image': 'https://img.youtube.com/vi/iPUmE-tne5U/maxresdefault.jpg'},
        {'title': "Don't Stop Me Now", 'artist': 'Queen', 'url': 'https://www.youtube.com/results?search_query=dont+stop+me+now+queen', 'image': 'https://img.youtube.com/vi/HgzGwKwLmgM/maxresdefault.jpg'},
        {'title': 'Uptown Funk', 'artist': 'Bruno Mars', 'url': 'https://www.youtube.com/results?search_query=uptown+funk+bruno+mars', 'image': 'https://img.youtube.com/vi/OPf0YbXqDm0/maxresdefault.jpg'}
    ],
    'sad': [
        {'title': 'Someone Like You', 'artist': 'Adele', 'url': 'https://www.youtube.com/results?search_query=someone+like+you+adele', 'image': 'https://img.youtube.com/vi/hLQl3WQQoQ0/maxresdefault.jpg'},
        {'title': 'The Night We Met', 'artist': 'Lord Huron', 'url': 'https://www.youtube.com/results?search_query=the+night+we+met', 'image': 'https://img.youtube.com/vi/KtlgYxa6BMU/maxresdefault.jpg'},
        {'title': 'Fix You', 'artist': 'Coldplay', 'url': 'https://www.youtube.com/results?search_query=fix+you+coldplay', 'image': 'https://img.youtube.com/vi/k4V3Mo61fJM/maxresdefault.jpg'},
        {'title': 'Hurt', 'artist': 'Johnny Cash', 'url': 'https://www.youtube.com/results?search_query=hurt+johnny+cash', 'image': 'https://img.youtube.com/vi/8AHCfZTRGiI/maxresdefault.jpg'},
        {'title': 'Tears in Heaven', 'artist': 'Eric Clapton', 'url': 'https://www.youtube.com/results?search_query=tears+in+heaven', 'image': 'https://img.youtube.com/vi/JxPj3GAYYZ0/maxresdefault.jpg'}
    ],
    'angry': [
        {'title': 'Break Stuff', 'artist': 'Limp Bizkit', 'url': 'https://www.youtube.com/results?search_query=break+stuff+limp+bizkit', 'image': 'https://img.youtube.com/vi/ZpUYjpKg9KY/maxresdefault.jpg'},
        {'title': 'Killing in the Name', 'artist': 'Rage Against the Machine', 'url': 'https://www.youtube.com/results?search_query=killing+in+the+name', 'image': 'https://img.youtube.com/vi/bWXazVhlyxQ/maxresdefault.jpg'},
        {'title': 'Bodies', 'artist': 'Drowning Pool', 'url': 'https://www.youtube.com/results?search_query=bodies+drowning+pool', 'image': 'https://img.youtube.com/vi/04F4xlWSFh0/maxresdefault.jpg'},
        {'title': 'Numb', 'artist': 'Linkin Park', 'url': 'https://www.youtube.com/results?search_query=numb+linkin+park', 'image': 'https://img.youtube.com/vi/kXYiU_JCYtU/maxresdefault.jpg'},
        {'title': 'Enter Sandman', 'artist': 'Metallica', 'url': 'https://www.youtube.com/results?search_query=enter+sandman+metallica', 'image': 'https://img.youtube.com/vi/CD-E-LDc384/maxresdefault.jpg'}
    ],
    'neutral': [
        {'title': 'Weightless', 'artist': 'Marconi Union', 'url': 'https://www.youtube.com/results?search_query=weightless+marconi+union', 'image': 'https://img.youtube.com/vi/UfcAVejslrU/maxresdefault.jpg'},
        {'title': 'Breathe', 'artist': 'Télépopmusik', 'url': 'https://www.youtube.com/results?search_query=breathe+telepopmusik', 'image': 'https://img.youtube.com/vi/vyut3GyQtn0/maxresdefault.jpg'},
        {'title': 'Clair de Lune', 'artist': 'Debussy', 'url': 'https://www.youtube.com/results?search_query=clair+de+lune+debussy', 'image': 'https://img.youtube.com/vi/CvFH_6DNRCY/maxresdefault.jpg'},
        {'title': 'Sunset Lover', 'artist': 'Petit Biscuit', 'url': 'https://www.youtube.com/results?search_query=sunset+lover+petit+biscuit', 'image': 'https://img.youtube.com/vi/wuCK-oiE3rM/maxresdefault.jpg'},
        {'title': 'River Flows in You', 'artist': 'Yiruma', 'url': 'https://www.youtube.com/results?search_query=river+flows+in+you', 'image': 'https://img.youtube.com/vi/7maJOI3QMu0/maxresdefault.jpg'}
    ],
    'surprise': [
        {'title': 'Mr. Blue Sky', 'artist': 'Electric Light Orchestra', 'url': 'https://www.youtube.com/results?search_query=mr+blue+sky', 'image': 'https://img.youtube.com/vi/aQUlA8Hcv4s/maxresdefault.jpg'},
        {'title': 'September', 'artist': 'Earth Wind & Fire', 'url': 'https://www.youtube.com/results?search_query=september+earth+wind+fire', 'image': 'https://img.youtube.com/vi/Gs069dndIYk/maxresdefault.jpg'},
        {'title': 'I Gotta Feeling', 'artist': 'Black Eyed Peas', 'url': 'https://www.youtube.com/results?search_query=i+gotta+feeling', 'image': 'https://img.youtube.com/vi/uSD4vsh1zDA/maxresdefault.jpg'},
        {'title': 'Dynamite', 'artist': 'BTS', 'url': 'https://www.youtube.com/results?search_query=dynamite+bts', 'image': 'https://img.youtube.com/vi/gdZLi9oWNZg/maxresdefault.jpg'},
        {'title': 'Celebration', 'artist': 'Kool & The Gang', 'url': 'https://www.youtube.com/results?search_query=celebration+kool+gang', 'image': 'https://img.youtube.com/vi/3GwjfUFyY6M/maxresdefault.jpg'}
    ],
    'fear': [
        {'title': 'Breathe Me', 'artist': 'Sia', 'url': 'https://www.youtube.com/results?search_query=breathe+me+sia', 'image': 'https://img.youtube.com/vi/SFGvmrJ5rjM/maxresdefault.jpg'},
        {'title': 'Shake It Out', 'artist': 'Florence + The Machine', 'url': 'https://www.youtube.com/results?search_query=shake+it+out+florence', 'image': 'https://img.youtube.com/vi/WbN0nX61rIs/maxresdefault.jpg'},
        {'title': 'Brave', 'artist': 'Sara Bareilles', 'url': 'https://www.youtube.com/results?search_query=brave+sara+bareilles', 'image': 'https://img.youtube.com/vi/QUQsqBqxoR4/maxresdefault.jpg'},
        {'title': 'Fight Song', 'artist': 'Rachel Platten', 'url': 'https://www.youtube.com/results?search_query=fight+song', 'image': 'https://img.youtube.com/vi/xo1VInw-SKc/maxresdefault.jpg'},
        {'title': 'Stronger', 'artist': 'Kelly Clarkson', 'url': 'https://www.youtube.com/results?search_query=stronger+kelly+clarkson', 'image': 'https://img.youtube.com/vi/Xn676-fLq7I/maxresdefault.jpg'}
    ],
    'disgust': [
        {'title': 'Toxic', 'artist': 'Britney Spears', 'url': 'https://www.youtube.com/results?search_query=toxic+britney+spears', 'image': 'https://img.youtube.com/vi/LOZuxwVk7TU/maxresdefault.jpg'},
        {'title': 'Bad Guy', 'artist': 'Billie Eilish', 'url': 'https://www.youtube.com/results?search_query=bad+guy+billie+eilish', 'image': 'https://img.youtube.com/vi/DyDfgMOUjCI/maxresdefault.jpg'},
        {'title': 'Radioactive', 'artist': 'Imagine Dragons', 'url': 'https://www.youtube.com/results?search_query=radioactive+imagine+dragons', 'image': 'https://img.youtube.com/vi/ktvTqknDobU/maxresdefault.jpg'},
        {'title': 'Freak on a Leash', 'artist': 'Korn', 'url': 'https://www.youtube.com/results?search_query=freak+on+a+leash', 'image': 'https://img.youtube.com/vi/jRGrNDV2mKc/maxresdefault.jpg'},
        {'title': 'Smells Like Teen Spirit', 'artist': 'Nirvana', 'url': 'https://www.youtube.com/results?search_query=smells+like+teen+spirit', 'image': 'https://img.youtube.com/vi/hTWKbfoikeg/maxresdefault.jpg'}
    ]
}

# Emotion detection function with real-time video feed
def detect_emotion_from_camera():
    global current_emotion, emotion_detected, camera_active, video_frame, current_detected_emotion
    
    try:
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            camera_active = False
            return
        
        emotions_detected = []
        frame_count = 0
        max_frames = 50  # 5 seconds at ~10 fps
        start_time = time.time()
        
        while frame_count < max_frames and camera_active and (time.time() - start_time) < 5:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            faces = face_cascade.detectMultiScale(gray_frame, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
            
            detected_emotion_this_frame = None
            for (x, y, w, h) in faces:
                face_roi = rgb_frame[y:y + h, x:x + w]
                
                try:
                    result = DeepFace.analyze(face_roi, actions=['emotion'], enforce_detection=False)
                    emotion = result[0]['dominant_emotion']
                    emotions_detected.append(emotion)
                    detected_emotion_this_frame = emotion
                    
                    # Draw rectangle around face
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                    
                    # Draw emotion text with background
                    emotion_text = f"{emotion.upper()}"
                    text_size = cv2.getTextSize(emotion_text, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 2)[0]
                    text_x = x + (w - text_size[0]) // 2
                    text_y = y - 15
                    
                    # Background rectangle for text
                    cv2.rectangle(frame, (text_x - 10, text_y - text_size[1] - 10), 
                                (text_x + text_size[0] + 10, text_y + 10), (0, 255, 0), -1)
                    cv2.putText(frame, emotion_text, (text_x, text_y), 
                              cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
                except:
                    pass
            
            current_detected_emotion = detected_emotion_this_frame
            
            # Encode frame to base64 for streaming
            _, buffer = cv2.imencode('.jpg', frame)
            video_frame = base64.b64encode(buffer).decode('utf-8')
            
            frame_count += 1
            time.sleep(0.1)
        
        cap.release()
        
        if emotions_detected:
            current_emotion = max(set(emotions_detected), key=emotions_detected.count)
            emotion_detected = True
        
        camera_active = False
        video_frame = None
        
    except Exception as e:
        print(f"Error: {e}")
        camera_active = False
        video_frame = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/start_detection', methods=['POST'])
def start_detection():
    global camera_active, emotion_detected, current_emotion
    
    camera_active = True
    emotion_detected = False
    current_emotion = None
    
    # Start detection in a separate thread
    thread = threading.Thread(target=detect_emotion_from_camera)
    thread.daemon = True
    thread.start()
    
    return jsonify({'status': 'started'})

@app.route('/get_emotion', methods=['GET'])
def get_emotion():
    global current_emotion, emotion_detected, camera_active, current_detected_emotion
    
    if emotion_detected and current_emotion:
        # Get local songs
        local_songs = get_local_songs(current_emotion)
        
        # Randomly select songs to play
        if local_songs:
            random.shuffle(local_songs)
            songs_to_return = local_songs
        else:
            songs_to_return = []
        
        return jsonify({
            'emotion': current_emotion,
            'songs': songs_to_return,
            'detected': True,
            'has_local_songs': len(local_songs) > 0
        })
    elif camera_active:
        return jsonify({
            'detecting': True,
            'detected': False,
            'current_emotion': current_detected_emotion
        })
    else:
        return jsonify({
            'detected': False,
            'detecting': False
        })

@app.route('/video_feed', methods=['GET'])
def video_feed():
    """Stream video frames"""
    global video_frame
    if video_frame:
        return jsonify({'frame': video_frame})
    return jsonify({'frame': None})

@app.route('/play_song/<emotion>/<filename>')
def play_song(emotion, filename):
    """Serve audio file"""
    from flask import send_file
    song_path = os.path.join(SONGS_BASE_PATH, emotion, filename)
    if os.path.exists(song_path):
        return send_file(song_path)
    return jsonify({'error': 'Song not found'}), 404

@app.route('/reset', methods=['POST'])
def reset():
    global current_emotion, emotion_detected, camera_active
    current_emotion = None
    emotion_detected = False
    camera_active = False
    return jsonify({'status': 'reset'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
