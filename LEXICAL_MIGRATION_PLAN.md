# Lexical Editor Migration Plan
## Replacing OnlyOffice with Free, Controlled DOCX Editing

**Date:** December 15, 2025
**Branch:** version3 (testing branch)
**Estimated Time:** 3 days
**Cost:** $0 (all MIT licensed libraries)

---

## 📋 **OVERVIEW**

### **Current Situation:**
- OnlyOffice Community Edition (9.2.0-98)
- Cannot hide toolbar tabs (File, Insert, Draw, Layout, References, Collaboration, Protection, View, Plugins, AI)
- CORS blocks CSS injection
- Users can access features we don't want them to use

### **Target Solution:**
- Lexical editor (Meta/Facebook - MIT license)
- Full control over UI and features
- DOCX conversion pipeline (transparent to users)
- 100% free for commercial use
- **Calibri font enforced** - Font size adjustable (11pt-18pt)

### **User Experience:**
```
Before: User sees document with ALL tabs → can use AI, tables, images, etc.
After:  User sees document with ONLY text editing → bold, italic, bullets, headers, font size
       Font locked to Calibri only (professional resume standard)
```

---

## 🏗️ **ARCHITECTURE**

### **Current Flow (OnlyOffice):**
```
┌─────────────┐
│   Frontend  │
│   (React)   │ ──────┐
└─────────────┘       │
                      ▼
              ┌──────────────┐
              │  OnlyOffice  │ (Docker :8080)
              │   Server     │
              └──────────────┘
                      │
                      ▼
              ┌──────────────┐
              │   Backend    │
              │  (FastAPI)   │
              └──────────────┘
                      │
                      ▼
              ┌──────────────┐
              │  Database    │
              │ (PostgreSQL) │
              └──────────────┘
```

### **New Flow (Lexical):**
```
┌─────────────────────────────────────┐
│   Frontend (React)                  │
│                                     │
│  ┌──────────────────────────────┐  │
│  │  Lexical Editor Component    │  │
│  │  • mammoth.js (DOCX→HTML)    │  │
│  │  • Lexical (HTML editor)     │  │
│  │  • docx lib (HTML→DOCX)      │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
                  │
                  ▼
          ┌──────────────┐
          │   Backend    │
          │  (FastAPI)   │
          └──────────────┘
                  │
                  ▼
          ┌──────────────┐
          │  Database    │
          │ (PostgreSQL) │
          └──────────────┘

❌ No Docker needed!
✅ All processing client-side
✅ Smaller infrastructure
```

---

## 📦 **LIBRARIES TO INSTALL**

All MIT licensed - 100% free for commercial use:

```json
{
  "dependencies": {
    "lexical": "^0.20.1",                    // Meta's text editor framework
    "@lexical/react": "^0.20.1",             // React bindings for Lexical
    "@lexical/rich-text": "^0.20.1",         // Rich text plugin
    "@lexical/list": "^0.20.1",              // Bullet/numbered lists
    "@lexical/history": "^0.20.1",           // Undo/redo
    "@lexical/link": "^0.20.1",              // Links (optional)
    "@lexical/headings": "^0.20.1",          // H1, H2, H3
    "@lexical/selection": "^0.20.1",         // Font size control
    "mammoth": "^1.11.0",                    // DOCX → HTML converter
    "docx": "^9.5.1",                        // HTML → DOCX generator
    "html-to-docx": "^1.8.0"                 // Alternative HTML → DOCX
  }
}
```

**Total bundle size:** ~200KB (vs OnlyOffice Docker: 2GB+)

---

## 🗂️ **FILES TO CHANGE**

### **Files to DELETE:**
```
❌ docker-compose.yml
❌ backend/routers/onlyoffice.py
❌ frontend/src/components/project-editor/OnlyOfficeEditor.jsx
❌ frontend/src/styles/onlyoffice-overrides.css
```

### **Files to CREATE:**
```
✅ frontend/src/components/project-editor/LexicalEditor.jsx
✅ frontend/src/utils/docxConverter.js
✅ frontend/src/utils/htmlToDocx.js
✅ backend/routers/document_editor.py (simplified)
```

### **Files to MODIFY:**
```
📝 frontend/package.json (add libraries)
📝 frontend/src/pages/ProjectTailor.jsx (use LexicalEditor)
📝 backend/main.py (remove onlyoffice router)
📝 frontend/src/services/projectService.js (remove OnlyOffice methods)
```

---

## 🔧 **STEP-BY-STEP IMPLEMENTATION**

### **PHASE 1: CLEANUP (30 minutes)**

#### **Step 1.1: Stop and Remove OnlyOffice Docker**
```bash
cd /Users/sidharthraj/Gaiytri\ projects/SkillMap

# Stop OnlyOffice container
docker stop skillmap-onlyoffice

# Remove container
docker rm skillmap-onlyoffice

# Remove docker-compose.yml
rm docker-compose.yml
```

#### **Step 1.2: Remove Backend OnlyOffice Routes**
```python
# backend/main.py
# Remove this line:
# from routers import onlyoffice
# app.include_router(onlyoffice.router)

# Delete file:
# rm backend/routers/onlyoffice.py
```

#### **Step 1.3: Remove Frontend OnlyOffice Component**
```bash
cd frontend
rm src/components/project-editor/OnlyOfficeEditor.jsx
rm src/styles/onlyoffice-overrides.css

# Remove from package.json:
npm uninstall @onlyoffice/document-editor-react
```

---

### **PHASE 2: INSTALL LEXICAL (15 minutes)**

#### **Step 2.1: Install NPM Packages**
```bash
cd frontend

npm install lexical @lexical/react @lexical/rich-text @lexical/list \
            @lexical/history @lexical/link @lexical/headings @lexical/selection \
            mammoth docx html-to-docx
```

#### **Step 2.2: Verify Installation**
```bash
npm list lexical
# Should show: lexical@0.20.1
```

---

### **PHASE 3: BUILD DOCX CONVERSION PIPELINE (2-3 hours)**

#### **Step 3.1: Create DOCX → HTML Converter**

**File:** `frontend/src/utils/docxConverter.js`

```javascript
import mammoth from 'mammoth';

/**
 * Convert DOCX file to HTML
 * Uses mammoth.js to extract clean HTML from DOCX
 */
export const docxToHtml = async (docxFile) => {
  try {
    // If docxFile is a Blob/File
    if (docxFile instanceof Blob) {
      const arrayBuffer = await docxFile.arrayBuffer();
      const result = await mammoth.convertToHtml({ arrayBuffer });
      return result.value; // HTML string
    }

    // If docxFile is already ArrayBuffer
    const result = await mammoth.convertToHtml({ arrayBuffer: docxFile });
    return result.value;
  } catch (error) {
    console.error('DOCX to HTML conversion error:', error);
    throw new Error('Failed to convert DOCX to HTML');
  }
};

/**
 * Fetch DOCX from URL and convert to HTML
 */
export const fetchDocxAndConvertToHtml = async (url) => {
  try {
    const response = await fetch(url);
    const arrayBuffer = await response.arrayBuffer();
    return await docxToHtml(arrayBuffer);
  } catch (error) {
    console.error('Fetch and convert error:', error);
    throw new Error('Failed to fetch and convert DOCX');
  }
};
```

#### **Step 3.2: Create HTML → DOCX Converter**

**File:** `frontend/src/utils/htmlToDocx.js`

```javascript
import { Document, Packer, Paragraph, TextRun, HeadingLevel } from 'docx';

/**
 * Convert HTML to DOCX
 * Simplified converter that handles basic formatting
 * ENFORCES CALIBRI FONT - preserves font sizes
 */
export const htmlToDocx = async (htmlContent) => {
  try {
    // Parse HTML
    const parser = new DOMParser();
    const doc = parser.parseFromString(htmlContent, 'text/html');

    // Convert to DOCX paragraphs
    const paragraphs = [];

    // Process each element
    const elements = doc.body.children;
    for (let element of elements) {
      const paragraph = convertElementToParagraph(element);
      if (paragraph) paragraphs.push(paragraph);
    }

    // Create DOCX document with Calibri as default font
    const document = new Document({
      styles: {
        default: {
          document: {
            run: {
              font: 'Calibri',  // FORCE Calibri for all text
              size: 22,         // 11pt default (size is in half-points)
            }
          }
        }
      },
      sections: [{
        properties: {},
        children: paragraphs
      }]
    });

    // Generate blob
    const blob = await Packer.toBlob(document);
    return blob;
  } catch (error) {
    console.error('HTML to DOCX conversion error:', error);
    throw new Error('Failed to convert HTML to DOCX');
  }
};

/**
 * Convert HTML element to DOCX Paragraph
 * Preserves font sizes while enforcing Calibri font family
 */
const convertElementToParagraph = (element) => {
  const tagName = element.tagName.toLowerCase();
  const text = element.textContent || '';

  // Extract font size from element style (if present)
  const getFontSizeInHalfPts = (el) => {
    const style = el.getAttribute('style') || '';
    const fontSizeMatch = style.match(/font-size:\s*(\d+)pt/);
    if (fontSizeMatch) {
      return parseInt(fontSizeMatch[1]) * 2; // Convert pt to half-points
    }
    return 22; // Default 11pt = 22 half-points
  };

  // Handle headings
  if (tagName === 'h1') {
    return new Paragraph({
      text: text,
      heading: HeadingLevel.HEADING_1,
      spacing: { before: 240, after: 120 },
      style: {
        font: 'Calibri',
      }
    });
  }

  if (tagName === 'h2') {
    return new Paragraph({
      text: text,
      heading: HeadingLevel.HEADING_2,
      spacing: { before: 240, after: 120 },
      style: {
        font: 'Calibri',
      }
    });
  }

  if (tagName === 'h3') {
    return new Paragraph({
      text: text,
      heading: HeadingLevel.HEADING_3,
      spacing: { before: 200, after: 100 },
      style: {
        font: 'Calibri',
      }
    });
  }

  // Handle lists
  if (tagName === 'li') {
    const fontSize = getFontSizeInHalfPts(element);
    return new Paragraph({
      text: text,
      bullet: { level: 0 },
      spacing: { before: 100, after: 100 },
      style: {
        font: 'Calibri',
        size: fontSize,
      }
    });
  }

  // Handle paragraphs
  if (tagName === 'p') {
    const textRuns = [];
    const paragraphFontSize = getFontSizeInHalfPts(element);

    // Parse inline formatting
    for (let child of element.childNodes) {
      const childFontSize = child.nodeType === Node.ELEMENT_NODE
        ? getFontSizeInHalfPts(child)
        : paragraphFontSize;

      if (child.nodeType === Node.TEXT_NODE) {
        textRuns.push(new TextRun({
          text: child.textContent,
          font: 'Calibri',
          size: paragraphFontSize,
        }));
      } else if (child.tagName === 'STRONG' || child.tagName === 'B') {
        textRuns.push(new TextRun({
          text: child.textContent,
          bold: true,
          font: 'Calibri',
          size: childFontSize,
        }));
      } else if (child.tagName === 'EM' || child.tagName === 'I') {
        textRuns.push(new TextRun({
          text: child.textContent,
          italics: true,
          font: 'Calibri',
          size: childFontSize,
        }));
      } else if (child.tagName === 'U') {
        textRuns.push(new TextRun({
          text: child.textContent,
          underline: {},
          font: 'Calibri',
          size: childFontSize,
        }));
      } else {
        textRuns.push(new TextRun({
          text: child.textContent,
          font: 'Calibri',
          size: childFontSize,
        }));
      }
    }

    return new Paragraph({
      children: textRuns,
      spacing: { before: 100, after: 100 }
    });
  }

  // Default paragraph
  return new Paragraph({
    text: text,
    style: {
      font: 'Calibri',
    }
  });
};

/**
 * Download DOCX file
 */
export const downloadDocx = (blob, filename = 'document.docx') => {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};
```

---

### **PHASE 4: CREATE LEXICAL EDITOR COMPONENT (3-4 hours)**

#### **Step 4.1: Create LexicalEditor Component**

**File:** `frontend/src/components/project-editor/LexicalEditor.jsx`

```javascript
import React, { useState, useEffect } from 'react';
import { Box, CircularProgress, Alert, Button, Typography } from '@mui/material';
import { LexicalComposer } from '@lexical/react/LexicalComposer';
import { RichTextPlugin } from '@lexical/react/LexicalRichTextPlugin';
import { ContentEditable } from '@lexical/react/LexicalContentEditable';
import { HistoryPlugin } from '@lexical/react/LexicalHistoryPlugin';
import { ListPlugin } from '@lexical/react/LexicalListPlugin';
import { OnChangePlugin } from '@lexical/react/LexicalOnChangePlugin';
import LexicalErrorBoundary from '@lexical/react/LexicalErrorBoundary';
import { HeadingNode } from '@lexical/rich-text';
import { ListNode, ListItemNode } from '@lexical/list';
import { $generateHtmlFromNodes } from '@lexical/html';
import { useLexicalComposerContext } from '@lexical/react/LexicalComposerContext';

import { docxToHtml, fetchDocxAndConvertToHtml } from '../../utils/docxConverter';
import { htmlToDocx, downloadDocx } from '../../utils/htmlToDocx';
import projectService from '../../services/projectService';
import ToolbarPlugin from './LexicalToolbar';

/**
 * Lexical Editor Component
 * Replaces OnlyOffice with lightweight, controlled DOCX editing
 */
const LexicalEditor = ({ projectId, documentType = 'resume' }) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [initialHtml, setInitialHtml] = useState('');
  const [currentHtml, setCurrentHtml] = useState('');

  useEffect(() => {
    loadDocument();
  }, [projectId, documentType]);

  const loadDocument = async () => {
    try {
      setLoading(true);
      setError(null);

      // Get project data
      const project = await projectService.getProject(projectId);

      if (documentType === 'resume' && project.original_docx) {
        // Convert DOCX to HTML
        const docxBlob = await fetch(`/api/projects/${projectId}/docx`).then(r => r.blob());
        const html = await docxToHtml(docxBlob);
        setInitialHtml(html);
      } else {
        // No document yet - start with empty
        setInitialHtml('<p>Start editing your resume here...</p>');
      }

      setLoading(false);
    } catch (err) {
      console.error('Failed to load document:', err);
      setError(err.message || 'Failed to load document');
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);

      // Convert current HTML to DOCX
      const docxBlob = await htmlToDocx(currentHtml);

      // Upload to backend
      const formData = new FormData();
      formData.append('file', docxBlob, `${documentType}.docx`);
      formData.append('document_type', documentType);

      await fetch(`/api/projects/${projectId}/upload-docx`, {
        method: 'POST',
        body: formData,
      });

      alert('Document saved successfully!');
    } catch (err) {
      console.error('Save error:', err);
      alert('Failed to save document');
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async () => {
    try {
      const docxBlob = await htmlToDocx(currentHtml);
      downloadDocx(docxBlob, `resume_${projectId}.docx`);
    } catch (err) {
      console.error('Download error:', err);
      alert('Failed to download document');
    }
  };

  const editorConfig = {
    namespace: 'SkillMapEditor',
    theme: {
      paragraph: 'editor-paragraph',
      heading: {
        h1: 'editor-heading-h1',
        h2: 'editor-heading-h2',
        h3: 'editor-heading-h3',
      },
      list: {
        ul: 'editor-list-ul',
        ol: 'editor-list-ol',
        listitem: 'editor-listitem',
      },
      text: {
        bold: 'editor-text-bold',
        italic: 'editor-text-italic',
        underline: 'editor-text-underline',
      },
    },
    nodes: [HeadingNode, ListNode, ListItemNode],
    onError: (error) => {
      console.error('Lexical error:', error);
    },
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">{error}</Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Save/Download Buttons */}
      <Box sx={{ p: 2, borderBottom: '1px solid #e0e0e0', display: 'flex', gap: 2 }}>
        <Button
          variant="contained"
          onClick={handleSave}
          disabled={saving}
        >
          {saving ? 'Saving...' : 'Save'}
        </Button>
        <Button
          variant="outlined"
          onClick={handleDownload}
        >
          Download DOCX
        </Button>
      </Box>

      {/* Lexical Editor */}
      <Box sx={{ flex: 1, overflow: 'auto', p: 3, bgcolor: '#fff' }}>
        <LexicalComposer initialConfig={editorConfig}>
          <div className="editor-container">
            <ToolbarPlugin />
            <div className="editor-inner">
              <RichTextPlugin
                contentEditable={<ContentEditable className="editor-input" />}
                placeholder={<div className="editor-placeholder">Start typing...</div>}
                ErrorBoundary={LexicalErrorBoundary}
              />
              <HistoryPlugin />
              <ListPlugin />
              <OnChangePlugin onChange={(editorState) => {
                editorState.read(() => {
                  const html = $generateHtmlFromNodes();
                  setCurrentHtml(html);
                });
              }} />
              <InitialContentPlugin html={initialHtml} />
            </div>
          </div>
        </LexicalComposer>
      </Box>
    </Box>
  );
};

// Plugin to set initial content
function InitialContentPlugin({ html }) {
  const [editor] = useLexicalComposerContext();

  useEffect(() => {
    if (html) {
      editor.update(() => {
        const parser = new DOMParser();
        const dom = parser.parseFromString(html, 'text/html');
        const nodes = $generateNodesFromDOM(editor, dom);
        $getRoot().clear();
        $getRoot().append(...nodes);
      });
    }
  }, [html, editor]);

  return null;
}

export default LexicalEditor;
```

---

### **PHASE 5: CREATE SIMPLE TOOLBAR WITH FONT SIZE CONTROL (1 hour)**

**File:** `frontend/src/components/project-editor/LexicalToolbar.jsx`

```javascript
import React, { useState, useCallback, useEffect } from 'react';
import { Box, IconButton, Divider, Select, MenuItem, Typography } from '@mui/material';
import {
  FormatBold,
  FormatItalic,
  FormatUnderlined,
  FormatListBulleted,
  FormatListNumbered,
  Undo,
  Redo,
} from '@mui/icons-material';
import { useLexicalComposerContext } from '@lexical/react/LexicalComposerContext';
import {
  FORMAT_TEXT_COMMAND,
  UNDO_COMMAND,
  REDO_COMMAND,
  SELECTION_CHANGE_COMMAND,
  $getSelection,
  $isRangeSelection,
} from 'lexical';
import { INSERT_UNORDERED_LIST_COMMAND, INSERT_ORDERED_LIST_COMMAND } from '@lexical/list';
import { $patchStyleText } from '@lexical/selection';

/**
 * Simple Toolbar - Essential formatting + Font Size Control
 * Font Family: LOCKED to Calibri only
 * Font Size: User can change (11pt - 18pt)
 */
const ToolbarPlugin = () => {
  const [editor] = useLexicalComposerContext();
  const [fontSize, setFontSize] = useState('11pt');

  // Available font sizes
  const fontSizes = ['11pt', '12pt', '14pt', '16pt', '18pt'];

  // Handle font size change
  const handleFontSizeChange = useCallback((newSize) => {
    editor.update(() => {
      const selection = $getSelection();
      if ($isRangeSelection(selection)) {
        $patchStyleText(selection, {
          'font-size': newSize,
        });
      }
    });
    setFontSize(newSize);
  }, [editor]);

  // Update current font size based on selection
  useEffect(() => {
    return editor.registerCommand(
      SELECTION_CHANGE_COMMAND,
      () => {
        const selection = $getSelection();
        if ($isRangeSelection(selection)) {
          const node = selection.anchor.getNode();
          const element = editor.getElementByKey(node.getKey());
          if (element) {
            const computedStyle = window.getComputedStyle(element);
            const currentSize = computedStyle.fontSize;
            // Convert px to pt (1pt = 1.333px approximately)
            const sizeInPt = Math.round(parseFloat(currentSize) * 0.75);
            setFontSize(`${sizeInPt}pt`);
          }
        }
        return false;
      },
      1
    );
  }, [editor]);

  return (
    <Box
      sx={{
        display: 'flex',
        gap: 1,
        p: 1,
        borderBottom: '1px solid #e0e0e0',
        bgcolor: '#f5f5f5',
        alignItems: 'center',
      }}
    >
      {/* Font Size Selector */}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Typography variant="caption" sx={{ color: '#666', fontWeight: 600 }}>
          Size:
        </Typography>
        <Select
          value={fontSize}
          onChange={(e) => handleFontSizeChange(e.target.value)}
          size="small"
          sx={{
            minWidth: '80px',
            height: '32px',
            fontSize: '14px',
            '& .MuiSelect-select': {
              py: 0.5,
            }
          }}
        >
          {fontSizes.map((size) => (
            <MenuItem key={size} value={size}>
              {size}
            </MenuItem>
          ))}
        </Select>
      </Box>

      <Divider orientation="vertical" flexItem />

      {/* Text Formatting */}
      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(FORMAT_TEXT_COMMAND, 'bold')}
        title="Bold"
      >
        <FormatBold />
      </IconButton>

      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(FORMAT_TEXT_COMMAND, 'italic')}
        title="Italic"
      >
        <FormatItalic />
      </IconButton>

      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(FORMAT_TEXT_COMMAND, 'underline')}
        title="Underline"
      >
        <FormatUnderlined />
      </IconButton>

      <Divider orientation="vertical" flexItem />

      {/* Lists */}
      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(INSERT_UNORDERED_LIST_COMMAND)}
        title="Bullet List"
      >
        <FormatListBulleted />
      </IconButton>

      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(INSERT_ORDERED_LIST_COMMAND)}
        title="Numbered List"
      >
        <FormatListNumbered />
      </IconButton>

      <Divider orientation="vertical" flexItem />

      {/* History */}
      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(UNDO_COMMAND)}
        title="Undo"
      >
        <Undo />
      </IconButton>

      <IconButton
        size="small"
        onClick={() => editor.dispatchCommand(REDO_COMMAND)}
        title="Redo"
      >
        <Redo />
      </IconButton>
    </Box>
  );
};

export default ToolbarPlugin;
```

---

### **PHASE 6: UPDATE BACKEND (30 minutes)**

**File:** `backend/routers/document_editor.py` (NEW)

```python
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from config.database import get_db
from middleware.auth_middleware import get_current_verified_user
from models.user import User
from repositories.factory import RepositoryFactory
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects", tags=["Document Editor"])

@router.post("/{project_id}/upload-docx")
async def upload_docx(
    project_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Upload edited DOCX from Lexical editor
    """
    project_repo = RepositoryFactory.get_project_repository(db)
    project = await project_repo.get_by_id(project_id)

    if not project or project.user_id != user.id:
        raise HTTPException(status_code=404, detail="Project not found")

    # Read DOCX bytes
    docx_bytes = await file.read()

    # Save to database
    await project_repo.update(project_id, {
        "original_docx": docx_bytes
    })

    logger.info(f"✅ Saved DOCX for project {project_id} ({len(docx_bytes)} bytes)")

    return {"success": True, "message": "Document saved successfully"}
```

**Update:** `backend/main.py`

```python
# Remove OnlyOffice router
# from routers import onlyoffice
# app.include_router(onlyoffice.router)

# Add new document editor router
from routers import document_editor
app.include_router(document_editor.router)
```

---

### **PHASE 7: UPDATE FRONTEND INTEGRATION (30 minutes)**

**File:** `frontend/src/pages/ProjectTailor.jsx`

Replace OnlyOfficeEditor with LexicalEditor:

```javascript
// Remove:
// import OnlyOfficeEditor from '../components/project-editor/OnlyOfficeEditor';

// Add:
import LexicalEditor from '../components/project-editor/LexicalEditor';

// In JSX, replace:
// <OnlyOfficeEditor projectId={projectId} documentType={documentType} />

// With:
<LexicalEditor projectId={projectId} documentType={documentType} />
```

---

### **PHASE 8: ADD STYLES WITH CALIBRI FONT ENFORCEMENT (15 minutes)**

**File:** `frontend/src/styles/lexical-editor.css`

```css
/* Lexical Editor Styles */
/* FONT POLICY: Calibri ONLY - Font size variable (11pt-18pt) */

.editor-container {
  background: #fff;
  border-radius: 4px;
  max-width: 800px;
  margin: 0 auto;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.editor-inner {
  background: #fff;
  position: relative;
}

.editor-input {
  min-height: 600px;
  resize: none;
  position: relative;
  tab-size: 1;
  outline: 0;
  padding: 40px;
  caret-color: rgb(5, 5, 5);
  line-height: 1.6;

  /* FORCE CALIBRI FONT - No other font families allowed */
  font-family: 'Calibri', 'Calibri Light', Arial, sans-serif !important;

  /* Default font size - user can change via toolbar */
  font-size: 11pt;
}

/* Force Calibri on all child elements */
.editor-input * {
  font-family: inherit !important;
}

.editor-placeholder {
  color: #999;
  overflow: hidden;
  position: absolute;
  text-overflow: ellipsis;
  top: 40px;
  left: 40px;
  font-size: 15px;
  user-select: none;
  display: inline-block;
  pointer-events: none;
  font-family: 'Calibri', 'Calibri Light', Arial, sans-serif;
}

/* Headings - Calibri enforced, sizes can vary */
.editor-heading-h1 {
  font-size: 24px;
  font-weight: 700;
  margin: 24px 0 12px 0;
  color: #000;
  font-family: inherit !important;
}

.editor-heading-h2 {
  font-size: 20px;
  font-weight: 700;
  margin: 20px 0 10px 0;
  color: #000;
  font-family: inherit !important;
}

.editor-heading-h3 {
  font-size: 16px;
  font-weight: 700;
  margin: 16px 0 8px 0;
  color: #000;
  font-family: inherit !important;
}

/* Paragraph */
.editor-paragraph {
  margin: 8px 0;
  position: relative;
  font-family: inherit !important;
}

/* Text formatting */
.editor-text-bold {
  font-weight: bold;
  font-family: inherit !important;
}

.editor-text-italic {
  font-style: italic;
  font-family: inherit !important;
}

.editor-text-underline {
  text-decoration: underline;
  font-family: inherit !important;
}

/* Lists */
.editor-list-ul,
.editor-list-ol {
  padding: 0;
  margin: 8px 0 8px 20px;
  font-family: inherit !important;
}

.editor-listitem {
  margin: 4px 0;
  font-family: inherit !important;
}
```

Import in your main app or component:

```javascript
import '../styles/lexical-editor.css';
```

---

## ✅ **TESTING PLAN**

### **Test 1: Load Existing DOCX**
```
1. Select a project that already has a DOCX
2. Open editor
3. Verify content displays correctly
4. Check formatting (bold, italic, bullets) preserved
```

### **Test 2: Edit Content**
```
1. Add new text
2. Apply bold/italic
3. Create bullet list
4. Save
5. Reload page
6. Verify changes persisted
```

### **Test 3: Download DOCX**
```
1. Click "Download DOCX"
2. Open in Microsoft Word
3. Verify formatting correct
4. Check all content present
```

### **Test 4: New Project (No DOCX)**
```
1. Create new project
2. Open editor
3. Start typing
4. Save
5. Verify DOCX created
```

---

## 🔄 **ROLLBACK PLAN**

If something goes wrong, you can rollback:

### **Step 1: Restore OnlyOffice**
```bash
# Restore docker-compose.yml
git checkout docker-compose.yml

# Start OnlyOffice
docker-compose up -d

# Restore backend route
git checkout backend/routers/onlyoffice.py backend/main.py

# Restore frontend
git checkout frontend/src/components/project-editor/OnlyOfficeEditor.jsx
git checkout frontend/package.json
npm install
```

### **Step 2: Clean Up**
```bash
# Remove Lexical code
rm frontend/src/components/project-editor/LexicalEditor.jsx
rm frontend/src/components/project-editor/LexicalToolbar.jsx
rm frontend/src/utils/docxConverter.js
rm frontend/src/utils/htmlToDocx.js
rm backend/routers/document_editor.py
```

**Total rollback time:** 5 minutes

---

## 📊 **COMPARISON: BEFORE vs AFTER**

| Aspect | OnlyOffice | Lexical |
|--------|-----------|---------|
| **Cost** | $0 (Community) | $0 (MIT) |
| **Docker Required** | ✅ Yes (2GB+) | ❌ No |
| **Tab Control** | ❌ Cannot hide | ✅ Full control |
| **Features Shown** | ❌ All tabs visible | ✅ Only what we want |
| **AI Tab** | ❌ Visible (can disable plugin) | ✅ Doesn't exist |
| **User Control** | ❌ Can access many features | ✅ Only bold, italic, bullets, font size |
| **Font Control** | ❌ User can change any font | ✅ Calibri only (professional standard) |
| **Font Size** | ✅ Adjustable | ✅ Adjustable (11pt-18pt) |
| **DOCX Editing** | ✅ Native | ⚠️ Via conversion |
| **Bundle Size** | 2GB+ Docker image | 200KB JS |
| **Infrastructure** | Complex (Docker + Backend) | Simple (Frontend only) |
| **License** | AGPL-3.0 (with logo) | MIT (fully free) |

---

## 🎯 **TIMELINE**

### **Day 1: Setup & Cleanup (4 hours)**
- ✅ Remove OnlyOffice (30 min)
- ✅ Install Lexical libraries (15 min)
- ✅ Build DOCX conversion pipeline (2-3 hours)
- ✅ Test conversions with sample files (30 min)

### **Day 2: Build Editor (4 hours)**
- ✅ Create LexicalEditor component (2 hours)
- ✅ Create toolbar (1 hour)
- ✅ Add styles (30 min)
- ✅ Update backend routes (30 min)

### **Day 3: Integration & Testing (4 hours)**
- ✅ Integrate with ProjectTailor page (30 min)
- ✅ Test with real resumes (1 hour)
- ✅ Fix bugs (1 hour)
- ✅ Polish UI (1 hour)
- ✅ Documentation (30 min)

**Total: 12 hours = 1.5 days** (conservatively 3 days with buffer)

---

## 🚀 **NEXT STEPS**

Ready to start? Here's what we'll do:

1. **I'll create a new branch:** `lexical-migration`
2. **Phase 1:** Remove OnlyOffice (I'll do this first)
3. **Phase 2-4:** Build Lexical editor step by step
4. **Phase 5:** Test thoroughly
5. **Phase 6:** Merge to version3 when working

---

## ❓ **QUESTIONS?**

Before we start:
- ✅ Do you want to proceed with this plan?
- ✅ Any concerns or changes needed?
- ✅ Should I start with Phase 1 (cleanup)?

Let me know and I'll begin immediately! 🚀
