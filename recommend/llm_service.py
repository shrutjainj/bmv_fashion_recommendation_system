import hashlib
import json
import math
import time
from typing import Any, Optional

try:
    import ollama  # type: ignore[import-not-found]
except ImportError:
    ollama = None


# =========================================================
# CONFIGURATION
# =========================================================

MODEL_NAME = "qwen2.5:3b"

CACHE_TTL = 300
MAX_CACHE_SIZE = 100

LLM_CACHE: dict[str, dict[str, Any]] = {}


# =========================================================
# SAFE TYPE CONVERSION
# =========================================================

def safe_float(
    value: Any,
    default: float = 0.0
) -> float:
    """
    Safely convert any value to float.

    Prevents errors when LLM returns:
        None
        ""
        invalid text
        unexpected data types
    """

    if value is None:
        return default

    try:
        result = float(value)

        if not math.isfinite(result):
            return default

        return result

    except (TypeError, ValueError):
        return default


def safe_int(
    value: Any,
    default: int = 0
) -> int:
    """
    Safely convert any value to integer.
    """

    if value is None:
        return default

    try:
        return int(float(value))

    except (TypeError, ValueError):
        return default


def safe_string(
    value: Any,
    default: str = ""
) -> str:
    """
    Safely convert value to string.
    """

    if value is None:
        return default

    if isinstance(value, str):
        return value.strip()

    return str(value).strip()


# =========================================================
# CACHE KEY
# =========================================================

def _make_cache_key(prompt: str) -> str:
    """
    Create a stable SHA256 cache key from the prompt.
    """

    return hashlib.sha256(
        prompt.encode("utf-8")
    ).hexdigest()


# =========================================================
# GET CACHE
# =========================================================

def _get_cached_response(
    prompt: str
) -> Optional[str]:

    key = _make_cache_key(prompt)

    cached = LLM_CACHE.get(key)

    if cached is None:
        return None

    created_at = safe_float(
        cached.get("created_at"),
        default=0.0
    )

    if time.time() - created_at > CACHE_TTL:

        LLM_CACHE.pop(key, None)

        return None

    response = cached.get("response")

    if not isinstance(response, str):
        return None

    print("DEBUG: LLM cache hit")

    return response


# =========================================================
# SAVE CACHE
# =========================================================

def _save_cached_response(
    prompt: str,
    response: str
) -> None:

    if len(LLM_CACHE) >= MAX_CACHE_SIZE:

        oldest_key = min(
            LLM_CACHE,
            key=lambda key: safe_float(
                LLM_CACHE[key].get("created_at"),
                default=0.0
            )
        )

        LLM_CACHE.pop(oldest_key, None)


    key = _make_cache_key(prompt)

    LLM_CACHE[key] = {
        "response": response,
        "created_at": time.time(),
    }


# =========================================================
# CLEAR CACHE
# =========================================================

def clear_llm_cache() -> None:
    """
    Clear all in-memory LLM cache.
    """

    LLM_CACHE.clear()

    print("DEBUG: LLM cache cleared")


# =========================================================
# CALL OLLAMA
# =========================================================

def call_ollama(
    prompt: str,
    retries: int = 2,
    fallback: Optional[str] = None,
) -> str:
    """
    Call local Ollama model with:

    1. Cache
    2. Retry mechanism
    3. JSON output
    4. Temperature 0
    5. Optional fallback
    """

    if not isinstance(prompt, str):
        raise TypeError("Prompt must be a string.")

    prompt = prompt.strip()

    if not prompt:
        raise ValueError("Prompt cannot be empty.")


    # -----------------------------------------------------
    # CACHE
    # -----------------------------------------------------

    cached_response = _get_cached_response(prompt)

    if cached_response is not None:
        return cached_response


    # -----------------------------------------------------
    # RETRY
    # -----------------------------------------------------

    last_error: Optional[Exception] = None

    safe_retries = max(
        1,
        safe_int(retries, default=2)
    )


    for attempt in range(1, safe_retries + 1):

        try:

            print(
                f"DEBUG: Ollama attempt "
                f"{attempt}/{safe_retries}"
            )


            if ollama is None:
                raise RuntimeError("Ollama package is not installed.")


            response = ollama.chat(
                model=MODEL_NAME,

                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],

                format="json",

                options={
                    "temperature": 0,
                },
            )


            message = getattr(
                response,
                "message",
                None
            )


            content = getattr(
                message,
                "content",
                None
            )


            if not isinstance(content, str):
                raise ValueError(
                    "Ollama returned invalid content."
                )


            content = content.strip()


            if not content:
                raise ValueError(
                    "Ollama returned empty response."
                )


            # Save successful response
            _save_cached_response(
                prompt,
                content
            )


            return content


        except Exception as error:

            last_error = error

            print(
                f"DEBUG: Ollama attempt "
                f"{attempt} failed: {error}"
            )


    # -----------------------------------------------------
    # FALLBACK
    # -----------------------------------------------------

    if fallback is not None:

        print(
            "DEBUG: Ollama failed. "
            "Using fallback response."
        )

        return fallback


    raise RuntimeError(
        "Ollama failed after "
        f"{safe_retries} attempts: "
        f"{last_error}"
    )


# =========================================================
# JSON VALIDATION
# =========================================================

def validate_llm_json(
    data: Any,
    required_keys: set[str],
) -> dict[str, Any]:
    """
    Validate basic LLM JSON structure.
    """

    if not isinstance(data, dict):

        raise ValueError(
            "LLM response must be a JSON object."
        )


    missing_keys = (
        required_keys
        - set(data.keys())
    )


    if missing_keys:

        raise ValueError(
            f"Missing LLM fields: "
            f"{missing_keys}"
        )


    unexpected_keys = (
        set(data.keys())
        - required_keys
    )


    if unexpected_keys:

        print(
            "DEBUG: Unexpected LLM fields: "
            f"{unexpected_keys}"
        )


    return data


# =========================================================
# PREFERENCE VALIDATION
# =========================================================

def validate_preferences(
    preferences: dict[str, Any]
) -> dict[str, Any]:
    """
    Normalize LLM-generated user preferences.
    """

    result: dict[str, Any] = {
        "occasion": "casual",
        "budget": 0.0,
        "preferred_fit": "regular",
        "style": "casual",
        "preferred_colors": [],
        "color_preference": "neutral",
    }


    # -----------------------------------------------------
    # OCCASION
    # -----------------------------------------------------

    occasion = safe_string(
        preferences.get("occasion"),
        default="casual"
    ).lower()

    if occasion:
        result["occasion"] = occasion


    # -----------------------------------------------------
    # BUDGET
    # -----------------------------------------------------

    budget = safe_float(
        preferences.get("budget"),
        default=0.0
    )

    result["budget"] = max(
        0.0,
        budget
    )


    # -----------------------------------------------------
    # FIT
    # -----------------------------------------------------

    preferred_fit = safe_string(
        preferences.get("preferred_fit"),
        default="regular"
    ).lower()

    if preferred_fit:
        result["preferred_fit"] = preferred_fit


    # -----------------------------------------------------
    # STYLE
    # -----------------------------------------------------

    style = safe_string(
        preferences.get("style"),
        default="casual"
    ).lower()

    if style:
        result["style"] = style


    # -----------------------------------------------------
    # COLORS
    # -----------------------------------------------------

    colors = preferences.get(
        "preferred_colors",
        []
    )


    if isinstance(colors, list):

        clean_colors = []

        for color in colors:

            color_text = safe_string(
                color
            ).lower()

            if color_text:
                clean_colors.append(
                    color_text
                )

        result["preferred_colors"] = (
            clean_colors
        )


    elif isinstance(colors, str):

        result["preferred_colors"] = [
            item.strip().lower()
            for item in colors.split(",")
            if item.strip()
        ]


    # -----------------------------------------------------
    # COLOR PREFERENCE
    # -----------------------------------------------------

    color_preference = safe_string(
        preferences.get("color_preference"),
        default="neutral"
    ).lower()

    if color_preference:
        result["color_preference"] = (
            color_preference
        )


    return result


# =========================================================
# EXTRACT USER PREFERENCES USING LLM
# =========================================================

def extract_preferences(
    user_request: str,
    profile: Optional[Any] = None,
) -> dict[str, Any]:
    """
    Convert natural-language user request
    into structured fashion preferences.
    """

    user_request = safe_string(
        user_request
    )


    if not user_request:

        return {
            "occasion": "casual",
            "budget": 0.0,
            "preferred_fit": "regular",
            "style": "casual",
            "preferred_colors": [],
            "color_preference": "neutral",
        }


    profile_context = ""


    if profile is not None:

        profile_context = f"""
Existing user profile:

Name: {safe_string(getattr(profile, "name", ""))}
Height: {safe_float(getattr(profile, "height", None), 0.0)}
Skin tone: {safe_string(getattr(profile, "skin_tone", ""))}
Body shape: {safe_string(getattr(profile, "body_shape", ""))}
Shirt style: {safe_string(getattr(profile, "shirt_style", ""))}
Pant style: {safe_string(getattr(profile, "pant_style", ""))}
Occasion: {safe_string(getattr(profile, "occasion", ""))}
"""


    prompt = f"""
You are a fashion recommendation assistant.

Analyze the user's fashion request and return
ONLY valid JSON.

Required JSON structure:

{{
    "occasion": "casual",
    "budget": 0,
    "preferred_fit": "regular",
    "style": "casual",
    "preferred_colors": [],
    "color_preference": "neutral"
}}

Rules:

- occasion should describe the event.
- budget should be a number.
- preferred_fit should be a simple fit.
- style should describe fashion style.
- preferred_colors must be a JSON array.
- color_preference should describe the general color preference.
- If the user does not specify something,
  use sensible defaults.
- Do not add explanations outside JSON.

User request:

{user_request}

{profile_context}
"""


    fallback_json = json.dumps({
        "occasion": "casual",
        "budget": 0,
        "preferred_fit": "regular",
        "style": "casual",
        "preferred_colors": [],
        "color_preference": "neutral",
    })


    content = call_ollama(
        prompt,
        retries=2,
        fallback=fallback_json,
    )


    try:

        data = json.loads(content)

    except json.JSONDecodeError:

        print(
            "DEBUG: Invalid JSON from LLM."
        )

        data = json.loads(
            fallback_json
        )


    try:

        data = validate_llm_json(
            data,
            {
                "occasion",
                "budget",
                "preferred_fit",
                "style",
                "preferred_colors",
                "color_preference",
            },
        )

    except ValueError as error:

        print(
            f"DEBUG: Preference validation "
            f"failed: {error}"
        )

        data = json.loads(
            fallback_json
        )


    return validate_preferences(
        data
    )


# =========================================================
# PYTHON COLOR SCORE
# =========================================================

def calculate_python_color_score(
    combination: dict[str, Any],
    preferences: dict[str, Any],
) -> float:
    """
    Deterministic Python score.

    This score does NOT depend on the LLM.

    It evaluates:
        - preferred colors
        - color family
        - style
        - fit
        - occasion
    """

    score = 50.0


    # -----------------------------------------------------
    # SHIRT DATA
    # -----------------------------------------------------

    shirt = combination.get(
        "shirt",
        {}
    )


    pant = combination.get(
        "pant",
        {}
    )


    if not isinstance(shirt, dict):
        shirt = {}


    if not isinstance(pant, dict):
        pant = {}


    # -----------------------------------------------------
    # USER PREFERENCES
    # -----------------------------------------------------

    preferred_colors = preferences.get(
        "preferred_colors",
        []
    )


    if not isinstance(
        preferred_colors,
        list
    ):
        preferred_colors = []


    preferred_colors = [
        safe_string(color).lower()
        for color in preferred_colors
        if safe_string(color)
    ]


    preferred_style = safe_string(
        preferences.get("style"),
        "casual"
    ).lower()


    preferred_fit = safe_string(
        preferences.get("preferred_fit"),
        "regular"
    ).lower()


    occasion = safe_string(
        preferences.get("occasion"),
        "casual"
    ).lower()


    # -----------------------------------------------------
    # SHIRT COLOR
    # -----------------------------------------------------

    shirt_color = safe_string(
        shirt.get("color")
    ).lower()


    shirt_family = safe_string(
        shirt.get("color_family")
    ).lower()


    # -----------------------------------------------------
    # PANT COLOR
    # -----------------------------------------------------

    pant_color = safe_string(
        pant.get("color")
    ).lower()


    pant_family = safe_string(
        pant.get("color_family")
    ).lower()


    # -----------------------------------------------------
    # COLOR MATCH
    # -----------------------------------------------------

    if preferred_colors:

        for preferred_color in preferred_colors:

            if (
                preferred_color in shirt_color
                or preferred_color in shirt_family
            ):

                score += 15

                break


            if (
                preferred_color in pant_color
                or preferred_color in pant_family
            ):

                score += 10

                break


    # -----------------------------------------------------
    # SHIRT STYLE
    # -----------------------------------------------------

    shirt_style = safe_string(
        shirt.get("style")
    ).lower()


    if (
        shirt_style
        and shirt_style == preferred_style
    ):

        score += 10


    # -----------------------------------------------------
    # SHIRT FIT
    # -----------------------------------------------------

    shirt_fit = safe_string(
        shirt.get("fit")
    ).lower()


    if (
        shirt_fit
        and shirt_fit == preferred_fit
    ):

        score += 8


    # -----------------------------------------------------
    # OCCASION
    # -----------------------------------------------------

    shirt_occasions = shirt.get(
        "occasions",
        []
    )


    pant_occasions = pant.get(
        "occasions",
        []
    )


    if not isinstance(
        shirt_occasions,
        list
    ):
        shirt_occasions = []


    if not isinstance(
        pant_occasions,
        list
    ):
        pant_occasions = []


    shirt_occasions = [
        safe_string(item).lower()
        for item in shirt_occasions
    ]


    pant_occasions = [
        safe_string(item).lower()
        for item in pant_occasions
    ]


    if occasion in shirt_occasions:
        score += 8


    if occasion in pant_occasions:
        score += 8


    # -----------------------------------------------------
    # CLAMP SCORE
    # -----------------------------------------------------

    return max(
        0.0,
        min(
            100.0,
            score
        )
    )


# =========================================================
# COMBINE LLM + PYTHON SCORE
# =========================================================

def combine_scores(
    llm_score: Any,
    python_score: Any,
    llm_weight: float = 0.60,
    python_weight: float = 0.40,
) -> float:
    """
    Combine AI semantic score and
    deterministic Python score.
    """

    safe_llm_score = safe_float(
        llm_score,
        default=0.0
    )


    safe_python_score = safe_float(
        python_score,
        default=0.0
    )


    safe_llm_weight = safe_float(
        llm_weight,
        default=0.60
    )


    safe_python_weight = safe_float(
        python_weight,
        default=0.40
    )


    final_score = (
        safe_llm_score * safe_llm_weight
        +
        safe_python_score * safe_python_weight
    )


    return round(
        max(
            0.0,
            min(
                100.0,
                final_score
            )
        ),
        2
    )


# =========================================================
# RANK COLOR COMBINATIONS USING LLM
# =========================================================

def rank_color_combinations(
    combinations: list[dict[str, Any]],
    preferences: dict[str, Any],
    profile: Optional[Any] = None,
) -> dict[tuple[int, int], dict[str, Any]]:
    """
    Rank outfit combinations using:

        LLM score = 60%
        Python score = 40%

    Returns:

        {
            (shirt_id, pant_id): {
                "llm_score": ...,
                "python_score": ...,
                "final_score": ...,
                "color_reason": ...
            }
        }
    """

    if not combinations:

        return {}


    results: dict[
        tuple[int, int],
        dict[str, Any]
    ] = {}


    # =====================================================
    # PROCESS IN BATCHES
    # =====================================================

    batch_size = 4


    for batch_start in range(
        0,
        len(combinations),
        batch_size
    ):

        batch = combinations[
            batch_start:
            batch_start + batch_size
        ]


        # -------------------------------------------------
        # Prepare LLM input
        # -------------------------------------------------

        clean_combinations = []


        for combination in batch:

            shirt = combination.get(
                "shirt",
                {}
            )


            pant = combination.get(
                "pant",
                {}
            )


            if not isinstance(
                shirt,
                dict
            ):
                shirt = {}


            if not isinstance(
                pant,
                dict
            ):
                pant = {}


            shirt_id = safe_int(
                shirt.get("id"),
                default=0
            )


            pant_id = safe_int(
                pant.get("id"),
                default=0
            )


            clean_combinations.append({

                "shirt_id": shirt_id,

                "shirt_name": safe_string(
                    shirt.get("name")
                ),

                "shirt_color": safe_string(
                    shirt.get("color")
                ),

                "shirt_color_family": safe_string(
                    shirt.get("color_family")
                ),

                "shirt_style": safe_string(
                    shirt.get("style")
                ),

                "shirt_fit": safe_string(
                    shirt.get("fit")
                ),

                "pant_id": pant_id,

                "pant_name": safe_string(
                    pant.get("name")
                ),

                "pant_color": safe_string(
                    pant.get("color")
                ),

                "pant_color_family": safe_string(
                    pant.get("color_family")
                ),

                "pant_style": safe_string(
                    pant.get("style")
                ),

            })


        prompt = f"""
You are an expert men's fashion stylist.

Rank the following shirt and pant combinations.

User preferences:

{json.dumps(preferences, indent=2)}


Combinations:

{json.dumps(clean_combinations, indent=2)}


Return ONLY valid JSON in this exact structure:

{{
    "results": [
        {{
            "shirt_id": 1,
            "pant_id": 2,
            "color_score": 90,
            "reason": "Short explanation."
        }}
    ]
}}


Rules:

1. color_score must be between 0 and 100.
2. Consider color harmony.
3. Consider user's style.
4. Consider user's occasion.
5. Consider overall outfit compatibility.
6. Do not invent shirt IDs.
7. Do not invent pant IDs.
8. Return one result for each combination.
9. Keep reason short.
"""


        fallback_results = {
            "results": []
        }


        try:

            content = call_ollama(
                prompt,
                retries=2,
                fallback=json.dumps(
                    fallback_results
                ),
            )


            data = json.loads(
                content
            )


        except (
            json.JSONDecodeError,
            RuntimeError,
            ValueError,
        ) as error:

            print(
                "DEBUG: LLM ranking failed: "
                f"{error}"
            )

            data = fallback_results


        # -------------------------------------------------
        # Validate response
        # -------------------------------------------------

        if not isinstance(
            data,
            dict
        ):

            data = fallback_results


        llm_results = data.get(
            "results",
            []
        )


        if not isinstance(
            llm_results,
            list
        ):

            llm_results = []


        # -------------------------------------------------
        # Valid IDs from current batch
        # -------------------------------------------------

        valid_ids: set[
            tuple[int, int]
        ] = set()


        for combination in batch:

            shirt = combination.get(
                "shirt",
                {}
            )


            pant = combination.get(
                "pant",
                {}
            )


            if not isinstance(
                shirt,
                dict
            ):
                shirt = {}


            if not isinstance(
                pant,
                dict
            ):
                pant = {}


            shirt_id = safe_int(
                shirt.get("id"),
                default=0
            )


            pant_id = safe_int(
                pant.get("id"),
                default=0
            )


            valid_ids.add(
                (
                    shirt_id,
                    pant_id
                )
            )


        # -------------------------------------------------
        # Process LLM results
        # -------------------------------------------------

        for item in llm_results:

            if not isinstance(
                item,
                dict
            ):
                continue


            shirt_id = safe_int(
                item.get("shirt_id"),
                default=0
            )


            pant_id = safe_int(
                item.get("pant_id"),
                default=0
            )


            combination_key = (
                shirt_id,
                pant_id
            )


            # Reject unknown IDs
            if combination_key not in valid_ids:
                continue


            llm_score = safe_float(
                item.get("color_score"),
                default=0.0
            )


            llm_score = max(
                0.0,
                min(
                    100.0,
                    llm_score
                )
            )


            reason = safe_string(
                item.get("reason"),
                default="Suitable outfit combination."
            )


            # -------------------------------------------------
            # Find original combination
            # -------------------------------------------------

            original_combination = None


            for combination in batch:

                shirt = combination.get(
                    "shirt",
                    {}
                )


                pant = combination.get(
                    "pant",
                    {}
                )


                if not isinstance(
                    shirt,
                    dict
                ):
                    shirt = {}


                if not isinstance(
                    pant,
                    dict
                ):
                    pant = {}


                current_key = (

                    safe_int(
                        shirt.get("id"),
                        default=0
                    ),

                    safe_int(
                        pant.get("id"),
                        default=0
                    ),

                )


                if current_key == combination_key:

                    original_combination = (
                        combination
                    )

                    break


            if original_combination is None:
                continue


            # -------------------------------------------------
            # Python score
            # -------------------------------------------------

            python_score = (
                calculate_python_color_score(
                    original_combination,
                    preferences,
                )
            )


            # -------------------------------------------------
            # Final score
            # -------------------------------------------------

            final_score = combine_scores(
                llm_score=llm_score,
                python_score=python_score,
                llm_weight=0.60,
                python_weight=0.40,
            )


            results[combination_key] = {

                "llm_score": round(
                    llm_score,
                    2
                ),

                "python_score": round(
                    python_score,
                    2
                ),

                "final_score": final_score,

                "color_reason": reason,

            }


    # =====================================================
    # PYTHON FALLBACK
    # =====================================================

    # If LLM did not return a result for some combinations,
    # calculate a safe deterministic result.

    for combination in combinations:

        shirt = combination.get(
            "shirt",
            {}
        )


        pant = combination.get(
            "pant",
            {}
        )


        if not isinstance(
            shirt,
            dict
        ):
            shirt = {}


        if not isinstance(
            pant,
            dict
        ):
            pant = {}


        shirt_id = safe_int(
            shirt.get("id"),
            default=0
        )


        pant_id = safe_int(
            pant.get("id"),
            default=0
        )


        key = (
            shirt_id,
            pant_id
        )


        if key in results:
            continue


        python_score = (
            calculate_python_color_score(
                combination,
                preferences,
            )
        )


        # Conservative fallback.
        # We do not pretend that Python generated
        # a semantic LLM score.

        llm_score = 0.0


        final_score = combine_scores(
            llm_score=llm_score,
            python_score=python_score,
            llm_weight=0.60,
            python_weight=0.40,
        )


        results[key] = {

            "llm_score": 0.0,

            "python_score": round(
                python_score,
                2
            ),

            "final_score": final_score,

            "color_reason":
                "Ranked using deterministic "
                "Python fashion rules because "
                "an AI score was unavailable.",

        }


    # =====================================================
    # SORT
    # =====================================================

    sorted_results = dict(
        sorted(
            results.items(),
            key=lambda item:
                safe_float(
                    item[1].get(
                        "final_score"
                    ),
                    default=0.0
                ),
            reverse=True,
        )
    )


    return sorted_results
