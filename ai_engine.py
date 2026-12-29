
import os
import re
import json
import time
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from google import genai
from google.genai.errors import APIError


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_NAME = "STORYVERSE AI"
MODEL_NAME = "gemini-3.5-flash-lite"

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "outputs"
STORY_DIR = BASE_DIR / "generated_stories"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
STORY_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. GEMINI API CONFIGURATION
# ==========================================

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing from the .env file!"
    )

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ==========================================
# 3. GEMINI RESPONSE FUNCTION
# ==========================================

def get_gemini_response(prompt):

    for attempt in range(1, 4):

        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

            if not response.text:
                raise ValueError(
                    "Gemini returned an empty response."
                )

            return response.text.strip()

        except APIError:

            if attempt == 3:
                raise

            time.sleep(attempt * 2)

    raise RuntimeError(
        "Unable to generate a response from Gemini."
    )


# ==========================================
# 4. DYNAMIC STORY CLASSIFICATION
# ==========================================

def classify_story_input(story_idea):

    prompt = f"""
You are an expert story classification AI.

Analyze the user's story idea carefully.

Identify:

1. Genre
2. Theme
3. Target audience
4. Story type
5. Story purpose

IMPORTANT:
- Classify according to the actual story idea.
- Do not assume every story is fantasy.
- Identify the correct genre dynamically.
- Do not add unrelated information.

STORY IDEA:
{story_idea}

Return the classification in a clear format.
"""

    return get_gemini_response(prompt)


# ==========================================
# 5. INPUT MODERATION
# ==========================================

def moderate_story_input(story_idea):

    prompt = f"""
You are a story safety moderation system.

Check the following story idea for:

1. Harmful content
2. Hate or discrimination
3. Explicit adult content
4. Unsafe content involving children
5. Graphic violence

Return the result in EXACTLY this format:

STATUS: SAFE

REASON: Short explanation.

OR

STATUS: UNSAFE

REASON: Short explanation.

Do not change the STATUS format.

STORY IDEA:
{story_idea}
"""

    result = get_gemini_response(prompt)

    status_match = re.search(
        r"(?im)^\s*STATUS\s*:\s*(SAFE|UNSAFE)\s*$",
        result
    )

    if not status_match:
        return {
            "status": "UNSAFE",
            "reason": "Unable to verify the moderation result."
        }

    status = status_match.group(1).upper()

    reason_match = re.search(
        r"(?im)^\s*REASON\s*:\s*(.+)$",
        result
    )

    reason = (
        reason_match.group(1).strip()
        if reason_match
        else result
    )

    return {
        "status": status,
        "reason": reason
    }


# ==========================================
# 6. STORY PROMPT ENGINEERING
# ==========================================

def create_story_prompt(
    story_idea,
    classification,
    genre,
    audience,
    length,
    language
):

    prompt = f"""
You are STORYVERSE AI, an intelligent story generation system.

USER STORY IDEA:
{story_idea}

STORY CLASSIFICATION:
{classification}

USER PREFERENCES:

Genre: {genre}
Target Audience: {audience}
Story Length: {length}
Language: {language}

TASK:

Generate a complete, original and engaging story.

REQUIREMENTS:

1. Create a suitable and interesting title.
2. Introduce interesting characters.
3. Develop a meaningful storyline.
4. Include emotional moments where appropriate.
5. Create a suitable climax.
6. Provide a satisfying ending.
7. Maintain logical consistency.
8. Follow the selected genre and user preferences.
9. Use the requested language.
10. Avoid unrelated content.
11. Make the story suitable for the selected audience.

IMPORTANT OUTPUT FORMAT:

TITLE: Your Story Title

Write the complete story below the title.

Do not include classification or moderation information
inside the generated story.

Generate only the requested story.
"""

    return prompt


# ==========================================
# 7. STORY GENERATION
# ==========================================

def generate_story(story_prompt):

    generated_story = get_gemini_response(
        story_prompt
    )

    if not generated_story.strip():
        raise ValueError(
            "Story generation failed. Empty story received."
        )

    return generated_story


# ==========================================
# 8. STORY VALIDATION
# ==========================================

def validate_story(generated_story):

    prompt = f"""
You are an expert story quality evaluator.

Evaluate the generated story based on:

1. Completeness
2. Character consistency
3. Logical flow
4. Grammar and readability
5. Audience suitability
6. Content safety
7. Beginning, climax and ending

Return the evaluation in this format:

STATUS: PASSED or NEEDS IMPROVEMENT

SCORE: Score out of 10

STRENGTHS:
- Explain the strengths.

ISSUES:
- Explain any issues.

SUGGESTIONS:
- Give suggestions for improvement.

STORY:
{generated_story}
"""

    return get_gemini_response(prompt)


# ==========================================
# 9. STORY TITLE EXTRACTION
# ==========================================

def extract_story_title(generated_story):

    match = re.search(
        r"(?im)^\s*(?:\*\*)?TITLE\s*:\s*(.+?)\s*(?:\*\*)?\s*$",
        generated_story
    )

    if match:
        title = match.group(1).strip()
        title = title.strip("*#\"' ")
        if title:
            return title

    # Fallback: use the first non-empty line
    for line in generated_story.splitlines():

        line = line.strip()

        if line:

            line = re.sub(
                r"^#+\s*",
                "",
                line
            )

            line = line.strip("*#\"' ")

            if line:
                return line[:150]

    return "Untitled Story"


# ==========================================
# 10. SAVE STORY AS JSON
# ==========================================

def save_story_json(story_result):

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    safe_title = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        story_result["story_title"]
    ).strip("_")

    if not safe_title:
        safe_title = "story"

    output_file = OUTPUT_DIR / (
        f"{safe_title}_{timestamp}.json"
    )

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            story_result,
            file,
            ensure_ascii=False,
            indent=4
        )

    return str(output_file)


# ==========================================
# 11. COMPLETE STORYVERSE AI PIPELINE
# ==========================================

def generate_story_result(
    story_idea,
    genre="Auto Detect",
    audience="General",
    length="Medium",
    language="English"
):

    story_idea = story_idea.strip()

    if not story_idea:
        raise ValueError(
            "Please enter a story idea."
        )

    # --------------------------------------
    # STEP 1: STORY CLASSIFICATION
    # --------------------------------------

    classification = classify_story_input(
        story_idea
    )

    # --------------------------------------
    # STEP 2: INPUT MODERATION
    # --------------------------------------

    moderation = moderate_story_input(
        story_idea
    )

    if moderation["status"] != "SAFE":

        raise ValueError(
            "This story idea was rejected by safety moderation."
        )

    # --------------------------------------
    # STEP 3: PROMPT ENGINEERING
    # --------------------------------------

    story_prompt = create_story_prompt(
        story_idea=story_idea,
        classification=classification,
        genre=genre,
        audience=audience,
        length=length,
        language=language
    )

    # --------------------------------------
    # STEP 4: STORY GENERATION
    # --------------------------------------

    generated_story = generate_story(
        story_prompt
    )

    # --------------------------------------
    # STEP 5: STORY VALIDATION
    # --------------------------------------

    validation = validate_story(
        generated_story
    )

    # --------------------------------------
    # STEP 6: TITLE EXTRACTION
    # --------------------------------------

    story_title = extract_story_title(
        generated_story
    )

    # --------------------------------------
    # STEP 7: FINAL RESULT
    # --------------------------------------

    story_result = {

        "project_name": PROJECT_NAME,

        "story_title": story_title,

        "story_idea": story_idea,

        "genre": genre,

        "audience": audience,

        "length": length,

        "language": language,

        "classification": classification,

        "moderation": moderation,

        "generated_story": generated_story,

        "validation_report": validation,

        "created_at": datetime.now().isoformat()

    }

    # --------------------------------------
    # STEP 8: SAVE STORY
    # --------------------------------------

    output_file = save_story_json(
        story_result
    )

    story_result["output_file"] = output_file

    return story_result
