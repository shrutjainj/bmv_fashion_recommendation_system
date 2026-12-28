from recommend.llm_service import extract_preferences

request = "I need a relaxed fit outfit under ₹2000 for a college event."

preferences = extract_preferences(request)

print(preferences)