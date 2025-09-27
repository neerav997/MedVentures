MedAid Prototype
----------------

1) Setup (create a folder, add files):
   - app.py
   - requirements.txt
   - static/index.html

2) (Optional) Add a trained model:
   - If you have `model.joblib` and `schema.json`, drop them in the same folder.
   - If not present, the server will use a safe rule-based fallback.

3) Install dependencies:
   pip install -r requirements.txt

4) Run the server:
   uvicorn app:app --reload --port 8000

5) Open:
   http://127.0.0.1:8000/

Notes:
 - This is a prototype for demonstration and testing only.
 - Do NOT use as a substitute for real medical advice.
 - For production: add DB persistence, authentication, doctor verification, TLS, auditing, legal review.
