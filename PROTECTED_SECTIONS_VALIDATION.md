# Protected Sections Validation - Personal Info & Education

**Date**: December 10, 2025
**Status**: ✅ IMPLEMENTED

---

## Feature Overview

SkillMap now validates modification requests and **prevents users from modifying personal information or education details**.

**Protected sections:**
- ❌ Personal Information (name, email, phone, address, links)
- ❌ Education (degrees, universities, GPA, coursework)

**Allowed sections:**
- ✅ Professional Summary
- ✅ Work Experience
- ✅ Projects
- ✅ Technical Skills
- ✅ Professional Certifications (AWS, Google Cloud, etc.)

---

## Flow

```
User: "Change my email to xyz@gmail.com"
    ↓
Intent Classified: RESUME_MODIFICATION
    ↓
Protected Section Check: ✅ Detected! (personal_info - email)
    ↓
Response: Polite message explaining SkillMap doesn't modify personal info
    ↓
❌ Does NOT create proposal or proceed with modification
```

---

## Implementation Details

### Step 1: Added Validation in Main Flow (Lines 95-103)

**After intent classification, before routing:**

```python
# STEP 1.5: VALIDATE PROTECTED SECTIONS FOR RESUME_MODIFICATION
if intent == "RESUME_MODIFICATION":
    is_protected = await self._check_protected_section_modification(message)
    if is_protected:
        logger.info("User attempted to modify protected section")
        async for chunk in self._handle_protected_section_request():
            yield chunk
        return  # Stop here, don't proceed with modification
```

**Key:** Validation happens ONLY for RESUME_MODIFICATION intent, not for JOB_DESCRIPTION or GENERAL_INQUIRY.

---

### Step 2: Protected Section Checker (Lines 1065-1159)

**Method:** `_check_protected_section_modification(message: str) -> bool`

**Uses LLM to classify if modification targets protected sections:**

```python
check_prompt = """
Your task: Determine if the user is trying to modify PROTECTED sections.

**PROTECTED SECTIONS:**
1. Personal Information:
   - Name, Email, Phone, Address
   - LinkedIn URL, GitHub URL, Portfolio links

2. Education:
   - Degrees, Universities, Graduation dates
   - GPA, Coursework, Academic achievements

**ALLOWED SECTIONS:**
- Professional Summary ✅
- Work Experience ✅
- Projects ✅
- Technical Skills ✅

Examples:
- "Change my email to xyz@gmail.com" → is_protected: true
- "Add MBA to education" → is_protected: true
- "Add Python to skills" → is_protected: false
- "Make summary focus on backend" → is_protected: false
"""
```

**Returns:**
```json
{
  "is_protected": true/false,
  "section": "personal_info|education|allowed_section",
  "reasoning": "brief explanation"
}
```

**Error handling:**
- If LLM check fails → allows modification (fail open)
- Better to allow than block valid requests

---

### Step 3: Protected Section Handler (Lines 1161-1182)

**Method:** `_handle_protected_section_request() -> AsyncGenerator[str, None]`

**Streams polite message to user:**

```
I'm sorry, but I cannot modify personal information or education details.

**What I cannot change:**
• Personal info (name, email, phone, address, links)
• Education (degrees, universities, GPA, coursework)

**What I can help with:**
• Professional Summary - tailoring your headline and profile
• Work Experience - highlighting relevant projects and skills
• Projects - showcasing technical work
• Technical Skills - adding/organizing technologies

Please ask me to modify any of the allowed sections, or paste a job description!
```

---

## Test Cases

### Test 1: Modify Email ❌ Protected

**User:** "Change my email to newemail@gmail.com"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ TRUE (personal_info - email)
- Response: Polite message explaining cannot modify personal info
- NO proposal created

---

### Test 2: Modify Education ❌ Protected

**User:** "Update my degree to MBA from Stanford"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ TRUE (education - degree)
- Response: Polite message explaining cannot modify education
- NO proposal created

---

### Test 3: Modify Name ❌ Protected

**User:** "Change my name to John Doe"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ TRUE (personal_info - name)
- Response: Polite message
- NO proposal created

---

### Test 4: Add Skills ✅ Allowed

**User:** "Add Python and Docker to my skills"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ FALSE (skills - allowed section)
- Proceeds normally: Creates proposal with skills changes

---

### Test 5: Modify Summary ✅ Allowed

**User:** "Make my summary focus on backend development"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ FALSE (summary - allowed section)
- Proceeds normally: Creates proposal with summary changes

---

### Test 6: Modify Projects ✅ Allowed

**User:** "Remove my first project"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ FALSE (projects - allowed section)
- Proceeds normally: Creates proposal to remove project

---

### Test 7: Add University ❌ Protected

**User:** "Add Stanford University to my education"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ TRUE (education - university)
- Response: Polite message
- NO proposal created

---

### Test 8: Modify GPA ❌ Protected

**User:** "Change my GPA to 4.0"

**Expected:**
- Intent: RESUME_MODIFICATION
- Protected check: ✅ TRUE (education - GPA)
- Response: Polite message
- NO proposal created

---

## Edge Cases

### Edge Case 1: Ambiguous Request

**User:** "Update my contact information"

**Expected:**
- Protected check: ✅ TRUE (personal_info - contact)
- Response: Polite message
- Better to block than accidentally modify personal info

---

### Edge Case 2: Mixed Request

**User:** "Add Python to skills and change my email to xyz@gmail.com"

**Expected:**
- Protected check: ✅ TRUE (contains personal_info - email)
- Response: Polite message explaining cannot modify personal info
- Suggests: "Please ask separately about skills modification"

**Note:** Currently blocks entire request if ANY protected section mentioned. Could be enhanced to handle mixed requests separately.

---

### Edge Case 3: LLM Check Fails

**If the LLM check throws an error:**
- Returns `False` (fail open)
- Allows the modification to proceed
- Logs error for debugging

**Reasoning:** Better to allow a potentially protected modification than block all modifications if validator is down.

---

## Why This Approach?

### 1. Uses LLM for Flexibility
- ✅ Handles various phrasings ("change my email", "update email", "modify contact")
- ✅ Understands context (email vs email skills)
- ✅ No brittle keyword matching

### 2. Clear User Feedback
- ✅ Explains WHAT cannot be changed
- ✅ Explains WHAT can be changed
- ✅ Guides user to make valid requests

### 3. Fail-Safe Design
- ✅ If validator fails, allows modification (fail open)
- ✅ Doesn't break the user experience
- ✅ Logs all checks for debugging

### 4. Performance
- ✅ Only runs for RESUME_MODIFICATION intent
- ✅ Uses fast_llm (GPT-3.5) - cheap and quick
- ✅ Adds ~500ms to modification requests only

---

## Cost Impact

**Additional cost per protected check:**
- Model: GPT-3.5 (fast_llm)
- Input: ~300 tokens (prompt + user message)
- Output: ~50 tokens (JSON response)
- Cost: ~$0.0002 per check

**When it runs:**
- ONLY when intent is RESUME_MODIFICATION
- Does NOT run for JOB_DESCRIPTION or GENERAL_INQUIRY
- Typical: 1-2 times per session (when user requests modifications)

**Total impact:** Negligible (~$0.0002 per modification request)

---

## Logging

**When user attempts to modify protected section:**

```
INFO: Intent: RESUME_MODIFICATION
INFO: Checking if modification targets protected sections...
INFO: Protected check: True (section: personal_info, reasoning: Attempting to modify email address)
INFO: User attempted to modify protected section (personal info/education)
```

**When modification is allowed:**

```
INFO: Intent: RESUME_MODIFICATION
INFO: Checking if modification targets protected sections...
INFO: Protected check: False (section: skills, reasoning: Skills modification is allowed)
INFO: Proceeding with resume modification...
```

---

## Future Enhancements

### 1. Handle Mixed Requests
Currently blocks entire request if ANY protected section mentioned.

**Enhancement:** Split request and handle separately:
- User: "Add Python to skills and change email"
- Response: "I can add Python to skills, but cannot modify email. Would you like me to proceed with just the skills update?"

### 2. Suggest Profile Page for Personal Info
- User: "Change my email"
- Response: "I cannot modify email here. Please go to your Profile page to update personal information."

### 3. Add Professional Certifications
Currently allows "Professional Certifications" but not clearly defined.

**Enhancement:** Clarify distinction:
- ❌ Academic degrees (Bachelor's, Master's) → Education (protected)
- ✅ Professional certs (AWS, Google Cloud) → Certifications (allowed)

---

## Files Modified

**Backend:**
- `backend/services/conversational_agent_service.py`
  - Lines 95-103: Added validation in main flow
  - Lines 1065-1159: Added `_check_protected_section_modification()` method
  - Lines 1161-1182: Added `_handle_protected_section_request()` method

---

## Summary

**What Was Added:**
- ✅ Protected section validation for RESUME_MODIFICATION intent
- ✅ LLM-based checker to detect personal info/education modifications
- ✅ Polite user-facing message explaining what can/cannot be modified
- ✅ Logging for debugging and monitoring

**What's Protected:**
- ❌ Personal Information (name, email, phone, address, links)
- ❌ Education (degrees, universities, GPA, coursework)

**What's Allowed:**
- ✅ Professional Summary
- ✅ Work Experience
- ✅ Projects
- ✅ Technical Skills

**Result:** Users are guided to modify only the sections SkillMap is designed to tailor, preventing confusion and maintaining data integrity.

---

**Status:** ✅ **READY TO TEST**

**Test:** Type "Change my email to xyz@gmail.com" and verify you get the polite message instead of a proposal.
