import asyncio
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from ingestion.uploader import save_upload
from db.mongo import upsert_project, find_duplicate
from api.models import IngestRequest
from api.state import jobs
from api.services.ingestion_service import _new_job, _ingest_task, _ingest_url_task, _guess_type

router = APIRouter()

@router.post("/upload")
async def upload_file(
    project_id: str = Form(...),
    user_id: str = Form(...),
    file: UploadFile = File(...),
):
    file_bytes = await file.read()
    filename = file.filename or "upload"

    saved_path, sha256 = save_upload(project_id, filename, file_bytes)
    upsert_project(project_id, user_id)

    existing = find_duplicate(project_id, sha256)
    if existing:
        return {"status": "duplicate", "message": f"'{filename}' already ingested.", "file": existing}

    job = _new_job(project_id, filename)
    asyncio.create_task(_ingest_task(job, project_id, user_id, saved_path, filename, sha256, _guess_type(filename)))

    return {"status": "queued", "job_id": job.job_id, "filename": filename, "project_id": project_id}

@router.post("/ingest")
async def ingest(req: IngestRequest):
    upsert_project(req.project_id, req.user_id)
    job_ids = []

    for source in req.sources:
        filename = source.split("/")[-1] or source
        job = _new_job(req.project_id, filename)
        asyncio.create_task(_ingest_url_task(job, req.project_id, req.user_id, source))
        job_ids.append(job.job_id)

    return {"status": "queued", "job_ids": job_ids, "project_id": req.project_id}

@router.get("/job/{job_id}")
async def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/jobs")
async def list_jobs():
    sorted_jobs = sorted(jobs.values(), key=lambda j: j.started_at, reverse=True)
    return {"jobs": [j.model_dump() for j in sorted_jobs[:50]]}
