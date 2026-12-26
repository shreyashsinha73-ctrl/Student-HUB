# Student Hub

A full-stack Student Management System built with **FastAPI**, **MySQL (SQLAlchemy)**, and **Streamlit**, secured with **bcrypt** password hashing and **JWT** bearer token authentication.

## Features

- **Authentication & Security:**
  - User registration (`POST /register`) with bcrypt password hashing.
  - OAuth2 password flow login (`POST /login`) returning a signed JWT access token.
  - Protected student CRUD and query endpoints enforced via `OAuth2PasswordBearer`.
  - Session-gated Streamlit frontend with automatic `Authorization: Bearer <token>` header injection and auto-logout on `401` expiry.
- **Student Management:**
  - Create, read, update, and delete student records stored in MySQL.
  - Server-side filtering by course, sorting by marks/age/name, and pagination.
- **Analytics & Dashboard:**
  - Summary metrics (total students, average/highest/lowest marks, course count, average age).
  - Interactive Plotly charts for course distribution, marks histogram, grade breakdown, average marks by course, and top 5 performers.

## Tech Stack

- **Backend:** FastAPI, Uvicorn, Pydantic, SQLAlchemy, PyMySQL
- **Database:** MySQL
- **Auth:** `passlib` / `bcrypt`, `python-jose` (JWT), `python-dotenv`
- **Frontend:** Streamlit, Pandas, Plotly, Requests

## Project Structure

```text
Student-HUB/
├── api_client.py      # Centralized HTTP client & JWT header injection for Streamlit
├── app.py             # Streamlit frontend UI (Login/Register gate, Dashboard, CRUD)
├── auth.py            # Password hashing, verification, JWT creation & decoding
├── database.py        # SQLAlchemy engine, SessionLocal, and get_db dependency
├── main.py            # FastAPI app, auth routes, and protected student endpoints
├── models.py          # SQLAlchemy ORM models (User, Student)
├── schemas.py         # Pydantic request/response schemas
├── .env.examples      # Sample environment variables
├── requirements.txt   # Python dependencies
└── README.MD