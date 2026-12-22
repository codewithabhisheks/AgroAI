import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path="backend/.env")

try:
    API_KEY = os.getenv("GEMINI_API_KEY")
    genai.configure(api_key=API_KEY)
   
    print("Testing OLD SDK with gemini-1.5-flash...")
    model = genai.GenerativeModel('gemini-1.5-flash')
    response = model.generate_content("Reply with 'Kisan AI AgroCare is Online'")
    
    with open("old_sdk_result.txt", "w") as f:
        f.write(f"Response: {response.text}\nSUCCESS")

except Exception as e:
    with open("old_sdk_result.txt", "w") as f:
        f.write(f"ERROR: {e}")
