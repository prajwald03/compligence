import google.generativeai as genai
import json
import os

api_key = os.environ.get("GEMINI_API_KEY", "")
if api_key:
    genai.configure(api_key=api_key)

MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite"
]

generation_config = {
    "temperature": 0.1,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 2048,
    "response_mime_type": "application/json",
}

delta_generation_config = {
    "temperature": 0.2,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 2048,
    "response_mime_type": "text/plain",
}

# Default instances for backward compatibility
model = genai.GenerativeModel(
    model_name="gemini-3.5-flash-lite",
    generation_config=generation_config,
)
delta_model = genai.GenerativeModel(
    model_name="gemini-3.5-flash-lite",
    generation_config=delta_generation_config,
)

def generate_with_fallback(prompt: str, is_json: bool = True):
    config = generation_config if is_json else delta_generation_config
    last_err = None
    for model_name in MODELS:
        try:
            m = genai.GenerativeModel(model_name=model_name, generation_config=config)
            response = m.generate_content(prompt, request_options={"timeout": 30})
            if is_json:
                clean_text = response.text.strip()
                if clean_text.startswith("```json"):
                    clean_text = clean_text[7:]
                if clean_text.startswith("```"):
                    clean_text = clean_text[3:]
                if clean_text.endswith("```"):
                    clean_text = clean_text[:-3]
                clean_text = clean_text.strip()
                return json.loads(clean_text)
            return response.text
        except Exception as e:
            last_err = e
            print(f"[Gemini Helper] Model {model_name} failed: {e}. Trying next fallback...")
            continue
    print(f"[Gemini Helper] All models failed. Last error: {last_err}")
    return None

def extract_amendment(raw_text: str):
    prompt = f"""
    You are an expert regulatory compliance AI. Extract the following information from the text and return it strictly in the JSON format below.
    If the text is NOT a regulatory amendment or compliance obligation (e.g., routine transfer/appointment), set "is_compliance_obligation" to false.

    Schema:
    {{
      "authority": "string (e.g., Ministry of Labour & Employment)",
      "title": "string (title of amendment)",
      "notification_no": "string (if present)",
      "category": "string (LABOR, TAX, CORPORATE, or OTHER)",
      "effective_date": "YYYY-MM-DD or string",
      "is_compliance_obligation": boolean,
      "summary": "string (1-2 sentences)",
      "obligation_impact": "string (What does the company need to do)",
      "severity": "string (High, Medium, Low)"
    }}

    Text:
    {raw_text}
    """
    return generate_with_fallback(prompt, is_json=True)

def generate_delta_report(amendment_data: dict, relevant_policies: list):
    policies_text = ""
    for idx, p in enumerate(relevant_policies):
        policies_text += f"\nPolicy Snippet {idx+1}:\n{p}\n"

    prompt = f"""
    You are an expert Compliance Auditor. We have a new regulatory amendment and our current internal policies.
    Determine if our policies are compliant, need updates, or if we need a new policy entirely.

    Amendment Details:
    {json.dumps(amendment_data, indent=2)}

    Current Relevant Company Policies:
    {policies_text}

    Analyze the impact and output a JSON with the following schema:
    {{
        "status": "UPDATE_REQUIRED" | "NEW_POLICY_NEEDED" | "NO_ACTION",
        "delta_report": "A detailed markdown formatted string explaining the findings. If UPDATE_REQUIRED, include a 'Redline Diff' section showing the old clause and what the new clause should look like."
    }}
    """
    return generate_with_fallback(prompt, is_json=True)

def generate_side_by_side_comparison(amendment_text: str, relevant_policies: list):
    policies_text = ""
    for idx, p in enumerate(relevant_policies):
        policies_text += f"\nPolicy Snippet {idx+1}:\n{p}\n"

    prompt = f"""
    You are an expert Compliance Auditor. We have text from a new government amendment/clause and our current internal policies.
    Compare them and return a JSON object with exactly this schema:
    {{
        "amendment_clause": "The core text or summary of the new government amendment/clause.",
        "policy_update": "The exact wording in our policies that needs to be updated and what the new wording should be."
    }}
    If no policies are relevant, state that in policy_update.

    Amendment Details:
    {amendment_text}

    Current Relevant Company Policies:
    {policies_text}
    """
    return generate_with_fallback(prompt, is_json=True)
