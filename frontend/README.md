# IntelliNotify Frontend

React-based frontend for the IntelliNotify website monitoring system.

## Setup

1. Install dependencies:
```bash
npm install
```

2. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

## Development

Start the development server:
```bash
npm run dev
```

The app will be available at http://localhost:3000

## Building

Build for production:
```bash
npm run build
```

Preview production build:
```bash
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── components/       # Reusable UI components
│   ├── pages/            # Page components
│   ├── services/         # API service layer
│   ├── hooks/            # Custom React hooks
│   ├── types/            # TypeScript type definitions
│   ├── utils/            # Utility functions
│   ├── styles/           # Global styles
│   ├── App.tsx           # Main app component
│   └── main.tsx          # Entry point
├── public/               # Static assets
└── index.html            # HTML template
```

## Features

- Dashboard with monitoring overview
- Website management (add, edit, delete)
- Change history and diff viewer
- Notifications with filtering
- Real-time updates via WebSocket
- ML model management interface
- Configuration settings
