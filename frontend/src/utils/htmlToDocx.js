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
