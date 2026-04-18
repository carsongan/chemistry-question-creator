from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile, File
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from usnco_units import DIFFICULTIES, UNITS
from database import create_set, delete_set, get_all_sets, get_set, get_set_by_code, init_db, insert_question
from generator import generate_questions
from pdf_export import build_pdf
from sample_loader import list_samples

SAMPLES_DIR = Path("samples")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    Path("exports").mkdir(exist_ok=True)
    Path("static/generated").mkdir(parents=True, exist_ok=True)
    (SAMPLES_DIR / "local").mkdir(parents=True, exist_ok=True)
    (SAMPLES_DIR / "national").mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Chemistry Question Creator", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ── Home ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "units": UNITS,
        "difficulties": DIFFICULTIES,
    })


# ── Generate ─────────────────────────────────────────────────────────────────

@app.post("/generate")
async def generate(
    request: Request,
    title: str = Form(...),
    units: list[str] = Form(...),
    difficulty: str = Form(...),
    num_q: int = Form(...),
    visuals: str = Form(default=""),
):
    if not units:
        raise HTTPException(400, "Select at least one unit.")
    if num_q < 1 or num_q > 30:
        raise HTTPException(400, "Number of questions must be between 1 and 30.")

    q_type = "mc"
    questions = generate_questions(units, difficulty, num_q, visuals=(visuals == "on"))
    set_id = create_set(title, units, difficulty, q_type, num_q)
    for i, q in enumerate(questions, start=1):
        q["type"] = "mc"
        insert_question(set_id, i, q)

    return RedirectResponse(url=f"/set/{set_id}/practice", status_code=303)


# ── Practice (student view) ───────────────────────────────────────────────────

@app.api_route("/set/{set_id}/practice", methods=["GET", "POST"], response_class=HTMLResponse)
async def practice(request: Request, set_id: int):
    qs = get_set(set_id)
    if not qs:
        raise HTTPException(404, "Question set not found.")
    return templates.TemplateResponse("practice.html", {
        "request": request, "qs": qs, "units": UNITS
    })


# ── Teacher view (with answers) ───────────────────────────────────────────────

@app.get("/set/{set_id}/teacher", response_class=HTMLResponse)
async def teacher(request: Request, set_id: int):
    qs = get_set(set_id)
    if not qs:
        raise HTTPException(404, "Question set not found.")
    return templates.TemplateResponse("teacher.html", {
        "request": request, "qs": qs, "units": UNITS
    })


# ── PDF Export ────────────────────────────────────────────────────────────────

@app.get("/set/{set_id}/pdf")
async def export_pdf(set_id: int, answers: bool = False):
    qs = get_set(set_id)
    if not qs:
        raise HTTPException(404, "Question set not found.")
    filepath = build_pdf(qs, include_answers=answers)
    return FileResponse(
        path=str(filepath),
        media_type="application/pdf",
        filename=filepath.name,
    )


# ── Saved Sets ────────────────────────────────────────────────────────────────

@app.get("/sets", response_class=HTMLResponse)
async def sets_page(request: Request):
    all_sets = get_all_sets()
    return templates.TemplateResponse("sets.html", {
        "request": request, "sets": all_sets, "units": UNITS
    })


@app.post("/set/{set_id}/delete")
async def delete(set_id: int):
    delete_set(set_id)
    return RedirectResponse(url="/sets", status_code=303)


# ── Sample Exams ─────────────────────────────────────────────────────────────

@app.get("/samples", response_class=HTMLResponse)
async def samples_page(request: Request, message: str = "", message_type: str = "success"):
    return templates.TemplateResponse("samples.html", {
        "request": request,
        "samples_local": list_samples("local"),
        "samples_national": list_samples("national"),
        "message": message,
        "message_type": message_type,
    })


@app.post("/upload-sample")
async def upload_sample(file: UploadFile = File(...), difficulty: str = Form("local")):
    if difficulty not in {"local", "national"}:
        return RedirectResponse(url="/samples?message=Invalid+difficulty&message_type=danger", status_code=303)
    if not file.filename:
        return RedirectResponse(url="/samples?message=No+file+selected&message_type=danger", status_code=303)
    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        return RedirectResponse(url="/samples?message=Only+PDF+and+TXT+files+are+accepted&message_type=danger", status_code=303)
    dest = SAMPLES_DIR / difficulty / Path(file.filename).name
    dest.write_bytes(await file.read())
    return RedirectResponse(url=f"/samples?message={file.filename}+uploaded&message_type=success", status_code=303)


@app.post("/delete-sample/{difficulty}/{filename}")
async def delete_sample(difficulty: str, filename: str):
    if difficulty not in {"local", "national"}:
        return RedirectResponse(url="/samples?message=Invalid+difficulty&message_type=danger", status_code=303)
    target = SAMPLES_DIR / difficulty / filename
    if target.exists() and target.parent == SAMPLES_DIR / difficulty:
        target.unlink()
    return RedirectResponse(url="/samples?message=File+deleted&message_type=success", status_code=303)


# ── Share link ────────────────────────────────────────────────────────────────

@app.get("/s/{code}", response_class=HTMLResponse)
async def shared(request: Request, code: str):
    qs = get_set_by_code(code)
    if not qs:
        raise HTTPException(404, "Shared set not found.")
    return templates.TemplateResponse("practice.html", {
        "request": request, "qs": qs, "units": UNITS
    })
