"""All communication with the FastAPI backend."""
import os
import time

import requests
import streamlit as st

BASE_URL = os.getenv("STUDENT_HUB_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 8


class APIError(Exception):
    """A readable error from the backend or the connection."""


def _readable(detail):
    """Turn FastAPI's `detail` (string or 422 list) into one message."""
    if isinstance(detail, list):
        return "; ".join(
            f"{e.get('loc', ['input'])[-1]}: {e.get('msg', 'invalid')}" for e in detail
        )
    return str(detail)


def request(method, path, auth=True, **kwargs):
    """Send a request and return parsed JSON, or raise APIError."""
    headers = dict(kwargs.pop("headers", None) or {})
    if auth:
        token = st.session_state.get("access_token")
        if token:
            headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.request(
            method, BASE_URL + path, timeout=TIMEOUT, headers=headers, **kwargs
        )
    except requests.ConnectionError:
        raise APIError(f"Cannot reach the backend at {BASE_URL}. Is uvicorn running?")
    except requests.Timeout:
        raise APIError("The backend took too long to respond.")
    except requests.RequestException as exc:
        raise APIError(f"Request failed: {exc}")

    try:
        body = response.json()
    except ValueError:
        body = None

    if not response.ok:
        if isinstance(body, dict) and "detail" in body:
            raise APIError(f"{response.status_code}: {_readable(body['detail'])}")
        hint = " Check the uvicorn terminal for details." if response.status_code >= 500 else ""
        raise APIError(f"The backend returned HTTP {response.status_code}.{hint}")
    if body is None:
        raise APIError("The backend returned an invalid JSON response.")
    return body


def register_user(username, email, password):
    return request(
        "POST",
        "/register",
        auth=False,
        json={"username": username, "email": email, "password": password},
    )


def login_user(username, password):
    # OAuth2PasswordRequestForm expects form-encoded data (`data=`), not `json=`
    return request(
        "POST",
        "/login",
        auth=False,
        data={"username": username, "password": password},
    )


def get_students():
    return request("GET", "/student")


def get_student(student_id):
    return request("GET", f"/student/{student_id}")


def filter_students(course):
    return request("GET", "/filter", params={"course": course})


def sort_students(sort_by, order):
    return request("GET", "/sort", params={"sort_by": sort_by, "order": order})


def paginate_students(page, limit):
    return request("GET", "/paginate", params={"page": page, "limit": limit})


def create_student(payload):
    return request("POST", "/create", json=payload)


def update_student(student_id, payload):
    return request("PUT", f"/update/{student_id}", json=payload)


def delete_student(student_id):
    return request("DELETE", f"/delete/{student_id}")


def ping(path):
    """Return (online, latency in ms, message) for a GET endpoint."""
    start = time.perf_counter()
    try:
        request("GET", path, auth=False)
        online, message = True, "OK"
    except APIError as exc:
        online, message = False, str(exc)
    return online, round((time.perf_counter() - start) * 1000), message