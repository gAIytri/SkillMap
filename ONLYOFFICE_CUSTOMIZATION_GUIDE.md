# OnlyOffice Customization Guide for SkillMap

**Current File:** `backend/routers/onlyoffice.py` (lines 256-291)

This document explains all available customization options for OnlyOffice Community Edition.

---

## 🎨 Current Customizations (Already Implemented)

Your current config has these customizations enabled:

```python
"customization": {
    "autosave": True,              # ✅ Auto-saves every few seconds
    "forcesave": True,             # ✅ Force save when closing
    "compactToolbar": True,        # ✅ Compact toolbar (saves space)
    "compactHeader": True,         # ✅ Compact header
    "toolbarNoTabs": True,         # ✅ HIDES ALL TOOLBAR TABS (cleaner look)
    "toolbarHideFileName": True,   # ✅ Hide filename in toolbar
    "hideRightMenu": True,         # ✅ Hide right sidebar (plugins, comments)
    "hideRulers": True,            # ✅ Hide rulers
    "zoom": 100,                   # ✅ Default zoom level
    "feedback": False,             # ✅ Disable feedback button
    "about": False,                # ✅ Hide about section
    "chat": False,                 # ✅ Disable chat
    "comments": False,             # ✅ Disable comments
    "help": False,                 # ✅ Hide help menu
    "hideNotes": True,             # ✅ Hide notes section
    "spellcheck": True,            # ✅ Keep spellcheck enabled
    "unit": "cm",                  # ✅ Use cm for measurements
    "mobileForceView": True,       # ✅ Better mobile experience
    "uiTheme": "default-light"     # ✅ Light theme
}
```

**Status:** 🎉 You already have a GREAT setup! Very clean and minimal.

---

## 📋 ALL Available Customization Options

### 1. **Toolbar Options**

#### Current: `toolbarNoTabs: True` (ALL tabs hidden)

If you want to SHOW tabs but hide specific ones:

```python
# Option A: Hide all tabs (your current setup - RECOMMENDED)
"toolbarNoTabs": True,  # Simplest and cleanest

# Option B: Show only specific tabs
"toolbarNoTabs": False,  # First, enable tabs
"customization": {
    "compactToolbar": False,  # Show full toolbar
}

# Then in a separate config section (advanced):
# This requires JavaScript API call after editor loads
# Not recommended for your use case
```

**Available Tabs:**
- ❌ `Home` - Basic formatting (Bold, Italic, Font, etc.)
- ❌ `Insert` - Tables, images, shapes, text boxes
- ❌ `Layout` - Page layout, margins, orientation
- ❌ `References` - Table of contents, footnotes
- ❌ `Review` - Track changes, comments, compare
- ❌ `View` - Zoom, rulers, navigation
- ❌ `Plugins` - OnlyOffice plugins

**Your Setup:** ALL tabs hidden (toolbarNoTabs: True) = ✅ **BEST for resume editing**

---

### 2. **Header & Logo Options**

#### What You CAN Customize (Community Edition):

```python
"customization": {
    # Compact header (your current setup)
    "compactHeader": True,  # ✅ Makes header smaller

    # Hide filename in header (your current setup)
    "toolbarHideFileName": True,  # ✅ Cleaner look

    # Logo configuration (LIMITED in Community Edition)
    "logo": {
        "image": "",  # URL to logo image (if allowed)
        "imageEmbedded": "",  # Base64 logo (if allowed)
        "url": "https://yoursite.com",  # Click destination
    },

    # ⚠️ NOTE: Logo customization requires Developer/Enterprise Edition
    # Community Edition MUST show OnlyOffice logo
}
```

**What You CANNOT Change (Community Edition):**
- ❌ Cannot remove OnlyOffice logo
- ❌ Cannot replace with your own logo
- ❌ Cannot hide the header completely

**Requires Paid License:**
- OnlyOffice Developer Edition or Enterprise Edition

---

### 3. **UI Elements (Hide/Show)**

```python
"customization": {
    # Right Sidebar
    "hideRightMenu": True,        # ✅ You have this - Hide right menu

    # Rulers
    "hideRulers": True,           # ✅ You have this - Hide rulers

    # Notes panel
    "hideNotes": True,            # ✅ You have this - Hide notes

    # Status bar (bottom)
    "statusBar": True,            # Show status bar (default: True)

    # Left sidebar (not commonly used)
    "leftMenu": True,             # Show left menu (default: True)
}
```

---

### 4. **Features (Enable/Disable)**

```python
"customization": {
    # Collaboration Features (all disabled in your setup)
    "chat": False,                # ✅ You have this - No chat
    "comments": False,            # ✅ You have this - No comments
    "review": True,               # Enable track changes (default: True)

    # Help & Feedback
    "help": False,                # ✅ You have this - No help menu
    "feedback": False,            # ✅ You have this - No feedback
    "about": False,               # ✅ You have this - No about dialog

    # Plugins
    "plugins": True,              # Enable plugins (default: True)

    # Spell check
    "spellcheck": True,           # ✅ You have this - Keep enabled!

    # Force Save
    "forcesave": True,            # ✅ You have this - Force save on close
    "autosave": True,             # ✅ You have this - Auto-save enabled
}
```

---

### 5. **Editing Behavior**

```python
"customization": {
    # Review mode
    "reviewDisplay": "original",  # or "final", "markup"

    # Track changes
    "trackChanges": False,        # Don't track changes

    # Macros
    "macros": False,              # Disable macros (security)
    "macrosMode": "warn",         # Warn before running macros

    # Anonymous mode
    "anonymous": {
        "request": False,         # Don't request name
        "label": "Guest"          # Default anonymous name
    },
}
```

---

### 6. **Zoom & View**

```python
"customization": {
    # Default zoom level
    "zoom": 100,                  # ✅ You have this - 100%

    # Zoom options: -2, -1, 0, 1, 2, 100, 150, 200
    # -2 = Fit to Page
    # -1 = Fit to Width
    # 0 = 100%
    # 1 = Custom
    # 2 = Two Pages
}
```

---

### 7. **Mobile Behavior**

```python
"customization": {
    # Force view mode on mobile
    "mobileForceView": True,      # ✅ You have this - Better mobile UX

    # Show mobile toolbar
    "showMobileToolbar": True,    # Show toolbar on mobile
}
```

---

### 8. **Theme & Appearance**

```python
"customization": {
    # UI Theme
    "uiTheme": "default-light",   # ✅ You have this
    # Options:
    # - "default-light"   (white background)
    # - "default-dark"    (dark theme)
    # - "theme-light"     (alternative light)
    # - "theme-dark"      (alternative dark)
    # - "theme-contrast-dark"  (high contrast)

    # Units
    "unit": "cm",                 # ✅ You have this
    # Options: "cm", "pt", "inch"
}
```

---

### 9. **Advanced Options (Rarely Used)**

```python
"customization": {
    # Mentions (@ mentions in comments)
    "mentionShare": True,         # Allow mentions

    # Customer info (Enterprise only)
    "customer": {
        "name": "Your Company",   # ⚠️ Requires paid license
        "address": "",
        "mail": "",
        "www": "",
        "info": "",
        "logo": ""
    },

    # Goback (return to app button)
    "goback": {
        "url": "https://yourapp.com",
        "text": "Return to SkillMap",
        "blank": False,           # Open in same tab
        "requestClose": False
    },
}
```

---

## 🎯 Recommended Customizations for SkillMap

### Current Setup: ✅ **EXCELLENT!**

Your current configuration is already optimized for resume editing. You have:
- ✅ Clean, minimal interface (no tabs)
- ✅ All collaboration features disabled
- ✅ Compact header and toolbar
- ✅ Auto-save enabled
- ✅ Mobile-friendly

### Suggested Additions (Optional):

```python
"customization": {
    # All your current settings...

    # Add these if you want:

    # 1. Add a "Return to SkillMap" button
    "goback": {
        "url": f"{settings.FRONTEND_URL}/projects/{project_id}/edit",
        "text": "← Back to Editor",
        "blank": False
    },

    # 2. Disable macros for security
    "macros": False,
    "macrosMode": "disable",

    # 3. Use dark theme (if your app is dark)
    # "uiTheme": "default-dark",

    # 4. Change default zoom (if needed)
    # "zoom": 125,  # 125% zoom
}
```

---

## 🚫 What You CANNOT Do in Community Edition

### Cannot Remove/Change:
1. ❌ OnlyOffice logo in header
2. ❌ "ONLYOFFICE" branding
3. ❌ Customer name/logo
4. ❌ Complete white-labeling

### Requires Paid License For:
- Custom branding/logo
- Remove OnlyOffice name
- Unlimited concurrent connections (>20)
- Priority support

---

## 📊 Comparison: Your Setup vs Full Toolbar

### Your Setup (Minimal):
```
┌─────────────────────────────────────┐
│ OnlyOffice Logo  |  [Compact Tools] │ <- Small header
├─────────────────────────────────────┤
│                                     │
│         Document Content            │
│         (Full editing area)         │
│                                     │
└─────────────────────────────────────┘
```

### Full Toolbar (Default):
```
┌─────────────────────────────────────┐
│ OnlyOffice Logo  |  Filename        │ <- Large header
├─────────────────────────────────────┤
│ Home | Insert | Layout | References │ <- Tab bar
├─────────────────────────────────────┤
│ [Font] [Size] [B I U] [Colors]...  │ <- Toolbar
├─────────────────────────────────────┤
│                                     │
│         Document Content            │
│                                     │
└─────────────────────────────────────┘
```

**Your choice:** Minimal = ✅ **Better UX for focused editing**

---

## 💡 Recommendations

### For Resume Editing (Your Use Case):

**Keep your current setup!** It's already perfect because:
- ✅ Maximum screen space for document
- ✅ No distracting collaboration features
- ✅ Clean, professional look
- ✅ Fast and responsive
- ✅ Mobile-friendly

### Optional Enhancements:

1. **Add "Back to Editor" button:**
   ```python
   "goback": {
       "url": f"{settings.FRONTEND_URL}/projects/{project_id}/edit",
       "text": "← Back",
       "blank": False
   }
   ```

2. **Disable macros (security):**
   ```python
   "macros": False,
   "macrosMode": "disable"
   ```

3. **Dark theme (if your app uses dark mode):**
   ```python
   "uiTheme": "default-dark"  # or keep "default-light"
   ```

---

## 🔧 How to Test Customizations

### Method 1: Change in Code
1. Edit `backend/routers/onlyoffice.py` (lines 263-283)
2. Restart backend: `uvicorn main:app --reload`
3. Refresh browser
4. Open OnlyOffice editor

### Method 2: Add New Options
```python
# In backend/routers/onlyoffice.py, line 263+
"customization": {
    # All existing options...

    # Add new option here:
    "macros": False,  # Example: Disable macros
    "macrosMode": "disable",
}
```

---

## 📚 Official Documentation

**OnlyOffice API Docs:**
- Config Options: https://api.onlyoffice.com/editors/config/
- Customization: https://api.onlyoffice.com/editors/config/editor/customization
- Events: https://api.onlyoffice.com/editors/config/events

**Community Forum:**
- https://community.onlyoffice.com/

---

## ✅ Summary

### What You Have:
- 🟢 **Excellent minimal setup** for resume editing
- 🟢 All unnecessary features hidden
- 🟢 Clean, professional interface
- 🟢 Mobile-friendly

### What You Can Add:
- 🟡 "Back to Editor" button (optional)
- 🟡 Disable macros for security (recommended)
- 🟡 Dark theme (if needed)

### What You Cannot Change:
- 🔴 OnlyOffice logo (requires paid license)
- 🔴 Complete white-labeling (requires paid license)

**Recommendation:** Keep your current setup! It's already optimized. 🎉

---

**Last Updated:** December 15, 2025
**File Location:** `/backend/routers/onlyoffice.py` lines 263-283
