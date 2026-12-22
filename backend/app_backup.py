        }), 400
    language_map = {
        "en": "en-IN",
        "en-IN": "en-IN",
        "kn": "kn-IN",
        "kn-IN": "kn-IN",
        "te": "te-IN",
        "te-IN": "te-IN",
    }
    language = language_map.get(target_language) if isinstance(target_language, str) else None
    if language is None:
        return jsonify({
            "success": False,
            "error": "language must be English, Kannada, or Telugu.",
        }), 400

    image_file = request.files.get("image")
    if image_file is not None and image_file.filename:
        if not str(image_file.mimetype or "").startswith("image/"):
            return jsonify({"success": False, "error": "Please upload a valid crop image."}), 400
        try:
            image_file.stream.seek(0)
            image = Image.open(image_file.stream)
            image.verify()
            image_file.stream.seek(0)
        except (OSError, ValueError, Image.DecompressionBombError):
            return jsonify({"success": False, "error": "The uploaded file is not a valid image."}), 400
    else:
        image_file = None
    if not question.strip() and image_file is None:
        return jsonify({
            "success": False,
            "error": "Provide the original question or crop image.",
        }), 400

    try:
        result = generate_response(
            user_message=question.strip(),
            language=language,
            crop=extract_crop(question),
            issue=detect_issue(question),
            image_file=image_file,
        )
        return jsonify(result)
    except KnowledgeDatabaseUnavailable:
        app.logger.exception("Verified AgroCare knowledge database is unavailable")
        return jsonify({
            "success": False,
            "error": "The AgroCare knowledge database is temporarily unavailable.",
        }), 503
    except Exception:
        app.logger.exception("Evidence-grounded answer translation failed")
        return jsonify({
            "success": False,
            "error": "The answer could not be translated. Please try again.",
        }), 503


@app.route("/recommend", methods=["POST"])
@farmer_required
def recommend_crops():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Provide soil and season as JSON."}), 400

    soils = {
        "red": "red soil",
        "black": "black soil",
        "clay": "clay soil",
        "sandy": "sandy soil",
    }
    seasons = {
        "kharif": "Kharif",
        "rabi": "Rabi",
        "summer": "Summer",
    }
    soil = payload.get("soil")
    season = payload.get("season")
    if (
        not isinstance(soil, str)
        or soil not in soils
        or not isinstance(season, str)
        or season not in seasons
    ):
        return jsonify({
            "success": False,
            "error": "Select a supported soil type and growing season.",
        }), 400

    languages = {
        "en": "en-IN",
        "en-IN": "en-IN",
        "kn": "kn-IN",
        "kn-IN": "kn-IN",
        "te": "te-IN",
        "te-IN": "te-IN",
    }
    selected_language = payload.get("language", "en-IN")
    language = languages.get(selected_language) if isinstance(selected_language, str) else None
    if language is None:
        return jsonify({
            "success": False,
            "error": "language must be English, Kannada, or Telugu.",
        }), 400

    question = (
        f"Evidence-based crop selection and suitable varieties for {soils[soil]} "
        f"during the {seasons[season]} season. Include only crop recommendations "
        "and management practices supported by retrieved verified sources."
    )
    try:
        return jsonify(generate_response(
            crop="Crop",
            issue="crop suitability",
            language=language,
            user_message=question,
        ))
    except KnowledgeDatabaseUnavailable:
        app.logger.exception("Verified AgroCare knowledge database is unavailable")
        return jsonify({
            "success": False,
            "error": "The AgroCare knowledge database is temporarily unavailable.",
        }), 503
    except Exception:
        app.logger.exception("Verified crop recommendation request failed")
        return jsonify({
            "success": False,
            "error": "Crop guidance is temporarily unavailable.",
        }), 503


# ============================================================
# START FLASK SERVER
# ============================================================

if __name__ == "__main__":

    print("=" * 70)

    print("🌾 Kisan AI AgroCare Backend")

    print("=" * 70)

    print(
        f"Python executable: "
        f"{sys.executable}"
    )

    print(
        f"Backend directory: "
        f"{BASE_DIR}"
    )

    print(
        f"Frontend directory: "
        f"{FRONTEND_DIR}"
    )

    print(
        f"Frontend exists: "
        f"{os.path.isdir(FRONTEND_DIR)}"
    )

    print(
        f"Gemini available: "
        f"{GEMINI_AVAILABLE}"
    )

    print(
        f"Gemini model: "
        f"{GEMINI_MODEL}"
    )

    print("=" * 70)

    print(
        "🌐 Server: http://127.0.0.1:5000"
    )

    print(
        "❤️ Health: http://127.0.0.1:5000/health"
    )

    print(
        "💬 Chat: POST http://127.0.0.1:5000/chat"
    )

    print("=" * 70)

    app.run(
        host="0.0.0.0",
        port=5000,