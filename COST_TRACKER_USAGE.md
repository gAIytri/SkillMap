# Cost Tracker Usage Guide

**Purpose**: Track token usage and costs in real-time for testing and optimization

---

## ✅ **How It Works**

The cost tracker automatically logs every LLM call to the console with:
- Model used (GPT-4 or GPT-3.5)
- Operation name (analyze_jd, tailor_summary, etc.)
- Input/output tokens
- Cost for that specific call

At the end of each tailoring session, it prints a summary showing total costs.

---

## 🎯 **Enable/Disable Tracking**

### Enable (Default)
Cost tracking is **enabled by default**. No action needed!

### Disable
Set environment variable:
```bash
export TRACK_COSTS=false
```

Or in `.env`:
```
TRACK_COSTS=false
```

---

## 📊 **What You'll See**

### During Tailoring (Individual Calls):
```
================================================================================
💰 LLM CALL TRACKED
================================================================================
Model:         gpt-3.5-turbo
Operation:     analyze_jd_and_resume
Input tokens:  2,458
Output tokens: 156
Cost:          $0.0068
================================================================================
```

### After Tailoring (Session Summary):
```
================================================================================
📊 SESSION COST SUMMARY
================================================================================

GPT-4:
  Calls:        2
  Input tokens: 3,245
  Output tokens: 892
  Cost:         $0.1507

GPT-3.5-TURBO:
  Calls:        3
  Input tokens: 2,856
  Output tokens: 423
  Cost:         $0.0051

────────────────────────────────────────────────────────────────────────────────
TOTAL COST:     $0.1558
================================================================================
```

---

## 🧪 **Testing Workflow**

### Step 1: Start Backend
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload
```

### Step 2: Perform Tailoring
1. Open frontend
2. Paste a job description
3. Click "Proceed with proposed changes"
4. Watch backend console for cost tracking

### Step 3: Analyze Results
Check backend console for:
- ✅ Each LLM call shows model used (GPT-3.5 vs GPT-4)
- ✅ Total cost per tailoring session
- ✅ Verify hybrid approach is working (summary/skills use GPT-3.5, experience/projects use GPT-4)

---

## 💡 **What To Look For**

### ✅ **Good Signs** (Optimized):
```
💰 LLM CALL TRACKED - gpt-3.5-turbo - analyze_jd_and_resume - $0.0068
💰 LLM CALL TRACKED - gpt-3.5-turbo - tailor_professional_summary - $0.0012
💰 LLM CALL TRACKED - gpt-3.5-turbo - tailor_skills - $0.0008
💰 LLM CALL TRACKED - gpt-4 - tailor_experience - $0.0845
💰 LLM CALL TRACKED - gpt-4 - tailor_projects - $0.0622

SESSION TOTAL: $0.1555 ✅ (Good!)
```

### ❌ **Bad Signs** (Not Optimized):
```
💰 LLM CALL TRACKED - gpt-4 - analyze_jd_and_resume - $0.0820
💰 LLM CALL TRACKED - gpt-4 - tailor_professional_summary - $0.0650
💰 LLM CALL TRACKED - gpt-4 - tailor_skills - $0.0420
...

SESSION TOTAL: $0.4200 ❌ (Too expensive!)
```

---

## 📝 **Files Involved**

1. `/backend/utils/cost_tracker.py` - Core tracking logic
2. `/backend/services/conversational_agent_service.py` - Tracks each LLM call
3. `/backend/routers/chat.py` - Logs session summary after tailoring

---

## 🗑️ **Removing After Testing**

When you're done testing and want to remove cost tracking:

### Option 1: Disable (Keep code, turn off logging)
```bash
export TRACK_COSTS=false
```

### Option 2: Remove Completely
1. **Delete tracker file**:
   ```bash
   rm backend/utils/cost_tracker.py
   ```

2. **Remove imports** from these files:
   - `/backend/services/conversational_agent_service.py` (line 18)
   - `/backend/routers/chat.py` (line 21)

3. **Remove tracking calls** from:
   - `conversational_agent_service.py`:
     - Lines 199-206 (analyze_jd_and_resume)
     - Lines 274-281 (tailor_professional_summary)
     - Lines 351-358 (tailor_experience)
     - Lines 434-441 (tailor_projects)
     - Lines 517-524 (tailor_skills)
     - Lines 603-610 (tailor_generic_section)
   - `chat.py`:
     - Lines 581-582 (session summary and reset)

---

## 📊 **Expected Costs (Reference)**

### Per Tailoring (With Hybrid Approach):
- **Analysis (GPT-3.5)**: $0.002 - $0.01
- **Summary (GPT-3.5)**: $0.001 - $0.003
- **Skills (GPT-3.5)**: $0.001 - $0.002
- **Experience (GPT-4)**: $0.06 - $0.12
- **Projects (GPT-4)**: $0.05 - $0.10

**Total**: $0.11 - $0.24 per tailoring

### Per JD Paste (No Proceed):
- **Streaming Analysis (GPT-4)**: $0.05 - $0.10

---

## ⚠️ **Important Notes**

1. **Token counts are estimates if not available** from API response
2. **Streaming calls are NOT tracked** (only non-streaming tailoring calls)
3. **Prices are as of December 2024** - update `PRICING` dict in `cost_tracker.py` if needed
4. **Console only** - doesn't save to database or file

---

## 🎯 **Usage Tips**

### For Testing:
- Leave enabled to verify optimizations
- Compare costs before/after changes
- Check which model is being used for each operation

### For Production:
- Disable tracking (set `TRACK_COSTS=false`)
- Or remove code completely
- Add proper monitoring/analytics if needed

---

**Quick Start**: Just run backend and tailor a resume - you'll see costs printed automatically! 🚀
