import os
from urllib.parse import urlparse, parse_qs

import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai
from youtube_transcript_api import YouTubeTranscriptApi

# Load environment variables from .env
load_dotenv()

# Configure Gemini API
api_key = os.getenv("GOOGLE_API_KEY")
if genai is None:
    st.error("Missing package `google-generative-ai`. Install with: `pip install google-generative-ai`.")
elif not api_key:
    st.error("GOOGLE_API_KEY is not set in environment variables.")
else:
    genai.configure(api_key=api_key)

# Prompt for summarization
prompt = """
You are a YouTube video summarizer. You will take the transcript text
and summarize the entire video, providing the important summary in bullet points
within 250 words. Please provide the summary of the text given here:
"""

# -------- Helper to get YouTube video ID --------
def get_video_id(youtube_url: str) -> str:
    parsed = urlparse(youtube_url)

    # youtu.be/VIDEO_ID
    if parsed.hostname in ["youtu.be"]:
        return parsed.path.lstrip("/")

    # www.youtube.com/watch?v=VIDEO_ID
    if "watch" in parsed.path:
        return parse_qs(parsed.query).get("v", [""])[0]

    # shorts or other paths: /shorts/VIDEO_ID etc.
    parts = [p for p in parsed.path.split("/") if p]
    if parts:
        return parts[-1]

    return ""

# -------- Get transcript from YouTube --------
def extract_transcript_details(youtube_video_url: str) -> str:
    try:
        video_id = get_video_id(youtube_video_url)
        if not video_id:
            raise ValueError("Could not extract video ID from the provided URL.")

        ytt_api = YouTubeTranscriptApi()
        # languages=["en"] if you prefer English
        fetched_transcript = ytt_api.fetch(video_id)

        transcript = ""
        for snippet in fetched_transcript:
            # Newer versions: snippet is an object, use .text
            transcript += " " + snippet.text

        return transcript.strip()

    except Exception as e:
        raise e

# -------- Get summary from Gemini --------
def generate_gemini_content(transcript_text: str, prompt: str) -> str:
    # Use a valid, current model name
    model = genai.GenerativeModel(model_name="gemini-flash-latest")
    # If your key supports it and you want higher quality, you can try:
    # model = genai.GenerativeModel(model_name="gemini-pro-latest")

    response = model.generate_content(prompt + transcript_text)
    return response.text

# -------- Streamlit UI --------
st.title("YouTube Transcript to Detailed Notes Converter")

youtube_link = st.text_input("Enter YouTube Video Link:")

if youtube_link:
    video_id = get_video_id(youtube_link)
    if video_id:
        thumb_url = f"http://img.youtube.com/vi/{video_id}/0.jpg"
        st.image(thumb_url, width=600)
    else:
        st.warning("Could not detect a valid YouTube video ID from this link.")

if st.button("Get Detailed Notes"):
    if genai is None:
        st.error("Cannot run: missing package `google-generative-ai`. Install with `pip install google-generative-ai` and restart.")
    elif not api_key:
        st.error("Cannot call Gemini API because GOOGLE_API_KEY is missing.")
    elif not youtube_link:
        st.error("Please enter a YouTube video link.")
    else:
        try:
            transcript_text = extract_transcript_details(youtube_link)
            if not transcript_text:
                st.error("Transcript not found or is empty for this video.")
            else:
                summary = generate_gemini_content(transcript_text, prompt)
                st.markdown("## Detailed Notes:")
                st.write(summary)
        except Exception as e:
            st.error(f"Error fetching transcript or generating summary: {e}")
