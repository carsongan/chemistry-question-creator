# USNCO Chemistry Question Creator

A FastAPI web app that generates competition-quality multiple-choice questions
for the US National Chemistry Olympiad (USNCO) using the Claude AI API.

## Features
- 10 USNCO topic units with ~247 granular learning objectives
- Two difficulty levels: Local (sectional) and National
- Visual questions: titration curves, PES spectra, energy diagrams, kinetics plots, and more
- Student practice view and teacher answer-key view
- PDF export (student and answer-key versions)
- Shareable links per question set
- Upload 2015–2026 USNCO sample exams as reference material

## Stack
- Backend: FastAPI + SQLite
- AI: Claude claude-haiku-4-5-20251001 (Anthropic API)
- PDF: ReportLab
- Frontend: Jinja2 templates

## Setup
1. Clone the repo
2. Create a `.env` file with your Anthropic API key:
   ```
   ANTHROPIC_API_KEY=your_key_here
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Run the app:
   ```
   uvicorn main:app --port 8001
   ```
5. Open http://localhost:8001

## Usage
1. Select topic units and difficulty on the home page
2. Set number of questions (1–30) and toggle visuals
3. Generate — questions open in a student practice view
4. Use the teacher link to see answers and explanations
5. Export to PDF or share via link
