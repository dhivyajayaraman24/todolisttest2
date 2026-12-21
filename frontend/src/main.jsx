import * as React from 'react';
import { createRoot } from 'react-dom/client';

import App from './App.jsx';

const params = new URLSearchParams(window.location.search);
const initialReason = params.get('signin') || '';

createRoot(document.getElementById('root')).render(
  React.createElement(
    React.StrictMode,
    null,
    React.createElement(App, { initialReason }),
  ),
);
