import re
import os
import joblib
import numpy as np
from typing import List
from PyPDF2 import PdfReader
from flask import Flask, request, jsonify
try:
    import yaml  # optional; used if categories.yaml exists
except Exception:  # pragma: no cover
    yaml = None

app = Flask(__name__)

ALLOWED_EXTENSIONS = ['pdf']
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def _load_first_existing(paths: List[str]):
    for p in paths:
        if os.path.exists(p):
            return joblib.load(p)
    raise FileNotFoundError(f"None of the expected files exist: {paths}")

def _load_categories() -> List[str]:
    yaml_path = os.path.join(os.path.dirname(__file__), 'categories.yaml')
    pkl_path = os.path.join(os.path.dirname(__file__), 'categories.pkl')

    if yaml and os.path.exists(yaml_path):
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        if isinstance(data, dict) and 'categories' in data:
            return list(data['categories'])
        if isinstance(data, list):
            return list(data)
        raise ValueError('categories.yaml must be a list or have a top-level "categories" list')

    if os.path.exists(pkl_path):
        return joblib.load(pkl_path)

    raise FileNotFoundError('No categories.yaml or categories.pkl found')

model = _load_first_existing(["model.pkl", "dt_model.pkl"])  # support both names
vectorizer = _load_first_existing(["vectorizer.pkl"])  # required
categories = _load_categories()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    texts = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        texts.append(page_text)
    return "\n".join(texts)

def _softmax(x: np.ndarray) -> np.ndarray:
    x = x - np.max(x)
    e = np.exp(x)
    return e / np.sum(e)

def _get_scores(model, X: np.ndarray) -> np.ndarray:
    # returns a 1D array of class scores aligned to model.classes_
    if hasattr(model, 'predict_proba'):
        probs = model.predict_proba(X)[0]
        return probs
    if hasattr(model, 'decision_function'):
        df = model.decision_function(X)
        scores = df[0] if getattr(df, 'ndim', 1) > 1 else np.array([df])
        # calibrate to pseudo-probabilities
        return _softmax(np.array(scores))
    # fallback: one-hot at predicted class
    pred = model.predict(X)[0]
    classes = list(getattr(model, 'classes_', range(len(categories))))
    scores = np.zeros(len(classes), dtype=float)
    try:
        idx = classes.index(pred)
    except ValueError:
        idx = int(pred) if isinstance(pred, (int, np.integer)) else 0
    scores[idx] = 1.0
    return scores

def clean_resume(text: str) -> str:
    text = text.lower()

    # remove urls and emails
    text = re.sub(r"http\S+|www\S+|https\S+", "", text)
    text = re.sub(r"\S+@\S+", "", text)

    # remove hashtags and numbers
    text = re.sub(r"[@#]\w+|\d+", "", text)

    # remove special characters
    text = re.sub('[%s]' % re.escape(r"""!"#$%&'()*+,-./:;<=>?@[\]^_{|}"""), ' ', text)

    # remove non-printable characters
    text = re.sub(r'[^\x00-\x7f]', ' ', text)

    # remove extra whitespace
    text = re.sub(r"\s+", " ", text)

    # remove leading and trailing whitespace
    text = text.strip()

    return text


@app.route('/api/classify', methods=['POST'])
def classify_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No resume file uploaded'}), 400

    file = request.files['resume']

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    print(categories)

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)

    resume_text = read_pdf(filepath)
    clean_text = clean_resume(resume_text)
    vectorized = vectorizer.transform([clean_text])

    # compute scores and top-k
    scores = _get_scores(model, vectorized)
    # Align indices with categories length; guard for mismatch
    num_classes = min(len(scores), len(categories))
    scores = np.asarray(scores[:num_classes], dtype=float)
    top_indices = np.argsort(scores)[::-1]

    k = 3
    top_k = []
    for i in top_indices[:k]:
        top_k.append({
            'category': categories[i],
            'confidence': float(scores[i])
        })

    best = top_k[0] if top_k else {'category': None, 'confidence': 0.0}

    return jsonify({
        'category': best['category'],
        'confidence': best['confidence'],
        'top_k': top_k
    })

if __name__ == '__main__':
    app.run(debug=True)