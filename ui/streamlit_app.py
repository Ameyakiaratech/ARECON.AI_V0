"""Streamlit MVP front end. Talks only to the public API.

  uv run streamlit run ui/streamlit_app.py
Set API_BASE_URL (default http://localhost:8000) to point at a different API.
"""

import os

import httpx
import pandas as pd
import streamlit as st

API = os.getenv("API_BASE_URL", "http://localhost:8000") + "/api/v1"
st.set_page_config(page_title="Arecon Tender Analysis", layout="wide")


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {st.session_state['token']}"}


def _call(method: str, path: str, **kwargs: object) -> httpx.Response:
    with httpx.Client(timeout=60) as client:
        return client.request(method, f"{API}{path}", headers=_headers(), **kwargs)  # type: ignore[arg-type]


def _error(response: httpx.Response) -> None:
    try:
        message = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = response.text
    st.error(f"{response.status_code}: {message}")


def login_view() -> None:
    st.title("Arecon Tender Analysis")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            with httpx.Client(timeout=30) as client:
                response = client.post(f"{API}/auth/login", data={"username": username, "password": password})
            if response.status_code == 200:
                st.session_state["token"] = response.json()["access_token"]
                st.session_state["role"] = _role_from_token(st.session_state["token"])
                st.rerun()
            _error(response)


def _role_from_token(token: str) -> str:
    import base64
    import json

    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(payload))["role"]


def upload_view() -> None:
    st.subheader("Upload tender documents")
    files = st.file_uploader("PDF, DOCX or XLSX", type=["pdf", "docx", "xlsx"], accept_multiple_files=True)
    name = st.text_input("Tender name (optional)")
    if st.button("Analyse", disabled=not files):
        payload = [("files", (f.name, f.getvalue())) for f in files or []]
        response = _call("POST", "/tenders", files=payload, data={"name": name} if name else None)
        if response.status_code == 202:
            st.success(f"Queued tender {response.json()['id']}")
        else:
            _error(response)


def tenders_view() -> None:
    st.subheader("Tenders")
    response = _call("GET", "/tenders")
    if response.status_code != 200:
        _error(response)
        return
    tenders = response.json()
    if not tenders:
        st.info("No tenders yet.")
        return
    frame = pd.DataFrame(
        [
            {
                "id": t["id"],
                "name": t["name"],
                "status": t["status"],
                "progress": t["progress_message"],
            }
            for t in tenders
        ]
    )
    st.dataframe(frame, use_container_width=True, hide_index=True)


def review_view() -> None:
    st.subheader("Review (Gate 4)")
    tender_id = st.text_input("Tender ID")
    if not tender_id:
        return
    answers_response = _call("GET", f"/tenders/{tender_id}/answers")
    if answers_response.status_code != 200:
        _error(answers_response)
        return
    answers = answers_response.json()
    frame = pd.DataFrame(
        [
            {
                "question_id": a["question_id"],
                "question": a["question"],
                "status": a["status"],
                "value": a["value"],
                "flagged": a["flagged"],
                "reviewed": a["reviewed_at"] is not None,
                "excluded": a["excluded"],
                "flag_reason": a["flag_reason"],
            }
            for a in answers
        ]
    )
    st.dataframe(frame, use_container_width=True, hide_index=True)

    with st.form("correction"):
        question_id = st.selectbox("Question", [a["question_id"] for a in answers] or [""])
        value = st.text_input("Corrected value (leave blank to only confirm or exclude)")
        quote_chunk = st.text_input("Chunk ID of the source")
        page = st.number_input("Page", min_value=1, value=1)
        quote = st.text_area("Exact quote from the source (min 8 characters)")
        excluded = st.checkbox("Exclude this question from the report")
        confirmed = st.checkbox("Mark as reviewed")
        if st.form_submit_button("Save review"):
            body: dict[str, object] = {"excluded": excluded, "confirmed": confirmed}
            if value:
                body["value"] = value
                body["citations"] = [{"chunk_id": quote_chunk, "page": int(page), "quote": quote}]
            response = _call("PATCH", f"/tenders/{tender_id}/answers/{question_id}", json=body)
            if response.status_code == 200:
                st.success("Saved")
            else:
                _error(response)

    col_approve, col_report = st.columns(2)
    if col_approve.button("Approve report"):
        response = _call("POST", f"/tenders/{tender_id}/approve")
        st.success("Approved") if response.status_code == 200 else _error(response)
    report_format = col_report.selectbox("Format", ["pdf", "docx"])
    if col_report.button("Generate report"):
        response = _call("POST", f"/tenders/{tender_id}/report", params={"format": report_format})
        if response.status_code == 200:
            st.download_button("Download", response.content, file_name=f"report.{report_format}")
        else:
            _error(response)


def main() -> None:
    if "token" not in st.session_state:
        login_view()
        return
    with st.sidebar:
        st.write(f"Role: **{st.session_state['role']}**")
        if st.button("Sign out"):
            st.session_state.clear()
            st.rerun()
    role = st.session_state["role"]
    tabs = []
    if role in ("analyst", "admin"):
        tabs.append(("Upload", upload_view))
    tabs.append(("Tenders", tenders_view))
    if role in ("reviewer", "admin"):
        tabs.append(("Review", review_view))
    for tab, (_, view) in zip(st.tabs([t[0] for t in tabs]), tabs, strict=True):
        with tab:
            view()


main()
