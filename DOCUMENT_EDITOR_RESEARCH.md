# Document Editor Research for SkillMap - Alternative to OnlyOffice

**Date**: December 11, 2025
**Status**: Research Complete - Decision Pending
**Project**: SkillMap AI Resume Tailoring Platform

---

## 📋 Table of Contents

1. [Problem Statement](#problem-statement)
2. [Current Architecture](#current-architecture)
3. [Research Findings](#research-findings)
4. [Licensing Analysis](#licensing-analysis)
5. [Solution Comparison](#solution-comparison)
6. [Recommendations](#recommendations)
7. [Next Steps](#next-steps)

---

## Problem Statement

### Current Situation
- **Current Editor**: OnlyOffice Document Server (Docker, port 8080)
- **Issue**: OnlyOffice is expensive for closed-source commercial projects
- **Use Case**: Single-user resume editing (no collaboration needed)
- **Requirement**: Inline DOCX editing in browser

### User Requirements
1. ✅ Inline editing capability
2. ✅ Takes DOCX file as input (like OnlyOffice)
3. ✅ Shows easily in browser
4. ✅ Works with existing doc generation service
5. ✅ **FREE for commercial closed-source paid subscription app**
6. ✅ Basic editing only (no advanced collaboration features)

---

## Current Architecture

### Tech Stack
- **Backend**: FastAPI + Python 3.12 on Google Cloud Run (us-central1)
- **Frontend**: React 18 + Vite on Vercel
- **Database**: Neon PostgreSQL (serverless, us-east-1)
- **Document Server**: OnlyOffice (Docker, local: port 8080)
- **AI**: OpenAI GPT-4 + LangChain/LangGraph

### Current OnlyOffice Workflow
```
1. Backend generates DOCX from resume_json
   ↓
2. OnlyOffice loads and displays DOCX via signed token
   ↓
3. User edits inline in browser
   ↓
4. OnlyOffice auto-saves via callback endpoint
   ↓
5. Backend receives saved DOCX and stores it
   ↓
6. Updates project.updated_at (triggers cache invalidation)
```

### Existing Files
- **Docker**: `docker-compose.yml` - OnlyOffice container
- **Backend**: `backend/routers/onlyoffice.py` (424 lines)
- **Frontend**: `frontend/src/components/project-editor/OnlyOfficeEditor.jsx` (135 lines)
- **Frontend**: `frontend/src/pages/ProjectTailor.jsx` (140 lines)
- **Styles**: `frontend/src/styles/onlyoffice-overrides.css`

---

## Research Findings

### Solution 1: Collabora Online

**Overview**: Open-source LibreOffice-based document server, similar to OnlyOffice

#### Pros
- ✅ Free and Open Source (Mozilla Public License - MPLv2)
- ✅ Powerful LibreOffice-based editor
- ✅ Real-time collaboration (not needed but available)
- ✅ Full DOCX support (full compatibility)
- ✅ Self-hostable via Docker
- ✅ REST API for integration
- ✅ Nearly drop-in replacement for OnlyOffice

#### Cons
- ⚠️ Requires LibreOffice dependencies (but we already have this!)
- ⚠️ Self-hosting needed (but we're comfortable with Docker)
- ⚠️ **Licensing ambiguity for commercial use**

#### Versions & Licensing

| Version | Cost | License | Commercial Use? | Recommendation |
|---------|------|---------|-----------------|----------------|
| **CODE (Development Edition)** | FREE | MPLv2 binaries with restrictions | ⚠️ "Testing & home use only" | ❌ NOT for production paid apps |
| **Enterprise** | €1.82/user/month | Commercial | ✅ YES | ✅ For production |
| **Build from Source** | FREE | MPLv2 | ✅ YES | ⚠️ You maintain it yourself |

**Official Documentation Quote**:
> "CODE is not recommended for business or production environments, though it is perfect for testing, home use or small teams."

#### Conclusion on Collabora
- **Free CODE edition**: Not explicitly allowed for commercial paid apps
- **Enterprise**: Costs money (defeats the purpose)
- **Build from source**: FREE for commercial use but requires maintenance

---

### Solution 2: Mammoth.js + ContentEditable

**Overview**: DOCX to HTML converter + HTML editing

#### Pros
- ✅ **100% FREE** (BSD-2-Clause License)
- ✅ **FREE for commercial closed-source use** - only requirement: include copyright notice
- ✅ Lightweight client-side library
- ✅ Already have Mammoth.js in stack
- ✅ Simple integration
- ✅ Full control over UI

#### Cons
- ❌ **CRITICAL LIMITATION**: One-way converter only (DOCX → HTML)
- ❌ No HTML → DOCX conversion built-in
- ❌ Not designed for editing workflows
- ❌ Would need custom save logic (convert HTML back to DOCX)

#### Licensing
**BSD-2-Clause License**:
- ✅ Commercial use allowed
- ✅ Closed-source allowed
- ✅ No licensing fees
- ✅ Only requirement: Include original copyright notice

#### Conclusion on Mammoth.js
- **Not suitable** - it's a display/converter, not an editor
- Would require building HTML → DOCX conversion ourselves

---

### Solution 3: OnlyOffice Community Edition

**Overview**: Free version of OnlyOffice (what we might already be using!)

#### Versions

| Edition | Cost | License | Commercial Use? | Limit |
|---------|------|---------|-----------------|-------|
| **Community** | FREE | AGPL-3.0 | ✅ YES | 20 concurrent connections |
| **Enterprise** | Paid | Commercial | ✅ YES | Unlimited |

#### Key Points
- ✅ **Community Edition is FREE for commercial use**
- ✅ AGPL-3.0 license explicitly allows commercial use
- ✅ Full DOCX editing capabilities
- ✅ 20 concurrent connection limit is fine for our use case (single user editing)
- ✅ We might already be using this!

#### Docker Image
```yaml
# Community Edition (FREE)
image: onlyoffice/documentserver:latest
```

#### Action Required
**Check which edition we're currently using**:
```bash
docker ps
docker inspect skillmap-onlyoffice
# Check if we're using Community or Enterprise
```

---

### Solution 4: CKEditor 5

**Overview**: Modern rich text editor with DOCX export

#### Pros
- ✅ **Free GPL license** or commercial license available
- ✅ Modern, lightweight JavaScript editor
- ✅ Real-time collaboration features
- ✅ Export to DOCX via plugin
- ✅ No server infrastructure needed
- ✅ Excellent mobile support

#### Cons
- ⚠️ Not a full DOCX editor (HTML-based with export)
- ⚠️ Limited formatting compared to Word
- ⚠️ Would need to convert resume JSON → HTML → DOCX

#### Licensing
- **GPL**: FREE but requires open-sourcing your code
- **Commercial**: $1,999/year for closed-source

#### Conclusion
- **Not suitable** - GPL doesn't work for closed-source
- Commercial license costs money

---

### Solution 5: Quill Editor + docx Export

**Overview**: Rich text editor with DOCX export capability

#### Pros
- ✅ **MIT License** - FREE for commercial use
- ✅ Beautiful rich text editor
- ✅ Export to DOCX via plugin (`quill-to-word`)
- ✅ Mobile-friendly
- ✅ Production-ready

#### Cons
- ⚠️ Not native DOCX (uses Delta format internally)
- ⚠️ Need to convert DOCX → Quill on load
- ⚠️ Not true inline DOCX editing

#### Installation
```bash
npm install quill
npm install quill-to-word  # Export Quill content to DOCX
```

---

### Solution 6: docx-preview (Display Only)

**Overview**: DOCX preview/rendering library

#### Pros
- ✅ **MIT License** - FREE for commercial use
- ✅ Renders DOCX in browser
- ✅ Better than Mammoth (preserves more formatting)
- ✅ Actively maintained (2025)
- ✅ Works client-side only

#### Cons
- ❌ **Display only** - no editing capability
- ⚠️ Would need separate editing solution

---

### Solution 7: Improve Current JSON Editor (Hybrid Approach)

**Overview**: Enhance existing JSON editor instead of inline DOCX editing

#### Current Architecture
```
Display: PDF preview (right panel)
Edit: JSON editor (left panel)
Save: Re-generate DOCX from JSON
```

#### Proposed Improvements
1. **Rich Text Components** for summary/bullets
   ```jsx
   import ReactQuill from 'react-quill';

   <ReactQuill
     value={summary}
     onChange={setSummary}
     modules={{ toolbar: [['bold', 'italic', 'underline']] }}
   />
   ```

2. **Styled Preview** - Make JSON editor look like a document
3. **Live Updates** - Update PDF in real-time as user types
4. **Inline Section Editing** - Click to edit individual sections

#### Pros
- ✅ **FREE** - no new libraries, no licensing issues
- ✅ **Already have infrastructure** - JSON editing works
- ✅ **Simplest** - improve what exists instead of rebuilding
- ✅ **Most control** - JSON is source of truth
- ✅ **Mobile-friendly** - easier than DOCX editors
- ✅ **No document server needed**

#### Cons
- ⚠️ Not true inline DOCX editing
- ⚠️ User sees structured editor, not Word-like interface

---

## Licensing Analysis

### Summary Table

| Solution | License | Commercial Use | Closed Source | Cost | Suitable? |
|----------|---------|----------------|---------------|------|-----------|
| **OnlyOffice Community** | AGPL-3.0 | ✅ YES | ✅ YES | FREE | ✅ YES (likely already using) |
| **OnlyOffice Enterprise** | Commercial | ✅ YES | ✅ YES | Paid | ❌ NO (expensive) |
| **Collabora CODE** | MPLv2 with restrictions | ⚠️ "Testing only" | ⚠️ Unclear | FREE | ⚠️ RISKY |
| **Collabora Enterprise** | Commercial | ✅ YES | ✅ YES | €1.82/user/mo | ❌ NO (costs money) |
| **Collabora Source Build** | MPLv2 | ✅ YES | ✅ YES | FREE | ⚠️ High maintenance |
| **Mammoth.js** | BSD-2-Clause | ✅ YES | ✅ YES | FREE | ❌ NO (display only) |
| **CKEditor GPL** | GPL-2.0 | ❌ NO | ❌ NO | FREE | ❌ NO (must open source) |
| **CKEditor Commercial** | Commercial | ✅ YES | ✅ YES | $1,999/yr | ❌ NO (expensive) |
| **Quill + docx export** | MIT | ✅ YES | ✅ YES | FREE | ⚠️ MAYBE (not native DOCX) |
| **docx-preview** | MIT | ✅ YES | ✅ YES | FREE | ❌ NO (display only) |
| **Improved JSON Editor** | Your own code | ✅ YES | ✅ YES | FREE | ✅ YES (simplest) |

### Key Licensing Terms

#### AGPL-3.0 (OnlyOffice Community)
- ✅ Commercial use allowed
- ✅ Can use in closed-source applications
- ⚠️ If you modify the AGPL software, you must open-source your modifications
- ✅ **Our use case**: We're NOT modifying OnlyOffice, just using it as-is → OK!

#### MPLv2 (Collabora)
- ✅ Commercial use allowed
- ✅ Modifications must be open-sourced
- ⚠️ CODE binaries have additional proprietary restrictions

#### BSD-2-Clause (Mammoth.js)
- ✅ Most permissive license
- ✅ Commercial use allowed
- ✅ Closed-source allowed
- ✅ Only requirement: Include copyright notice

#### MIT (Quill, docx-preview)
- ✅ Very permissive
- ✅ Commercial use allowed
- ✅ Closed-source allowed
- ✅ Minimal requirements

---

## Solution Comparison

### Feature Comparison

| Feature | OnlyOffice Community | Collabora Online | Improved JSON Editor | Quill Editor |
|---------|---------------------|------------------|---------------------|--------------|
| **Free for Commercial** | ✅ YES | ⚠️ Unclear | ✅ YES | ✅ YES |
| **Inline DOCX Editing** | ✅ Full | ✅ Full | ❌ JSON-based | ❌ HTML-based |
| **DOCX Display** | ✅ Perfect | ✅ Perfect | ✅ Via PDF | ⚠️ Via export |
| **Auto-save** | ✅ Yes | ✅ Yes | ✅ Easy to add | ✅ Easy to add |
| **Mobile Support** | ✅ Good | ✅ Good | ✅ Excellent | ✅ Excellent |
| **Server Required** | ✅ Docker | ✅ Docker | ❌ No | ❌ No |
| **Integration Effort** | ✅ Already done | ⚠️ Medium | ✅ Low | ⚠️ Medium |
| **Maintenance** | ✅ Low | ⚠️ Medium | ✅ Very Low | ✅ Low |
| **User Experience** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Implementation Time** | ✅ 0 (already done) | ⚠️ 4 hours | ✅ 2-3 days | ⚠️ 3-4 days |

### Cost Comparison (Annual)

| Solution | Self-Hosted | Cloud/SaaS | Support |
|----------|-------------|------------|---------|
| **OnlyOffice Community** | $0 | N/A | Community |
| **OnlyOffice Enterprise** | Expensive | Expensive | Official |
| **Collabora CODE** | $0 (risky) | N/A | Community |
| **Collabora Enterprise** | ~$22/user/yr | ~$22/user/yr | Official |
| **Improved JSON Editor** | $0 | N/A | Your team |
| **Quill** | $0 | N/A | Community |

---

## Recommendations

### 🥇 **Primary Recommendation: Verify OnlyOffice Community Edition**

**Action**: Check if we're already using OnlyOffice Community Edition (FREE for commercial use)

**Steps**:
```bash
# 1. Check current Docker setup
docker ps
docker logs skillmap-onlyoffice

# 2. Check docker-compose.yml
cat docker-compose.yml | grep onlyoffice

# 3. Verify Community vs Enterprise
# Community uses: onlyoffice/documentserver:latest
# Enterprise uses: onlyoffice/documentserver-ee:latest
```

**If we're using Community Edition**:
- ✅ **Keep it!** It's FREE for commercial use
- ✅ 20 connection limit is perfect for our use case
- ✅ Already integrated and working
- ✅ No migration needed!

**Cost**: $0/month
**Risk**: None
**Effort**: 5 minutes to verify

---

### 🥈 **Alternative Recommendation: Improve JSON Editor**

**If we want to eliminate document server dependency entirely**

**Approach**:
1. Keep PDF preview for display (already works)
2. Enhance JSON editor with rich text components
3. Add live preview as user types
4. Inline section editing with better UX

**Pros**:
- ✅ **Completely FREE** - no licensing concerns
- ✅ **No server infrastructure** - client-side only
- ✅ **You control everything** - full customization
- ✅ **Simpler architecture** - fewer moving parts
- ✅ **Better mobile experience** - native form controls

**Cons**:
- ⚠️ Not true Word-like editing experience
- ⚠️ Requires UI/UX work (2-3 days)

**Cost**: $0/month
**Effort**: 2-3 days development

---

### 🥉 **Fallback Option: Build Collabora from Source**

**Only if OnlyOffice Community doesn't work**

**Approach**:
1. Clone Collabora Online source code
2. Build custom Docker image
3. Self-host and maintain

**Pros**:
- ✅ FREE for commercial use (MPLv2)
- ✅ Full DOCX editing
- ✅ Similar to OnlyOffice

**Cons**:
- ⚠️ High maintenance burden
- ⚠️ Need to handle updates/security patches
- ⚠️ More complex setup

**Cost**: $0/month
**Effort**: 1-2 days initial + ongoing maintenance

---

## Next Steps

### Immediate Actions (Priority Order)

#### Step 1: Verify Current Setup (5 minutes)
```bash
# Check which OnlyOffice edition we're using
docker inspect skillmap-onlyoffice

# Look for image name:
# Community: onlyoffice/documentserver:latest
# Enterprise: onlyoffice/documentserver-ee:latest
```

**If Community**: ✅ **DONE! We're good!**
**If Enterprise**: ⚠️ Proceed to Step 2

---

#### Step 2: Decision Point

Based on Step 1 results, choose path:

**Path A: Keep OnlyOffice Community** (Recommended if already using)
- ✅ Document current setup
- ✅ Add AGPL compliance notes
- ✅ No changes needed
- ✅ Continue development

**Path B: Improve JSON Editor** (Recommended if want simpler architecture)
- Create detailed UI/UX plan
- Implement rich text components
- Add live preview
- Migrate users gradually

**Path C: Build Collabora from Source** (Only if necessary)
- Set up build environment
- Create custom Docker image
- Test thoroughly
- Migrate from OnlyOffice

---

### Questions to Answer

1. **Which OnlyOffice edition are we currently using?**
   - Community (free) or Enterprise (paid)?

2. **What's the user preference?**
   - Keep Word-like editing (OnlyOffice/Collabora)?
   - Or simpler structured editor (JSON with enhancements)?

3. **What's the priority?**
   - Zero cost (stay with Community or improve JSON)?
   - Best UX (keep document server)?
   - Simplest architecture (eliminate document server)?

---

## Technical Implementation Notes

### OnlyOffice Community Edition Compliance

**AGPL-3.0 Requirements for Our Use Case**:

✅ **We comply because**:
- We use OnlyOffice as-is (no modifications to OnlyOffice code)
- Users access OnlyOffice through our application
- We don't redistribute OnlyOffice binaries
- We provide access via Docker container

❌ **We would NOT comply if**:
- We modified OnlyOffice source code without releasing modifications
- We tried to hide that we're using OnlyOffice
- We redistributed modified binaries

**Documentation Requirement**:
```markdown
# Third-Party Software

SkillMap uses OnlyOffice Document Server Community Edition
- License: AGPL-3.0
- Source: https://github.com/ONLYOFFICE/DocumentServer
- Version: [check version]
- Modifications: None (used as-is)
```

---

### Collabora Build from Source (If Needed)

**Build Steps**:
```bash
# 1. Clone repository
git clone https://github.com/CollaboraOnline/online.git
cd online

# 2. Build Docker image
docker build -t skillmap-collabora:latest .

# 3. Run container
docker run -d \
  -p 9980:9980 \
  -e "domain=localhost" \
  -e "username=admin" \
  -e "password=admin" \
  --name skillmap-collabora \
  skillmap-collabora:latest
```

**Maintenance Requirements**:
- Monitor security updates
- Rebuild image monthly
- Test before deploying updates
- Handle breaking changes

---

### Improved JSON Editor Implementation

**Technology Stack**:
```bash
# Rich text editor
npm install react-quill

# Form components
npm install @mui/material (already installed)

# Live preview
# Use existing PDF generation service
```

**Architecture**:
```
┌─────────────────────────────────────────┐
│         ProjectEditor.jsx               │
├─────────────────────────────────────────┤
│  Left Panel (40%)  │  Right Panel (60%) │
│                    │                     │
│  [Personal Info]   │   [PDF Preview]    │
│  [Rich Summary]    │                     │
│  [Experience]      │   Updates on        │
│  [Projects]        │   every change      │
│  [Skills]          │                     │
│  [Education]       │                     │
│                    │                     │
│  [Save Button]     │   [Download]        │
└────────────────────┴─────────────────────┘
```

**Key Components**:
```jsx
// Rich text for professional summary
<ReactQuill
  value={resumeJson.professional_summary}
  onChange={(value) => updateField('professional_summary', value)}
  modules={{
    toolbar: [
      ['bold', 'italic', 'underline'],
      [{ 'list': 'bullet' }]
    ]
  }}
/>

// Auto-save on change
useEffect(() => {
  const timer = setTimeout(() => {
    saveToBackend(resumeJson);
  }, 2000);
  return () => clearTimeout(timer);
}, [resumeJson]);

// Live PDF preview
useEffect(() => {
  regeneratePDF(resumeJson);
}, [resumeJson]);
```

---

## Conclusion

### Summary of Findings

1. **OnlyOffice Community Edition**: Likely what we're already using - FREE for commercial use
2. **Collabora Online**: Licensing unclear for free version in commercial apps
3. **Client-side solutions**: Good but don't provide true DOCX editing
4. **JSON Editor improvements**: Simplest and most cost-effective

### Recommended Path Forward

**Phase 1: Verify Current Setup** (5 min)
- Check if we're using OnlyOffice Community Edition

**Phase 2: If Community Edition** (MOST LIKELY)
- ✅ Keep using it - it's FREE and legal for commercial use!
- ✅ Document the setup
- ✅ Add license compliance notes
- ✅ Continue with current architecture

**Phase 3: If NOT Community Edition**
- Decide between:
  - Switch to OnlyOffice Community Edition (easiest)
  - Improve JSON editor (simplest architecture)
  - Build Collabora from source (more control)

---

## References & Resources

### Official Documentation
- OnlyOffice Community: https://github.com/ONLYOFFICE/DocumentServer
- Collabora Online: https://www.collaboraonline.com/
- Mammoth.js: https://github.com/mwilliamson/mammoth.js
- Quill: https://quilljs.com/
- CKEditor: https://ckeditor.com/

### License Texts
- AGPL-3.0: https://www.gnu.org/licenses/agpl-3.0.en.html
- MPLv2: https://www.mozilla.org/en-US/MPL/2.0/
- BSD-2-Clause: https://opensource.org/licenses/BSD-2-Clause
- MIT: https://opensource.org/licenses/MIT

### Related SkillMap Documentation
- `ARCHITECTURE_CONSOLIDATED.md` - Full system architecture
- `BACKEND_DOCUMENTATION.md` - Backend API details
- `FRONTEND_DOCUMENTATION.md` - Frontend components
- `DEPLOYMENT_INFO.md` - Google Cloud Run deployment

---

## Appendix: Conversation Summary

### Key Questions Asked
1. "Can I use Collabora for paid subscription application for free?"
2. "Is Mammoth.js good for basic editing and free for commercial use?"
3. "Which solution best matches my requirements?"

### Key Insights Discovered
1. OnlyOffice Community Edition is FREE for commercial use (AGPL-3.0)
2. Collabora CODE (free version) explicitly says "testing and home use only"
3. Mammoth.js is only a converter, not an editor
4. We likely already have a FREE solution (OnlyOffice Community)
5. Improving the JSON editor is the simplest path if we want to avoid document servers

### Decision Pending
- Verify which OnlyOffice edition is currently in use
- Choose final path based on verification results

---

**Document Created**: December 11, 2025
**Last Updated**: December 11, 2025
**Status**: Awaiting verification of current OnlyOffice edition
**Next Review**: After OnlyOffice edition verification
