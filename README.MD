# Student Hub

Streamlit frontend for your FastAPI student API.

## Setup
Put `main.py` and `students.json` in one folder. If you have no data file yet,
create `students.json` containing `{}` (never overwrite an existing one).

    pip install -r student_hub/requirements.txt

Terminal 1 (start first, from the folder with `main.py`):

    uvicorn main:app --reload

If your file is `server.py`, use `uvicorn server:app --reload`.

Terminal 2:

    cd student_hub
    streamlit run app.py

Run it from inside `student_hub` so the theme loads.
Different backend address: set `STUDENT_HUB_API_URL` before starting Streamlit.

## Common fixes
- **Cannot reach the backend:** start uvicorn and check http://127.0.0.1:8000/docs
- **HTTP 500:** read the uvicorn terminal. Usually `students.json` is missing or broken.
- **`email-validator is not installed`:** `pip install "pydantic[email]"`
- **`uvicorn` or `streamlit` not found:** `python -m uvicorn ...` or `python -m streamlit ...`

## Backend notes (your API was not changed)
- Routes are `/just` (not `/hello`) and `/student/{id}` (not `/students/{id}`).
- Grades: 90+ A+, 81-89 A, 71-80 B+, 61-70 B, 51-60 C, otherwise F.
- `Student_update.email` has no default, so every PUT must include it.
  Fix: `email: EmailStr | None = None`.
- PUT rejects age 100 (`lt=100`), while create allows it (`le=100`).
- Invalid merged data in PUT, including explicit nulls, causes HTTP 500.
- Name length allows 100 and course allows 100 on create; this app limits both to 50.
- `/paginate` returns the page size as `total_students`, not the overall total.
- Invalid `/sort` values return 404; 400 or 422 would be more accurate.
- The JSON file has no locking, so simultaneous writes can lose data.