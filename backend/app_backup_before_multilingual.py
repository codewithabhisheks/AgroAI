# ============================================================
# Kisan AI AgroCare - app.py
# Flask Backend
# ============================================================

import os
import io
import random
import warnings

from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    redirect,
    url_for,
    session,
    flash
)

from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image
from dotenv import load_dotenv

import mysql.connector
from google import genai

# ------------------------------------------------------------
# OPTIONAL WHISPER IMPORT
# ------------------------------------------------------------
# IMPORTANT:
# faster-whisper depends on PyAV (av), which uses native .pyd
# files on Windows.
#
# Your Windows machine is currently blocking av\index.pyd
# with:
#     WinError 4551
#
# Therefore Whisper is OPTIONAL. The Flask server will still
# start if Whisper/PyAV cannot be imported.
# ------------------------------------------------------------

WHISPER_AVAILABLE = False
WhisperModel = None
WHISPER_IMPORT_ERROR = None

try:
    from faster_whisper import WhisperModel

    WHISPER_AVAILABLE = True
    print("[OK] faster-whisper imported successfully.")

except Exception as e:
    WHISPER_AVAILABLE = False
    WHISPER_IMPORT_ERROR = str(e)

    print("=" * 70)
    print("[WARNING] faster-whisper is unavailable.")
    print(f"[WARNING] {e}")
    print("[WARNING] Flask will continue without Whisper.")
    print("=" * 70)


# ------------------------------------------------------------
# WARNINGS
# ------------------------------------------------------------

# google-genai is the current Gemini Python SDK.
# No legacy google.generativeai warning filter is needed.



# ------------------------------------------------------------
# LOAD LOCAL DATA
# ------------------------------------------------------------

try:
    import data
except Exception as e:
    print(f"[ERROR] Could not import data.py: {e}")

    # Minimal fallback so the server can still start.
    class data:
        YIELD_WORDS = [
            "yield",
            "production",
            "low yield",
            "less yield",
            "ಇಳುವರಿ"
        ]

        SOIL_WORDS = [
            "soil",
            "mud",
            "earth",
            "red soil",
            "black soil",
            "ಮಣ್ಣು"
        ]

        WATER_WORDS = [
            "water",
            "irrigation",
            "watering",
            "dry",
            "wet",
            "ನೀರು"
        ]

        PEST_WORDS = [
            "pest",
            "insect",
            "bug",
            "aphid",
            "thrips",
            "borer",
            "ಕೀಟ"
        ]

        FUNGUS_WORDS = [
            "fungus",
            "fungal",
            "blight",
            "rot",
            "mildew",
            "ಶಿಲೀಂಧ್ರ"
        ]

        LEAF_WORDS = [
            "leaf",
            "leaves",
            "yellow leaf",
            "yellow leaves",
            "spots",
            "ಎಲೆ"
        ]

        KNOWN_CROPS = [
            "tomato",
            "potato",
            "onion",
            "rice",
            "wheat",
            "maize",
            "corn",
            "cotton",
            "sugarcane",
            "groundnut",
            "peanut",
            "chilli",
            "chili",
            "brinjal",
            "eggplant",
            "banana",
            "mango",
            "grape",
            "soybean",
            "coffee",
            "tea"
        ]

        CROP_DATA = {}

        CROP_SPECIFIC_TIPS = {}


# ------------------------------------------------------------
# ENVIRONMENT VARIABLES
# ------------------------------------------------------------

load_dotenv()


# ------------------------------------------------------------
# FLASK CONFIGURATION
# ------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FRONTEND_DIR = os.path.abspath(
    os.path.join(BASE_DIR, "../frontend")
)

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path="",
    template_folder=FRONTEND_DIR
)

app.secret_key = os.getenv(
    "SECRET_KEY",
    "agroai_secret_key_secure_session"
)

CORS(app)


# ------------------------------------------------------------
# GEMINI CONFIGURATION
# ------------------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_AVAILABLE = False
gemini_client = None

if GEMINI_API_KEY:
    try:
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
        GEMINI_AVAILABLE = True
        print("[OK] Gemini API configured.")
    except Exception as e:
        GEMINI_AVAILABLE = False
        gemini_client = None
        print(f"[WARNING] Gemini configuration failed: {e}")
else:
    print("[WARNING] GEMINI_API_KEY not found.")


# ------------------------------------------------------------
# DATABASE CONFIGURATION
# ------------------------------------------------------------

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "agroai_db")


def get_db_connection():
    """
    Create a MySQL database connection.
    """

    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )


# ------------------------------------------------------------
# DATABASE LOGGING
# ------------------------------------------------------------

def log_chat(user_id, user_message, bot_reply):
    """
    Save chat history to MySQL.

    Logging errors do NOT break the chat API.
    """

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                user_message TEXT,
                bot_reply TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute(
            """
            INSERT INTO chats
                (user_id, user_message, bot_reply)
            VALUES
                (%s, %s, %s)
            """,
            (
                user_id,
                user_message,
                bot_reply
            )
        )

        conn.commit()

    except Exception as e:
        print(f"[DB LOG ERROR] {e}")

    finally:
        try:
            if cursor:
                cursor.close()
        except Exception:
            pass

        try:
            if conn and conn.is_connected():
                conn.close()
        except Exception:
            pass


# ------------------------------------------------------------
# LANGUAGE DETECTION
# ------------------------------------------------------------

def is_kannada(text):
    """
    Detect whether text contains Kannada Unicode characters.
    """

    if not text:
        return False

    for ch in text:
        if "\u0C80" <= ch <= "\u0CFF":
            return True

    return False


# ------------------------------------------------------------
# ISSUE DETECTION
# ------------------------------------------------------------

def detect_issue(text):
    """
    Detect the agricultural problem category.
    """

    if not text:
        return "general"

    text = text.lower()

    for word in getattr(data, "YIELD_WORDS", []):
        if word.lower() in text:
            return "yield"

    for word in getattr(data, "SOIL_WORDS", []):
        if word.lower() in text:
            return "soil"

    for word in getattr(data, "WATER_WORDS", []):
        if word.lower() in text:
            return "water"

    for word in getattr(data, "PEST_WORDS", []):
        if word.lower() in text:
            return "pest"

    for word in getattr(data, "FUNGUS_WORDS", []):
        if word.lower() in text:
            return "fungus"

    for word in getattr(data, "LEAF_WORDS", []):
        if word.lower() in text:
            return "leaf"

    return "general"


# ------------------------------------------------------------
# CROP EXTRACTION
# ------------------------------------------------------------

def extract_crop(text):
    """
    Try to find a known crop name in the user's message.
    """

    if not text:
        return "Crop"

    text_lower = text.lower()

    for crop in getattr(data, "KNOWN_CROPS", []):

        if crop.lower() in text_lower:
            return crop.capitalize()

    return "Crop"


# ------------------------------------------------------------
# RULE-BASED FALLBACK RESPONSE
# ------------------------------------------------------------

def generate_rule_based_response(
    crop,
    issue,
    kannada
):
    """
    Fallback response if Gemini is unavailable.
    """

    # ========================================================
    # KANNADA
    # ========================================================

    if kannada:

        if issue == "yield":

            return f"""
ನಮಸ್ಕಾರ! ನಿಮ್ಮ **{crop}** ಬೆಳೆಯಲ್ಲಿ ಇಳುವರಿ ಕಡಿಮೆ ಇರುವಂತೆ ಕಾಣುತ್ತಿದೆ. 🌾

🌱 **ಸಂಭಾವ್ಯ ಕಾರಣಗಳು:**
- ಪೋಷಕಾಂಶಗಳ ಕೊರತೆ
- ನೀರಿನ ನಿರ್ವಹಣೆ ಸರಿಯಾಗಿಲ್ಲದಿರುವುದು
- ಕೀಟ ಅಥವಾ ರೋಗದ ಸಮಸ್ಯೆ

✅ **ಮುಂದಿನ ಕ್ರಮ:**
1. ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.
2. ಗೊಬ್ಬರವನ್ನು ಮಣ್ಣಿನ ಪರೀಕ್ಷೆಯ ಆಧಾರದ ಮೇಲೆ ಬಳಸಿ.
3. ನೀರಾವರಿ ನಿಯಮಿತವಾಗಿರಲಿ.
4. ಎಲೆಗಳಲ್ಲಿ ಕಲೆ ಅಥವಾ ಕೀಟಗಳಿವೆಯೇ ಪರಿಶೀಲಿಸಿ.

📸 ಸಾಧ್ಯವಾದರೆ ಬೆಳೆಯ ಎಲೆ ಮತ್ತು ಕಾಂಡದ ಫೋಟೋ ಕಳುಹಿಸಿ.
ನಾನು ಇನ್ನಷ್ಟು ನಿರ್ದಿಷ್ಟವಾಗಿ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.
"""

        elif issue == "leaf":

            return f"""
ನಿಮ್ಮ **{crop}** ಬೆಳೆಯ ಎಲೆಗಳಲ್ಲಿ ಸಮಸ್ಯೆ ಕಂಡುಬರುತ್ತಿದೆ. 🍃

🔎 **ಸಂಭಾವ್ಯ ಕಾರಣಗಳು:**
- ಪೋಷಕಾಂಶದ ಕೊರತೆ
- ಶಿಲೀಂಧ್ರ ರೋಗ
- ಕೀಟಗಳ ಬಾಧೆ
- ನೀರಿನ ಸಮಸ್ಯೆ

✅ **ಮಾಡಬೇಕಾದದ್ದು:**
1. ಎಲೆಗಳ ಮೇಲಿನ ಕಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.
2. ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಕೀಟಗಳಿವೆಯೇ ನೋಡಿ.
3. ಅತಿಯಾಗಿ ನೀರು ಹಾಕುವುದನ್ನು ತಪ್ಪಿಸಿ.
4. ಸಾಧ್ಯವಾದರೆ ಪೀಡಿತ ಎಲೆಯ ಫೋಟೋ ಕಳುಹಿಸಿ.

⚠️ ಫೋಟೋ ಇಲ್ಲದೆ ನಿರ್ದಿಷ್ಟ ಔಷಧಿಯನ್ನು ಆಯ್ಕೆ ಮಾಡುವುದು ಸರಿಯಾಗುವುದಿಲ್ಲ.
"""

        elif issue == "pest":

            return f"""
ನಿಮ್ಮ **{crop}** ಬೆಳೆಗೆ ಕೀಟಗಳ ಬಾಧೆ ಇರುವ ಸಾಧ್ಯತೆ ಇದೆ. 🐛

🌿 **ಮೊದಲ ಕ್ರಮ:**
- ಹೊಲವನ್ನು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.
- ಪೀಡಿತ ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ.
- ಹಳದಿ sticky traps ಬಳಸಬಹುದು.

📸 ಕೀಟದ ಹತ್ತಿರದ ಫೋಟೋ ಕಳುಹಿಸಿದರೆ ಅದರ ಪ್ರಕಾರ ಹೆಚ್ಚು ನಿಖರವಾದ ಸಲಹೆ ನೀಡಬಹುದು.
"""

        elif issue == "fungus":

            return f"""
ನಿಮ್ಮ **{crop}** ಬೆಳೆಯಲ್ಲಿ ಶಿಲೀಂಧ್ರ ರೋಗದ ಸಾಧ್ಯತೆ ಇದೆ. 🍄

✅ **ಮುನ್ನೆಚ್ಚರಿಕೆ:**
- ಅತಿಯಾದ ನೀರಾವರಿ ತಪ್ಪಿಸಿ.
- ಹೊಲದಲ್ಲಿ ಉತ್ತಮ ಗಾಳಿಯ ಸಂಚಾರ ಇರಲಿ.
- ಪೀಡಿತ ಭಾಗಗಳನ್ನು ಗಮನಿಸಿ.
- ಮಣ್ಣಿನ ತೇವಾಂಶವನ್ನು ಪರಿಶೀಲಿಸಿ.

📸 ಪೀಡಿತ ಎಲೆಯ ಫೋಟೋ ಕಳುಹಿಸಿ. ರೋಗವನ್ನು ಗುರುತಿಸಲು ಅದು ಸಹಾಯ ಮಾಡುತ್ತದೆ.
"""

        elif issue == "soil":

            return f"""
**{crop}** ಬೆಳೆಗೆ ಉತ್ತಮ ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಬಹಳ ಮುಖ್ಯ. 🟤

✅ **ಸಲಹೆಗಳು:**
- ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.
- ಸಾವಯವ ಪದಾರ್ಥವನ್ನು ಹೆಚ್ಚಿಸಿ.
- ಉತ್ತಮ drainage ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.
- ಅಗತ್ಯವಿರುವ ಪೋಷಕಾಂಶಗಳನ್ನು ಮಣ್ಣಿನ ಪರೀಕ್ಷೆಯ ಆಧಾರದ ಮೇಲೆ ನೀಡಿ.
"""

        elif issue == "water":

            return f"""
**{crop}** ಬೆಳೆಯಲ್ಲಿ ನೀರಿನ ನಿರ್ವಹಣೆ ಬಹಳ ಮುಖ್ಯ. 💧

✅ **ಸಲಹೆಗಳು:**
- ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ.
- ಅತಿಯಾದ ನೀರಾವರಿ ತಪ್ಪಿಸಿ.
- ಸಾಧ್ಯವಾದರೆ drip irrigation ಬಳಸಿ.
- ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ drainage ವ್ಯವಸ್ಥೆ ಇರಲಿ.
"""

        else:

            return f"""
ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ Kisan AI AgroCare Plant Doctor. 🩺🌾

ನೀವು **{crop}** ಬಗ್ಗೆ ಕೇಳಿದ್ದೀರಿ.

ದಯವಿಟ್ಟು ಈ ಮಾಹಿತಿಗಳಲ್ಲಿ ಯಾವುದಾದರೂ ತಿಳಿಸಿ:

1. ಎಲೆಗಳು ಹಳದಿಯಾಗಿವೆಯೇ?
2. ಎಲೆಗಳು ಒಣಗುತ್ತಿವೆಯೇ?
3. ಕೀಟಗಳು ಕಾಣಿಸುತ್ತಿವೆಯೇ?
4. ಎಲೆಗಳಲ್ಲಿ ಕಲೆಗಳಿವೆಯೇ?
5. ಗಿಡದ ಬೆಳವಣಿಗೆ ಕಡಿಮೆಯಾಗಿದೆಯೇ?
6. ನೀರು ಎಷ್ಟು ಬಾರಿ ಹಾಕುತ್ತೀರಿ?

📸 ಸಾಧ್ಯವಾದರೆ ಗಿಡದ ಫೋಟೋ ಕಳುಹಿಸಿ.
"""

    # ========================================================
    # ENGLISH
    # ========================================================

    expert_tip = getattr(
        data,
        "CROP_SPECIFIC_TIPS",
        {}
    ).get(
        crop.capitalize(),
        "Maintain good drainage, balanced nutrition and regular crop monitoring."
    )

    intros = [
        f"I see you're concerned about your **{crop}**.",
        f"Hello! Let's check your **{crop}** together.",
        f"Don't worry — let's try to understand what is affecting your **{crop}**.",
        f"It sounds like your **{crop}** needs some attention."
    ]

    intro = random.choice(intros)

    if issue == "leaf":

        return f"""
{intro} 🍃

**Observation:**
Your message suggests that the leaves may be affected.

**Possible causes:**
- Nutrient deficiency
- Fungal disease
- Pest damage
- Water stress

**What to do:**
1. Check whether the yellowing starts from older or younger leaves.
2. Look at the underside of the leaves for insects.
3. Check whether there are spots, holes or powdery growth.
4. Avoid excessive irrigation.

📸 If possible, upload a clear photo of the affected leaf so I can analyze it more accurately.

💡 **Pro Tip:** {expert_tip}
"""

    elif issue == "pest":

        return f"""
{intro} 🐛

**Observation:**
Your description suggests a possible pest attack.

**What to check:**
- Aphids
- Thrips
- Caterpillars
- Borers
- Whiteflies

**First steps:**
1. Inspect the underside of leaves.
2. Remove heavily damaged leaves where practical.
3. Use yellow sticky traps for monitoring flying pests.
4. Avoid spraying pesticides before identifying the pest.

📸 Send me a close-up photo of the insect or damaged leaf for better identification.

💡 **Pro Tip:** {expert_tip}
"""

    elif issue == "fungus":

        return f"""
{intro} 🍄

**Observation:**
The symptoms may be related to a fungal disease, but a photo would help confirm this.

**Check for:**
- Brown or black spots
- White powder
- Leaf blight
- Stem lesions
- Root or fruit rot

**What to do now:**
1. Avoid unnecessary overhead irrigation.
2. Improve air circulation around plants.
3. Remove severely infected plant material where appropriate.
4. Avoid applying a fungicide until the disease is reasonably identified.

📸 Upload a photo of the affected area for a more specific diagnosis.

💡 **Pro Tip:** {expert_tip}
"""

    elif issue == "yield":

        return f"""
{intro} 📈

**Observation:**
Low yield can have several causes.

**Possible causes:**
- Nutrient imbalance
- Poor pollination
- Water stress
- Pest or disease pressure
- Incorrect planting density
- Poor soil health

**Recommended approach:**
1. Check soil fertility.
2. Maintain consistent irrigation.
3. Monitor flowering and fruit development.
4. Check plants regularly for pests and diseases.
5. Avoid applying excess fertilizer without knowing the deficiency.

💡 **Pro Tip:** {expert_tip}
"""

    elif issue == "soil":

        return f"""
{intro} 🟤

**Observation:**
Soil health is the foundation of healthy crop growth.

**Recommended approach:**
1. Conduct a soil test.
2. Maintain good drainage.
3. Add organic matter where appropriate.
4. Use fertilizers according to soil-test results.
5. Avoid excessive fertilizer application.

💡 **Pro Tip:** {expert_tip}
"""

    elif issue == "water":

        return f"""
{intro} 💧

**Observation:**
Water stress can occur from both over-watering and under-watering.

**Recommended approach:**
1. Check the soil moisture before irrigation.
2. Avoid keeping the root zone continuously waterlogged.
3. Maintain proper drainage.
4. Drip irrigation can improve water efficiency where suitable.

💡 **Pro Tip:** {expert_tip}
"""

    else:

        return f"""
Hello! I am your Kisan AI AgroCare Plant Doctor. 🩺🌾

I noticed that you mentioned **{crop}**, but I need a little more information before making a useful diagnosis.

Could you tell me:

1. Are the leaves yellowing or drying?
2. Are there spots or holes on the leaves?
3. Do you see insects?
4. Is the plant wilting?
5. Is growth slower than normal?
6. How often are you watering?

📸 You can also upload a photo of the affected plant.

The more details you provide, the more specific I can make the diagnosis.
"""


# ------------------------------------------------------------
# GEMINI RESPONSE ENGINE
# ------------------------------------------------------------
def generate_response(
    crop,
    issue,
    kannada,
    user_message="",
    image_file=None,
):
    """
    Generate an AI response using Gemini with automatic retry
    and backup-model fallback.

    If Gemini is temporarily unavailable, the request is retried
    before falling back to the rule-based response.
    """

    if kannada:
        language_instruction = """
Respond in Kannada only.
Do not switch to English.
"""
    else:
        language_instruction = """
Respond in English.
"""

    system_instruction = f"""
You are Kisan AI AgroCare, a friendly agricultural expert and Plant Doctor.

You help farmers understand crop problems.

Detected Crop:
{crop}

Detected Issue Category:
{issue}

{language_instruction}

IMPORTANT SAFETY/QUALITY RULES:

1. Do not pretend that a diagnosis is certain when the available
   information is insufficient.

2. If an image is provided, carefully describe visible symptoms
   before suggesting possible causes.

3. Clearly separate visible observations from possible diagnoses.

4. If information is vague, ask 1-2 useful clarifying questions.

5. Give practical and safe agricultural advice.

6. When discussing pesticides or fungicides, do not blindly
   recommend a chemical from a vague symptom.

7. Explain that exact product, dose and legal approval depend on
   the crop, pest/disease and local regulations.

8. Prefer integrated pest management and non-chemical methods first.

9. Structure the response naturally:

Analysis:
Briefly explain the likely problem.

Recommended Action:
Give practical steps.

Prevention:
Give useful prevention advice.

10. Be warm, professional and encouraging.

11. Use emojis where appropriate. 🌾🚜

12. Do not claim to have performed laboratory or field tests.

Keep the response reasonably concise and farmer-friendly.
"""

    # --------------------------------------------------------
    # USER MESSAGE
    # --------------------------------------------------------

    if user_message:
        user_prompt = user_message
    elif image_file:
        user_prompt = """
Please analyze the uploaded crop image.

Identify:
- visible symptoms
- possible crop disease or pest
- likely causes
- recommended action
- prevention

Clearly explain what is actually visible in the image versus
what is only a possible diagnosis.
"""
    else:
        user_prompt = "Please help me diagnose this crop problem."

    contents = [
        system_instruction,
        user_prompt,
    ]

    # --------------------------------------------------------
    # IMAGE PROCESSING
    # --------------------------------------------------------

    if image_file:
        try:
            image_file.seek(0)

            img = Image.open(image_file)

            # Verify the uploaded image
            img.verify()

            # Re-open after verify()
            image_file.seek(0)
            img = Image.open(image_file)

            # Convert unusual image modes to RGB
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            contents.append(img)

            contents[0] += """

IMAGE ANALYSIS REQUEST:

The user uploaded an image of a crop.

Carefully analyze visible:
- leaf color
- spots
- holes
- wilting
- lesions
- insects
- discoloration
- fruit symptoms
- stem symptoms
- overall plant condition

Do not claim certainty if the image is insufficient for diagnosis.
"""

            print("[IMAGE] Crop image prepared for Gemini.")

        except Exception as e:
            print(f"[IMAGE ERROR] {e}")

    # --------------------------------------------------------
    # GEMINI
    # --------------------------------------------------------

    if GEMINI_AVAILABLE and gemini_client:

        # Primary model + backup models.
        #
        # If one model is temporarily unavailable (503),
        # another model can be attempted.
        models_to_try = [
            os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            "gemini-3.7-flash",
            "gemini-3.6-flash",
        ]

        # Remove duplicate model names
        models_to_try = list(dict.fromkeys(models_to_try))

        for model_name in models_to_try:

            # Try each model twice
            for attempt in range(1, 3):

                try:
                    print(
                        f"[GEMINI] Trying model: "
                        f"{model_name} "
                        f"(attempt {attempt}/2)"
                    )

                    response = gemini_client.models.generate_content(
                        model=model_name,
                        contents=contents,
                    )

                    response_text = getattr(
                        response,
                        "text",
                        None,
                    )

                    if response_text:
                        print(
                            f"[GEMINI] Response received from "
                            f"{model_name}"
                        )

                        return response_text.strip()

                    print(
                        f"[GEMINI] Empty response from "
                        f"{model_name}"
                    )

                except Exception as e:

                    error_text = str(e)

                    print(
                        f"[GEMINI ERROR] "
                        f"{model_name} "
                        f"attempt {attempt}: "
                        f"{error_text}"
                    )

                    # ------------------------------------------------
                    # RETRY TEMPORARY SERVER ERRORS
                    # ------------------------------------------------

                    if (
                        "503" in error_text
                        or "UNAVAILABLE" in error_text.upper()
                        or "high demand" in error_text.lower()
                        or "temporarily" in error_text.lower()
                    ):

                        if attempt < 2:
                            print(
                                "[GEMINI] Temporary availability "
                                "problem. Retrying..."
                            )

                            import time
                            time.sleep(2)

                            continue

                    # Move to next model
                    break

    else:

        print(
            "[GEMINI] Gemini unavailable. "
            "Using rule-based response."
        )

    # --------------------------------------------------------
    # FINAL FALLBACK
    # --------------------------------------------------------

    print(
        "[AI] All Gemini attempts failed. "
        "Using rule-based fallback response."
    )

    return generate_rule_based_response(
        crop,
        issue,
        kannada,
    )# ------------------------------------------------------------
# OPTIONAL WHISPER MODEL
# ------------------------------------------------------------

whisper_model = None


def get_whisper_model():
    """
    Load Whisper only when transcription is requested.

    This prevents Whisper/PyAV from being loaded during normal
    Flask startup.
    """

    global whisper_model

    if not WHISPER_AVAILABLE:

        return None

    if whisper_model is not None:

        return whisper_model

    try:

        model_size = os.getenv(
            "WHISPER_MODEL",
            "base"
        )

        print(
            f"[WHISPER] Loading model: {model_size}"
        )

        whisper_model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8"
        )

        print(
            "[WHISPER] Model loaded successfully."
        )

        return whisper_model

    except Exception as e:

        print(
            f"[WHISPER ERROR] Could not load model: {e}"
        )

        return None


# ============================================================
# API ROUTES
# ============================================================
# ------------------------------------------------------------
# HOME PAGE
# ------------------------------------------------------------

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))
# ------------------------------------------------------------
# HEALTH CHECK
# ------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():

    return jsonify({
        "status": "ok",
        "flask": True,
        "whisper_available": WHISPER_AVAILABLE,
        "gemini_available": GEMINI_AVAILABLE,
        "database_configured": bool(DB_NAME),
        "frontend_exists": os.path.isdir(FRONTEND_DIR)
    })


# ------------------------------------------------------------
# CHAT API
# ------------------------------------------------------------

@app.route("/chat", methods=["POST"])
def chat():

    image_file = None
    user_message = ""

    try:

        # ----------------------------------------------------
        # MULTIPART REQUEST
        # ----------------------------------------------------

        if (
            request.content_type
            and
            "multipart/form-data"
            in request.content_type
        ):

            user_message = request.form.get(
                "message",
                ""
            ).strip()

            if "image" in request.files:

                file = request.files["image"]

                if (
                    file
                    and
                    file.filename
                    and
                    file.filename.strip()
                ):

                    image_file = file

        # ----------------------------------------------------
        # JSON REQUEST
        # ----------------------------------------------------

        else:

            req_data = request.get_json(
                silent=True
            )

            if req_data:

                user_message = str(
                    req_data.get(
                        "message",
                        ""
                    )
                ).strip()

        # ----------------------------------------------------
        # VALIDATION
        # ----------------------------------------------------

        if not user_message and not image_file:

            return jsonify({
                "reply": "Please send a message or image."
            }), 400

        # ----------------------------------------------------
        # DETECTION
        # ----------------------------------------------------

        kannada = is_kannada(
            user_message
        )

        crop = extract_crop(
            user_message
        )

        issue = detect_issue(
            user_message
        )

        # ----------------------------------------------------
        # AI RESPONSE
        # ----------------------------------------------------

        reply = generate_response(
            crop=crop,
            issue=issue,
            kannada=kannada,
            user_message=user_message,
            image_file=image_file
        )

        # ----------------------------------------------------
        # DATABASE LOG
        # ----------------------------------------------------

        user_id = session.get(
            "user_id"
        )

        log_chat(
            user_id,
            user_message,
            reply
        )

        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return jsonify({
            "reply": reply,
            "crop": crop,
            "issue": issue,
            "language": "kn" if kannada else "en"
        })

    except Exception as e:

        print(
            f"[CHAT ERROR] {e}"
        )

        return jsonify({
            "reply": (
                "Sorry, something went wrong while "
                "processing your request."
            ),
            "error": str(e)
        }), 500


# ------------------------------------------------------------
# SPEECH TRANSCRIPTION API
# ------------------------------------------------------------

@app.route("/transcribe", methods=["POST"])
def transcribe():

    # Whisper/PyAV unavailable
    if not WHISPER_AVAILABLE:

        return jsonify({
            "success": False,
            "error": (
                "Speech transcription is currently unavailable "
                "because faster-whisper/PyAV could not be loaded "
                "on this Windows installation."
            ),
            "whisper_available": False,
            "details": WHISPER_IMPORT_ERROR
        }), 503

    if "audio" not in request.files:

        return jsonify({
            "success": False,
            "error": "No audio file provided."
        }), 400

    audio_file = request.files["audio"]

    if (
        not audio_file
        or not audio_file.filename
    ):

        return jsonify({
            "success": False,
            "error": "Invalid audio file."
        }), 400

    temp_path = None

    try:

        model = get_whisper_model()

        if model is None:

            return jsonify({
                "success": False,
                "error": "Whisper model could not be loaded."
            }), 503

        # ----------------------------------------------------
        # SAVE TEMP AUDIO
        # ----------------------------------------------------

        import tempfile

        suffix = os.path.splitext(
            audio_file.filename
        )[1]

        if not suffix:

            suffix = ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp:

            audio_file.save(
                temp.name
            )

            temp_path = temp.name

        # ----------------------------------------------------
        # TRANSCRIBE
        # ----------------------------------------------------

        segments, info = model.transcribe(
            temp_path,
            beam_size=5
        )

        text_parts = []

        for segment in segments:

            text_parts.append(
                segment.text
            )

        text = " ".join(
            text_parts
        ).strip()

        return jsonify({
            "success": True,
            "text": text,
            "language": getattr(
                info,
                "language",
                None
            ),
            "language_probability": getattr(
                info,
                "language_probability",
                None
            )
        })

    except Exception as e:

        print(
            f"[TRANSCRIBE ERROR] {e}"
        )

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:

        if temp_path:

            try:

                if os.path.exists(
                    temp_path
                ):

                    os.remove(
                        temp_path
                    )

            except Exception:
                pass


# ------------------------------------------------------------
# CROP RECOMMENDATION API
# ------------------------------------------------------------

@app.route("/recommend", methods=["POST"])
def recommend():

    try:

        req_data = request.get_json(
            silent=True
        )

        if not req_data:

            return jsonify({
                "recommendations": [],
                "error": "Invalid JSON request."
            }), 400

        soil = str(
            req_data.get(
                "soil",
                ""
            )
        ).lower().strip()

        season = str(
            req_data.get(
                "season",
                ""
            )
        ).lower().strip()

        # ----------------------------------------------------
        # NORMALIZE SOIL
        # ----------------------------------------------------

        if "red" in soil:

            soil = "red"

        elif "black" in soil:

            soil = "black"

        elif "clay" in soil:

            soil = "clay"

        elif "sandy" in soil:

            soil = "sandy"

        # ----------------------------------------------------
        # NORMALIZE SEASON
        # ----------------------------------------------------

        if (
            "kharif" in season
            or
            "monsoon" in season
        ):

            season = "kharif"

        elif (
            "rabi" in season
            or
            "winter" in season
        ):

            season = "rabi"

        elif "summer" in season:

            season = "summer"

        # ----------------------------------------------------
        # GET DATA
        # ----------------------------------------------------

        crop_data = getattr(
            data,
            "CROP_DATA",
            {}
        )

        if (
            soil in crop_data
            and
            season in crop_data[soil]
        ):

            recommendations = crop_data[
                soil
            ][season]

            return jsonify({
                "recommendations": recommendations,
                "soil": soil,
                "season": season
            })

        return jsonify({
            "recommendations": [],
            "error": (
                "No specific data for this combination. "
                "Please try standard soil types "
                "(Red, Black, Clay, Sandy) and seasons."
            )
        })

    except Exception as e:

        print(
            f"[RECOMMEND ERROR] {e}"
        )

        return jsonify({
            "recommendations": [],
            "error": str(e)
        }), 500


# ============================================================
# AUTHENTICATION
# ============================================================


# ------------------------------------------------------------
# REGISTER
# ------------------------------------------------------------

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        confirm = request.form.get(
            "confirm_password",
            ""
        )

        if not username or not password:

            flash(
                "Username and password are required!",
                "error"
            )

            return redirect(
                url_for("register")
            )

        if password != confirm:

            flash(
                "Passwords do not match!",
                "error"
            )

            return redirect(
                url_for("register")
            )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()

            cursor = conn.cursor(
                dictionary=True
            )

            # ------------------------------------------------
            # CREATE TABLE IF NEEDED
            # ------------------------------------------------

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admin_users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # ------------------------------------------------
            # CHECK USER
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT *
                FROM admin_users
                WHERE username = %s
                """,
                (username,)
            )

            existing_user = cursor.fetchone()

            if existing_user:

                flash(
                    "Username already exists!",
                    "error"
                )

                return redirect(
                    url_for("register")
                )

            # ------------------------------------------------
            # HASH PASSWORD
            # ------------------------------------------------

            hashed_pw = generate_password_hash(
                password
            )

            cursor.execute(
                """
                INSERT INTO admin_users
                    (username, password)
                VALUES
                    (%s, %s)
                """,
                (
                    username,
                    hashed_pw
                )
            )

            conn.commit()

            flash(
                "Registration successful! Please login.",
                "success"
            )

            return redirect(
                url_for("login")
            )

        except Exception as e:

            print(
                f"[REGISTER ERROR] {e}"
            )

            flash(
                f"Database Error: {str(e)}",
                "error"
            )

        finally:

            try:

                if cursor:
                    cursor.close()

            except Exception:
                pass

            try:

                if conn and conn.is_connected():
                    conn.close()

            except Exception:
                pass

    return render_template(
        "register.html"
    )


# ------------------------------------------------------------
# LOGIN
# ------------------------------------------------------------

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()

            cursor = conn.cursor(
                dictionary=True
            )

            cursor.execute(
                """
                SELECT *
                FROM admin_users
                WHERE username = %s
                """,
                (username,)
            )

            user = cursor.fetchone()

            if (
                user
                and
                check_password_hash(
                    user["password"],
                    password
                )
            ):

                session["user_id"] = user["id"]

                session["username"] = (
                    user["username"]
                )

                return redirect(url_for("dashboard"))

            else:

                flash(
                    "Invalid username or password",
                    "error"
                )

        except Exception as e:

            print(
                f"[LOGIN ERROR] {e}"
            )

            flash(
                f"Connection Error: {str(e)}",
                "error"
            )

        finally:

            try:

                if cursor:
                    cursor.close()

            except Exception:
                pass

            try:

                if conn and conn.is_connected():
                    conn.close()

            except Exception:
                pass

    return render_template(
        "login.html"
    )


# ------------------------------------------------------------
# LOGOUT
# ------------------------------------------------------------
@app.route("/dashboard")
def dashboard():
    # Only logged-in users can access the dashboard
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    total_chats = 0
    recent_chats = []

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Total AI conversations for this user
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM chats
            WHERE user_id = %s
            """,
            (user_id,)
        )

        result = cursor.fetchone()
        total_chats = result["total"] if result else 0

        # Latest 5 conversations
        cursor.execute(
            """
            SELECT user_message, bot_reply, created_at
            FROM chats
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 5
            """,
            (user_id,)
        )

        recent_chats = cursor.fetchall()

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"[WARNING] Dashboard database error: {e}")

    return render_template(
        "dashboard.html",
        username=session.get("username"),
        total_chats=total_chats,
        recent_chats=recent_chats
    ) 
# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    print("=" * 70)
    print("🌾 Kisan AI AgroCare Backend")
    print("=" * 70)

    print(f"Python executable: {os.sys.executable}")
    print(f"Frontend directory: {FRONTEND_DIR}")
    print(f"Frontend exists: {os.path.isdir(FRONTEND_DIR)}")
    print(f"Gemini available: {GEMINI_AVAILABLE}")
    print(f"Whisper available: {WHISPER_AVAILABLE}")

    print("🌐 Server: http://127.0.0.1:5000")
    print("❤️ Health: http://127.0.0.1:5000/health")

    print("=" * 70)

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )