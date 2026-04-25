import json
import re
import requests
import os
from dotenv import load_dotenv
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
GROQ_API_KEY = "GROQ_API_KEY"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"

# ─────────────────────────────────────────────
# OPTIONAL CRITERIA
# Add criterion names here (exactly as extracted) to mark them optional.
# Optional criteria that Fail will NOT affect the overall eligibility verdict.
# ─────────────────────────────────────────────
OPTIONAL_CRITERIA = {
    # "bank_solvency_certificate",
    # "digital_signature_certificate",
    # "environmental_clearance_certificate",
    # "safety_compliance_certificate",
}

# ─────────────────────────────────────────────
# LLM CALL
# ─────────────────────────────────────────────
def ask_llm(prompt, max_tokens=500):
    print(f">>> Calling Groq with model: {GROQ_MODEL}")
    try:
        response = requests.post(GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0,
                "max_tokens": max_tokens
            },
            timeout=60
        )
        print(f">>> Groq status: {response.status_code}")
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            print(f">>> Groq error: {response.text}")
            return ""
    except Exception as e:
        print(f">>> Groq exception: {e}")
        return ""

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def safe_parse_json(text, expected_type=list):
    try:
        if expected_type == list:
            start = text.find("[")
            end = text.rfind("]") + 1
        else:
            start = text.find("{")
            end = text.rfind("}") + 1
        if start == -1 or end == 0:
            return [] if expected_type == list else {}
        return json.loads(text[start:end])
    except:
        return [] if expected_type == list else {}


def chunk_text(text, chunk_size=4000, overlap=200):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


def extract_number(text):
    """
    Strip leading list index (e.g. '8. ') then return the largest
    number found — the actual value, not the list position.
    """
    text = re.sub(r'^\s*\d+\.\s*', '', text.strip())
    matches = re.findall(r'\b\d+(?:\.\d+)?\b', text)
    if not matches:
        return None
    return max(float(m) for m in matches)


def find_best_line(bidder_text, keywords, need_number=True):
    """
    Score every non-empty line by keyword overlap.
    Strips leading list numbers before scoring.
    """
    best_line = None
    best_score = 0

    for line in bidder_text.splitlines():
        line = line.strip()
        if not line:
            continue
        clean = re.sub(r'^\d+\.\s*', '', line)
        clean_lower = clean.lower()

        score = sum(1 for k in keywords if k in clean_lower)

        if need_number:
            if score > best_score and re.search(r'\b\d+\b', clean):
                best_score = score
                best_line = clean
        else:
            if score > best_score:
                best_score = score
                best_line = clean

    return best_line

# ─────────────────────────────────────────────
# TENDER — extract criteria
# ─────────────────────────────────────────────
def extract_criteria(tender_text):
    chunks = chunk_text(tender_text)
    all_criteria = []
    seen_names = set()
    seen_descriptions = set()

    for i, chunk in enumerate(chunks):
        print(f"Extracting criteria: chunk {i+1}/{len(chunks)}")

        prompt = f"""Extract ALL eligibility criteria from this tender section.
Return ONLY a valid JSON array, no markdown, no explanation.

Fields required:
- "name": unique snake_case id. For clause compliance items use the format "comply_clause_16", "comply_clause_17" etc (include the clause number).
- "description": exact criterion text as written in the document
- "type": one of "numeric", "boolean", "document"
- "threshold": required number as integer (null if not numeric)
- "unit": e.g. "crore", "years", "projects", "employees", "engineers" (null if not applicable)
- "mandatory": true or false

IMPORTANT: Every item must have a completely unique "name". Never reuse or repeat a name.

Tender section:
{chunk}

Return only the JSON array:"""

        result = ask_llm(prompt, max_tokens=4000)
        if not result:
            continue

        criteria = safe_parse_json(result, list)

        for c in criteria:
            name = c.get("name", "")
            desc = c.get("description", "").strip().lower()[:80]

            if not name or desc in seen_descriptions:
                continue
            seen_descriptions.add(desc)

            # Make name unique if collision
            original = name
            counter = 2
            while name in seen_names:
                name = f"{original}_{counter}"
                counter += 1
            c["name"] = name
            seen_names.add(name)

            # ── Apply OPTIONAL_CRITERIA overrides ──────────────
            if c["name"] in OPTIONAL_CRITERIA:
                c["mandatory"] = False

            all_criteria.append(c)

    # ── Auto-fill any clause numbers the LLM missed ────────────
    found_clause_nums = set()
    for c in all_criteria:
        m = re.search(r'clause[_\s]+(\d+)', c.get("name", ""), re.IGNORECASE)
        if m:
            found_clause_nums.add(int(m.group(1)))

    all_clause_nums = set(
        int(m) for m in re.findall(
            r'technical specification clause\s+(\d+)', tender_text, re.IGNORECASE
        )
    )

    missing = all_clause_nums - found_clause_nums
    if missing:
        print(f"LLM missed clauses: {sorted(missing)} — adding from tender text directly")

    for num in sorted(missing):
        name = f"comply_clause_{num}"
        mandatory = name not in OPTIONAL_CRITERIA
        all_criteria.append({
            "name": name,
            "description": f"Bidder must comply with technical specification clause {num} and provide supporting documents",
            "type": "document",
            "threshold": None,
            "unit": None,
            "mandatory": mandatory
        })
        seen_names.add(name)

    print(f"Total unique criteria extracted: {len(all_criteria)}")
    print(f"Mandatory : {sum(1 for c in all_criteria if c.get('mandatory'))}")
    print(f"Optional  : {sum(1 for c in all_criteria if not c.get('mandatory'))}")
    print([c.get("name") for c in all_criteria])
    return all_criteria

# ─────────────────────────────────────────────
# BIDDER — pass through raw text
# ─────────────────────────────────────────────
def extract_bidder_info(bidder_text):
    return bidder_text

# ─────────────────────────────────────────────
# EVALUATE — one criterion
# ─────────────────────────────────────────────
def evaluate_single_criterion(criterion, bidder_text):
    criterion_desc = criterion.get('description', '')
    threshold = criterion.get('threshold')
    unit = criterion.get('unit', '') or ''
    ctype = criterion.get('type', '')

    # ── NUMERIC: Python comparison, no LLM needed ──────────────
    if ctype == 'numeric' and threshold is not None:
        keywords = [
            w for w in re.findall(r'\b\w{4,}\b', criterion_desc.lower())
            if w not in {
                'must', 'should', 'least', 'minimum', 'required',
                'bidder', 'with', 'have', 'that', 'this', 'last',
                'years', 'crore', 'provide', 'valid', 'from',
                'completed', 'similar', 'domain', 'annual'
            }
        ]

        best_line = find_best_line(bidder_text, keywords, need_number=True)

        if best_line:
            found_num = extract_number(best_line)
            if found_num is not None:
                passed = found_num >= float(threshold)
                return {
                    "status": "Pass" if passed else "Fail",
                    "actual_value": str(found_num),
                    "source_text": best_line[:120],
                    "reason": f"Found {found_num} {unit}, requirement is {threshold} {unit}."
                }

        return {
            "status": "Fail",
            "actual_value": None,
            "source_text": None,
            "reason": f"Could not find a numeric value for '{criterion_desc}' in bidder document."
        }

    # ── CLAUSE COMPLIANCE: pure regex, no LLM ──────────────────
    clause_match = re.search(r'clause\s+(\d+)', criterion_desc, re.IGNORECASE)
    if clause_match:
        clause_num = clause_match.group(1)

        pattern = re.search(
            rf'\bclause\s+{clause_num}\b.*?(complies|attached|provided|submitted)',
            bidder_text, re.IGNORECASE | re.DOTALL
        )
        if pattern:
            return {
                "status": "Pass",
                "actual_value": f"Clause {clause_num} compliance confirmed",
                "source_text": pattern.group(0)[:120].strip(),
                "reason": f"Bidder explicitly states compliance with clause {clause_num}."
            }

        mentioned = re.search(rf'\bclause\s+{clause_num}\b', bidder_text, re.IGNORECASE)
        if not mentioned:
            return {
                "status": "Fail",
                "actual_value": None,
                "source_text": None,
                "reason": f"Clause {clause_num} not mentioned anywhere in bidder document."
            }

        # Mentioned but no compliance keyword — ask LLM with tight window
        start = max(0, mentioned.start() - 50)
        end = min(len(bidder_text), mentioned.end() + 200)
        search_window = bidder_text[start:end]

        result = ask_llm(
            f"Does this text confirm the bidder complies with clause {clause_num}?\n"
            f"TEXT: {search_window}\nReply with ONLY one word: Yes or No",
            max_tokens=5
        ).strip().lower()

        if "yes" in result:
            return {
                "status": "Pass",
                "actual_value": "Yes",
                "source_text": search_window[:100],
                "reason": f"Bidder confirms compliance with clause {clause_num}."
            }
        return {
            "status": "Fail",
            "actual_value": "No",
            "source_text": None,
            "reason": f"Bidder does not confirm compliance with clause {clause_num}."
        }

    # ── BOOLEAN / DOCUMENT: keyword search then LLM fallback ───
    key_terms = re.findall(r'\b[A-Z][A-Z0-9]{1,}\b', criterion_desc)
    content_words = [
        w for w in re.findall(r'\b\w{5,}\b', criterion_desc.lower())
        if w not in {
            'must', 'should', 'valid', 'required', 'provide',
            'bidder', 'company', 'certificate', 'document', 'supporting'
        }
    ]

    best_line = find_best_line(
        bidder_text,
        [t.lower() for t in key_terms] + content_words,
        need_number=False
    )

    if best_line:
        negative = any(
            neg in best_line.lower()
            for neg in ['not ', 'no ', 'invalid', 'expired', 'absent', 'unavailable']
        )
        if negative:
            return {
                "status": "Fail",
                "actual_value": best_line[:80],
                "source_text": best_line[:120],
                "reason": "Found but context suggests non-compliance."
            }
        return {
            "status": "Pass",
            "actual_value": best_line[:80],
            "source_text": best_line[:120],
            "reason": "Relevant entry found in bidder document."
        }

    # LLM fallback
    search_window = bidder_text[:4000]
    prompt = f"""Task: Does the bidder satisfy this requirement?

REQUIREMENT: {criterion_desc}

BIDDER TEXT:
{search_window}

Answer ONLY with this JSON, no other text:
{{"status": "___", "actual_value": "___", "source_text": "___", "reason": "___"}}

"status" must be exactly one of: Pass / Fail / Review"""

    for attempt in range(3):
        result = ask_llm(prompt, max_tokens=200)
        parsed = safe_parse_json(result, dict)
        if parsed and parsed.get("status") in ("Pass", "Fail", "Review"):
            return parsed
        print(f"  Parse failed attempt {attempt+1}: {repr(result[:100])}")

    # Final yes/no fallback
    simple = ask_llm(
        f'Does this text prove: "{criterion_desc}"?\n'
        f'TEXT: {search_window[:1500]}\nReply Yes or No only.',
        max_tokens=5
    ).strip().lower()

    if "yes" in simple:
        return {
            "status": "Pass",
            "actual_value": "Yes",
            "source_text": search_window[:100],
            "reason": "Bidder text confirms compliance."
        }
    if "no" in simple:
        return {
            "status": "Fail",
            "actual_value": "No",
            "source_text": None,
            "reason": "Bidder text does not confirm compliance."
        }

    return {
        "status": "Review",
        "actual_value": None,
        "source_text": None,
        "reason": "Could not parse model response — needs manual check"
    }

# ─────────────────────────────────────────────
# EVALUATE — all criteria for one bidder
# ─────────────────────────────────────────────
def evaluate(criteria, bidder_text):
    results = []

    for criterion in criteria:
        print(f"  Checking: {criterion.get('name')} (mandatory={criterion.get('mandatory')})...")
        verdict = evaluate_single_criterion(criterion, bidder_text)

        results.append({
            "criterion": criterion.get("name", "").replace("_", " ").title(),
            "description": criterion.get("description", ""),
            "mandatory": criterion.get("mandatory", True),
            "expected": f"{criterion.get('threshold') or ''} {criterion.get('unit') or ''}".strip(),
            "actual": verdict.get("actual_value"),
            "source": verdict.get("source_text"),
            "status": verdict.get("status", "Review"),
            "reason": verdict.get("reason", "")
        })

    # Only mandatory Fails/Reviews block eligibility
    has_fail   = any(r["status"] == "Fail"   and r["mandatory"] for r in results)
    has_review = any(r["status"] == "Review" and r["mandatory"] for r in results)

    if has_fail:
        overall = "Not Eligible"
    elif has_review:
        overall = "Review"
    else:
        overall = "Eligible"

    return {"overall_status": overall, "details": results}