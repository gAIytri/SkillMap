import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import '@fontsource/poppins';

// TEMPORARILY DISABLED for debugging duplicate API calls
// React.StrictMode causes double-mounting in development which can trigger duplicate API calls
ReactDOM.createRoot(document.getElementById('root')).render(
  // <React.StrictMode>
    <App />
  // </React.StrictMode>
);