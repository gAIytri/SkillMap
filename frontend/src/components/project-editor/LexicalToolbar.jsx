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
