# ATS — Applicant Tracking System

A full-stack Applicant Tracking System built with FastAPI and Streamlit.

## Features
- JWT-based login for candidates and companies
- Post jobs, apply with resume upload
- PDF resume parsing and skill matching
- SQLite database with SQLAlchemy ORM

## Tech Stack
- Backend: FastAPI, SQLAlchemy, SQLite, PyMuPDF
- Frontend: Streamlit
- Auth: JWT (python-jose), passlib

## How to Run

### 1. Install dependencies
pip install -r requirements.txt

### 2. Start FastAPI
uvicorn main:app --reload

### 3. Start Streamlit (new terminal)
streamlit run ats_streamlit.py
