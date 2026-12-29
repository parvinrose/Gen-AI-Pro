
from flask import (
    Flask,
    render_template,
    request,
    send_from_directory,
    redirect,
    url_for
)

from pathlib import Path
from datetime import datetime
import os
import json
import traceback

from ai_engine import generate_story_result


# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

TEMPLATE_DIR = BASE_DIR / "frontend" / "templates"
STATIC_DIR = BASE_DIR / "frontend" / "static"
IMAGE_DIR = BASE_DIR / "frontend" / "images"

OUTPUT_DIR = BASE_DIR / "outputs"

HISTORY_FILE = OUTPUT_DIR / "story_history.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(
    __name__,
    template_folder=str(TEMPLATE_DIR),
    static_folder=str(STATIC_DIR)
)

app.config["SECRET_KEY"] = os.getenv(
    "FLASK_SECRET_KEY",
    "storyverse-ai-secret-key"
)


# ==========================================
# 2. STORY HISTORY STORAGE
# ==========================================

def load_story_history():

    if not HISTORY_FILE.exists():
        return []

    try:

        with open(
            HISTORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            history = json.load(file)

            if isinstance(history, list):
                return history

            return []

    except (json.JSONDecodeError, OSError):

        print("Unable to read story history.")
        return []


def save_story_history(story_result):

    if not isinstance(story_result, dict):
        raise ValueError("Invalid story result.")

    history = load_story_history()

    new_story = {
        "title": story_result.get(
            "story_title",
            "Untitled Story"
        ),

        "content": story_result.get(
            "generated_story",
            ""
        ),

        "story_idea": story_result.get(
            "story_idea",
            ""
        ),

        "genre": story_result.get(
            "genre",
            "Auto Detect"
        ),

        "audience": story_result.get(
            "audience",
            "General"
        ),

        "length": story_result.get(
            "length",
            "Medium"
        ),

        "language": story_result.get(
            "language",
            "English"
        ),

        "created_at": story_result.get(
            "created_at",
            datetime.now().isoformat()
        ),

        "result": story_result
    }

    # Add newest story at the beginning
    history.insert(0, new_story)

    with open(
        HISTORY_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            history,
            file,
            ensure_ascii=False,
            indent=4,
            default=str
        )

    print("STORY HISTORY SAVED SUCCESSFULLY!")


# ==========================================
# 3. IMAGE ROUTE
# ==========================================

@app.route("/images/<path:filename>")
def serve_images(filename):

    return send_from_directory(
        IMAGE_DIR,
        filename
    )


# ==========================================
# 4. HOME PAGE
# ==========================================

@app.route("/")
@app.route("/home.html")
def home():

    return render_template("home.html")


# ==========================================
# 5. ABOUT PAGE
# ==========================================

@app.route("/about")
@app.route("/about.html")
def about():

    return render_template("about.html")


# ==========================================
# 6. GENERATE PAGE - GET
# ==========================================

@app.route("/generate", methods=["GET"])
@app.route("/generate.html", methods=["GET"])
def generate():

    return render_template("generate.html")


# ==========================================
# 7. GENERATE STORY - POST
# ==========================================

@app.route("/generate", methods=["POST"])
@app.route("/generate.html", methods=["POST"])
def generate_story():

    try:

        # ----------------------------------
        # GET USER INPUT
        # ----------------------------------

        story_idea = request.form.get(
            "story_idea",
            ""
        ).strip()

        genre = request.form.get(
            "genre",
            "Auto Detect"
        )

        audience = request.form.get(
            "audience",
            "General"
        )

        length = request.form.get(
            "length",
            "Medium"
        )

        language = request.form.get(
            "language",
            "English"
        )

        # ----------------------------------
        # INPUT VALIDATION
        # ----------------------------------

        if not story_idea:

            return render_template(
                "generate.html",
                error="Please enter your story idea."
            )

        print("\n====================================")
        print("STORY GENERATION STARTED")
        print("====================================")

        print("Genre:", genre)
        print("Audience:", audience)
        print("Length:", length)
        print("Language:", language)

        # ----------------------------------
        # CALL GEMINI AI ENGINE
        # ----------------------------------

        story_result = generate_story_result(
            story_idea=story_idea,
            genre=genre,
            audience=audience,
            length=length,
            language=language
        )

        if not story_result:

            raise ValueError(
                "AI returned an empty story."
            )

        if not story_result.get("generated_story"):

            raise ValueError(
                "Generated story content is missing."
            )

        # ----------------------------------
        # SAVE STORY HISTORY
        # ----------------------------------

        try:

            save_story_history(story_result)

        except Exception:

            print("WARNING: Unable to save story history.")
            traceback.print_exc()

        # ----------------------------------
        # DISPLAY RESULT PAGE
        # ----------------------------------

        print("\nSTORY GENERATED SUCCESSFULLY!")

        print("Story Title:", story_result["story_title"])

        print("====================================\n")

        return render_template(
            "result.html",
            story=story_result
        )

    except ValueError as error:

        print("\nSTORY VALIDATION ERROR:", error)

        return render_template(
            "generate.html",
            error=str(error)
        )

    except Exception:

        print("\nSTORY GENERATION ERROR:")
        traceback.print_exc()

        return render_template(
            "generate.html",
            error=(
                "Story generation failed. "
                "Please check the Terminal error."
            )
        )


# ==========================================
# 8. RESULT PAGE
# ==========================================

@app.route("/result")
@app.route("/result.html")
def result():

    # Result page needs actual generated story data.
    # If opened directly, return to Generate page.

    return redirect(
        url_for("generate")
    )


# ==========================================
# 9. HISTORY PAGE
# ==========================================

@app.route("/history")
@app.route("/history.html")
def history():

    stories = load_story_history()

    return render_template(
        "history.html",
        stories=stories
    )


# ==========================================
# 10. VIEW PREVIOUSLY GENERATED STORY
# ==========================================

@app.route("/history/view/<int:story_index>")
def view_history_story(story_index):

    stories = load_story_history()

    if story_index < 0 or story_index >= len(stories):
        return redirect(url_for("history"))

    selected_story = stories[story_index]

    story_result = selected_story.get("result")

    if not story_result:
        return redirect(url_for("history"))

    return render_template(
        "result.html",
        story=story_result
    )

# ==========================================
# 10. HEALTH CHECK
# ==========================================

@app.route("/health")
def health():

    return {
        "project": "STORYVERSE AI",
        "status": "Running",
        "message": "Flask backend is working successfully!"
    }


# ==========================================
# 11. ERROR HANDLING
# ==========================================

@app.errorhandler(404)
def page_not_found(error):

    return "404 - Page Not Found", 404


# ==========================================
# 12. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    print("====================================")
    print("          STORYVERSE AI")
    print("====================================")

    print("Flask Server Starting...")

    print("====================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
