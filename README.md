# 👗 Outfit Match Analyser

An AI-powered web app that analyses whether your outfit is a stylistic match. Upload a photo, get instant style feedback, a compatibility score, and an AI-generated visualisation of the improved look.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_Vision-AI-4285F4?logo=google&logoColor=white)
![Nano Banana](https://img.shields.io/badge/Nano_Banana-Image_Gen-FFD700)

## ✨ Features

- 📸 **Drag-and-drop** outfit photo upload
- 🧠 **Gemini Vision AI** analyses colour theory, patterns, and style compatibility
- 📊 **Animated match score** ring (0–100)
- 🎨 **Colour palette** detection with visual swatches
- 👕 **Clothing item detection** (top, bottom, shoes, accessories)
- 💡 **Actionable style suggestions** with colour theory rationale
- 🍌 **Nano Banana API** generates a photo-realistic visualisation of the suggested outfit
- 🔄 Fallback chain: Nano Banana → Gemini image gen → Demo placeholder
- 🌑 **Premium dark-mode UI** with glassmorphism and micro-animations

## 🚀 Quick Start

### 1. Clone

```bash
git clone https://github.com/<your-username>/outfit-analyser.git
cd outfit-analyser
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API keys

```bash
cp .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
NANO_BANANA_API_KEY=your_nano_banana_api_key_here
```

| Key | Where to get it | Cost |
|---|---|---|
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Free |
| `NANO_BANANA_API_KEY` | [nanobananaapi.ai](https://nanobananaapi.ai) | Free credits |

> **No keys?** The app runs in **Demo Mode** — full UI with realistic mock data.

### 4. Run

```bash
python3 -m uvicorn main:app --reload --port 8000
```

Open [http://localhost:8000](http://localhost:8000)

## 🗂 Project Structure

```
outfit-analyser/
├── main.py                    # FastAPI app & routes
├── services/
│   ├── outfit_analyzer.py     # Gemini Vision outfit analysis
│   └── image_generator.py    # Nano Banana / Gemini image generation
├── static/
│   ├── index.html             # Single-page app
│   ├── css/styles.css         # Premium dark-mode UI
│   └── js/app.js              # Upload, fetch, results rendering
├── .env.example               # API key template
└── requirements.txt
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves the frontend |
| `GET` | `/health` | API health + key status |
| `POST` | `/api/analyze` | Analyse outfit image → JSON results |
| `POST` | `/api/generate-image` | Text prompt → base64 outfit image |

## 🛠 Tech Stack

- **Backend**: [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/)
- **Vision AI**: [Google Gemini 1.5 Flash](https://aistudio.google.com/)
- **Image Gen**: [Nano Banana API](https://nanobananaapi.ai/) (Gemini 2.5 Flash Image)
- **Frontend**: Vanilla HTML, CSS, JavaScript

## 📄 License

MIT
