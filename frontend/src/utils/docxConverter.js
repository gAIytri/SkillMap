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
