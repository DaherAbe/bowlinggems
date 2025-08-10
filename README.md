
# bowlinggems v4.2 (UI polish)
Changes:
- Removed header subtitle; increased logo size
- White backgrounds; black borders for lists/tables
- Add-Ball modal wider (3-column grid), white background
- Login centered, smaller inputs, Enter key submits
- Clicking a ball opens `ball.html?id=...` with details & photos

## Run locally
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open `frontend/index.html`. Details open at `frontend/ball.html`.

API unchanged; S3-ready remains.
