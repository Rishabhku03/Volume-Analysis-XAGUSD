
import google.generativeai as genai
import os

# Hardcode key here for the test script since streamlit secrets aren't loaded
api_key = "AIzaSyBaSs8l2Rwp972-cgtCpUDEhKUNQG3ct7k" 
genai.configure(api_key=api_key)

print("Listing available models...")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(m.name)
except Exception as e:
    print(f"Error: {e}")
