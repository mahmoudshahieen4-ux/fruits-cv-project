# Fruits CV Frontend

React + TypeScript + Vite + Tailwind CSS frontend for the Fruits CV classification project.

## Setup

```bash
npm install
```

## Development

```bash
npm run dev
```

Runs on http://localhost:5173

## Build

```bash
npm run build
```

Output in `dist/`

## Environment Variables

Create `.env` file:

```
VITE_API_URL=http://localhost:8000
```

## Features

- **Live Classifier** - Upload fruit images and get real-time predictions
- **EDA Section** - View dataset statistics and visualizations
- **Models Comparison** - Compare performance of all 4 transfer learning models

## Tech Stack

- React 18
- TypeScript
- Vite 8
- Tailwind CSS 4
- Lucide React (icons)

## Project Structure

```
src/
├── api.ts                    # Centralized API client
├── App.tsx                   # Main app with tabs
├── components/
│   ├── LiveClassifier.tsx    # Prediction UI
│   ├── EDASection.tsx        # Dataset visualization
│   └── ModelsComparison.tsx  # Model comparison
└── index.css                 # Tailwind imports
```

## Development Notes

- Uses Tailwind CSS v4 (new @import syntax)
- TypeScript strict mode enabled
- API calls centralized in `src/api.ts`
- Dark mode by default
