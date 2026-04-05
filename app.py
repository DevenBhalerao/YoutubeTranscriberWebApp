import streamlit as st
import yt_dlp
import requests
import os

st.set_page_config(page_title="YouTube Polyglot", page_icon="🌐", layout="centered")

# --- CUSTOM CSS FOR SLEEK UI ---
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        font-weight: 800;
        text-align: center;
        background: -webkit-linear-gradient(45deg, #FF512F, #DD2476);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0rem;
    }
    .sub-title {
        text-align: center;
        color: #6c757d;
        font-size: 1.1rem;
        margin-bottom: 2rem;
        margin-top: 0.5rem;
    }
    .stButton>button {
        background: linear-gradient(45deg, #FF512F, #DD2476);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(221, 36, 118, 0.4);
        color: white;
        border: none;
    }
    .result-box {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #DD2476;
        color: #333;
        font-size: 1.05rem;
        line-height: 1.6;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">YouTube Polyglot</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Extract, Transcribe & Translate Indian Languages using <b>Sarvam AI</b></div>', unsafe_allow_html=True)

# --- SIDEBAR: CONFIGURATION ---
st.sidebar.image("https://cdn.prod.website-files.com/6571a067332f146f414e21e7/6571a3de6da36195fb2400da_Sarvam%20AI%20Logo.svg", width=150)
with st.sidebar.expander("⚙️ Configuration", expanded=True):
    api_key = st.text_input("Sarvam API Key", type="password")
    st.markdown("Get your API key from Sarvam AI")
    st.warning("Note: yt-dlp requires `ffmpeg` to be installed on your system to extract audio properly.")

# --- MAIN UI: INPUTS ---
url = st.text_input("YouTube Video URL", placeholder="https://www.youtube.com/watch?v=...")

LANGUAGES = {
    "Hindi": "hi-IN",
    "Bengali": "bn-IN",
    "Gujarati": "gu-IN",
    "Kannada": "kn-IN",
    "Malayalam": "ml-IN",
    "Marathi": "mr-IN",
    "Odia": "or-IN",
    "Punjabi": "pa-IN",
    "Tamil": "ta-IN",
    "Telugu": "te-IN"
}

col1, col2 = st.columns(2)
with col1:
    source_lang_name = st.selectbox("Source Video Language", ["English"] + list(LANGUAGES.keys()))
    source_lang_code = "en-IN" if source_lang_name == "English" else LANGUAGES[source_lang_name]

with col2:
    target_lang_name = st.selectbox("Translate To", list(LANGUAGES.keys()))
    target_lang_code = LANGUAGES[target_lang_name]

# --- HELPER FUNCTIONS ---
def download_audio(youtube_url):
    """Downloads the best audio from YouTube and saves it as a WAV file."""
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        'outtmpl': 'temp_audio.%(ext)s',
        'quiet': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([youtube_url])
    return 'temp_audio.wav'

def transcribe_audio(file_path, key):
    """Uses Sarvam's Speech-to-Text API to transcribe audio."""
    url = "https://api.sarvam.ai/speech-to-text"
    headers = {"api-subscription-key": key}
    # Sarvam recommends Saaras v3 for S2T
    data = {"model": "saaras:v3"} 
    
    with open(file_path, "rb") as f:
        files = {"file": ("temp_audio.wav", f, "audio/wav")}
        response = requests.post(url, headers=headers, data=data, files=files)
    
    if response.status_code == 200:
        return response.json().get("transcript", "")
    else:
        st.error(f"Transcription failed: {response.text}")
        return None

def translate_text(text, source_code, target_code, key):
    """Uses Sarvam's Translate API to translate the text payload."""
    url = "https://api.sarvam.ai/translate"
    headers = {
        "api-subscription-key": key,
        "Content-Type": "application/json"
    }
    payload = {
        "input": text,
        "source_language_code": source_code,
        "target_language_code": target_code,
        "speaker_gender": "Male",
        "mode": "formal",
        "model": "sarvam-translate:v1"
        }
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        res_data = response.json()
        return res_data.get("translated_text", res_data.get("translations", [""])[0] if res_data.get("translations") else "")
    else:
        st.error(f"Translation failed: {response.text}")
        return None

# --- APP EXECUTION FLOW ---
st.markdown("<br>", unsafe_allow_html=True)
if st.button("🚀 Process Video", use_container_width=True):
    if not api_key:
        st.error("⚠️ Please enter your Sarvam API Key in the sidebar.")
    elif not url:
        st.error("⚠️ Please enter a YouTube URL.")
    else:
        with st.status("⚙️ Processing your video...", expanded=True) as status:
            st.write("📥 Downloading audio from YouTube...")
            try:
                audio_path = download_audio(url)
            except Exception as e:
                status.update(label="Error downloading video", state="error")
                st.error(f"Error downloading video: {e}")
                st.stop()

            st.write("🎙️ Transcribing audio using Sarvam AI (saaras:v3)...")
            transcript = transcribe_audio(audio_path, api_key)
            
            translation = None
            if transcript and source_lang_code != target_lang_code:
                st.write(f"🌐 Translating to {target_lang_name} using Sarvam AI...")
                translation = translate_text(transcript, source_lang_code, target_lang_code, api_key)
            
            status.update(label="✨ Processing Complete!", state="complete", expanded=False)

        if transcript:
            st.subheader("📝 Original Transcription")
            st.markdown(f'<div class="result-box">{transcript}</div>', unsafe_allow_html=True)

            if translation:
                st.subheader(f"🗣️ Translation ({target_lang_name})")
                st.markdown(f'<div class="result-box" style="border-left-color: #FF512F;">{translation}</div>', unsafe_allow_html=True)
            elif source_lang_code == target_lang_code:
                st.info("ℹ️ Source and Target languages are the same. Translation skipped.")
        
        # Cleanup the temporary audio file
        if os.path.exists(audio_path):
            os.remove(audio_path)