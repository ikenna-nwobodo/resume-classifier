# Resume Classifier

A simple end-to-end application that classifies PDF résumés into predefined categories. It consists of:

- Frontend: React + TypeScript (Vite) single-page app for uploading a `.pdf`.
- Backend: Flask API that extracts text from the first page of the PDF, cleans it, vectorizes it, and uses a trained scikit-learn model to predict the category.

The project is intended as a lightweight prototype for HR/workforce teams to triage incoming résumés by role/discipline.

## Features

- Upload a `.pdf` résumé and receive an immediate predicted category
- Basic text cleaning and preprocessing
- Pre-trained model artifacts loaded at runtime (`dt_model.pkl`, `vectorizer.pkl`, `categories.pkl`)

## Project Structure

```
backend/
  api.py                # Flask API exposing POST /api/classify
  dt_model.pkl          # Trained scikit-learn model (Decision Tree)
  vectorizer.pkl        # Text vectorizer (e.g., TF‑IDF)
  categories.pkl        # Mapping from class index -> category label
  uploads/              # Temporary storage for uploaded PDFs
src/
  App.tsx               # UI to select and upload a PDF to the backend
  main.tsx, index.css   # Vite/React bootstrap
index.html, vite.config.ts, package.json
```

## How It Works (Methodology)

1. Upload: The frontend sends the selected `.pdf` as `multipart/form-data` to `POST /api/classify`.
2. Extraction: The backend saves the file to `backend/uploads/` and uses `PyPDF2` to extract text from the first page.
3. Cleaning: Text is normalized: URLs/emails removed, numbers/hashtags stripped, special/non‑ASCII chars removed, and whitespace collapsed.
4. Vectorization: The cleaned text is transformed with the persisted `vectorizer.pkl` (e.g., TF‑IDF).
5. Prediction: The vector is passed to the loaded scikit‑learn model (`dt_model.pkl`). The predicted class index is mapped to a human‑readable label via `categories.pkl`.
6. Response: The API returns JSON like `{ "category": "Software Engineer" }` which is displayed in the UI.

## Business Use Cases and Value

- Candidate triage: Auto‑route résumés to the right recruiter or hiring team by role/discipline.
- Volume handling: Quickly group large applicant pools before deeper review.
- SLA improvements: Faster acknowledgment and prioritization for in‑demand roles.
- Analytics: Aggregate category counts to spot talent pipeline trends.

## Limitations (Important)

- Only first page is extracted: Mult‑page résumés may lose signal.
- PDF variability: Poorly formatted or image‑based PDFs may yield weak or no text.
- Simple model: A Decision Tree + bag‑of‑words/TF‑IDF baseline; not a state‑of‑the‑art NLP model.
- Narrow categories: Predictions are constrained to labels contained in `categories.pkl`.
- No PII redaction: Emails/URLs are stripped in text, but files are stored in `uploads/` temporarily.
- Security: No auth/rate limiting/virus scanning. Do not expose publicly without hardening.

## Getting Started

Prerequisites:

- Node.js 18+ and npm
- Python 3.10+ (virtual environment recommended)

Model artifacts:

- The repo includes `backend/dt_model.pkl`, `backend/vectorizer.pkl`, and `backend/categories.pkl`. If retraining, replace these files with your new artifacts (same filenames expected by the API).

### 1) Run the Backend (Flask)

From `backend/` in PowerShell or your shell of choice:

```bash
cd backend
python -m venv venv
venv\Scripts\Activate.ps1   # On PowerShell (Windows)
# source venv/bin/activate   # On macOS/Linux

pip install --upgrade pip
pip install flask joblib scikit-learn PyPDF2 python-dotenv

# Start the API (development)
python api.py
```

The API will run on `http://127.0.0.1:5000` by default.

Endpoint:

- POST `/api/classify` (multipart/form-data)
  - field `resume`: the `.pdf` file
  - response: `{ "category": string }` or `{ "error": string }`

### 2) Run the Frontend (Vite + React)

From the project root:

```bash
npm install
npm run dev
```

The app typically runs on `http://localhost:5173`.

### 3) Connect Frontend to Backend

For local development, either:

- Use a Vite proxy in `vite.config.ts` so requests to `/api` forward to `http://127.0.0.1:5000`, or
- Change the frontend fetch URL in `src/App.tsx` to the Flask origin (e.g., `http://127.0.0.1:5000/api/classify`).

This repo’s frontend calls `"/api/classify"`, so a dev proxy is recommended.

## API Details

Request:

```http
POST /api/classify
Content-Type: multipart/form-data

resume: <PDF file>
```

Response (200):

```json
{ "category": "Some Category" }
```

Response (4xx):

```json
{ "error": "Invalid file type" }
```

## Retraining (Optional)

If you have a labeled dataset of résumés:

1. Train a text classifier (e.g., TF‑IDF + Logistic Regression or Linear SVM).
2. Persist artifacts with `joblib.dump`: `vectorizer.pkl`, `model.pkl` (named `dt_model.pkl` here), and `categories.pkl` (list of labels by class index).
3. Replace the files in `backend/` with your new artifacts (keep the same filenames or update `api.py`).

## Roadmap / Improvements

- Extract text from all pages; add OCR for scanned PDFs
- Replace baseline model with modern embeddings or LLM‑based classifier
- Confidence scores and top‑k labels
- Category management (CRUD) and admin UI
- Auth, rate limiting, audit logs, and secure storage (no local `uploads/`)
- Batch ingestion and external ATS integrations

## License

Proprietary or internal use by default. Add your preferred license here if you intend to open‑source.

