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
    
    print("Response:", response.text)
    print("SUCCESS")

except Exception as e:
    print("\nERROR:", e)
