import asyncio
import time
import uuid

from api.state import jobs, MAX_JOBS
from api.models import JobStatus
from db.mongo import register_file, create_notification

def _new_job(project_id: str, filename: str) -> JobStatus:
    job_id = str(uuid.uuid4())[:8]
    job = JobStatus(
        job_id=job_id,
        project_id=project_id,
        filename=filename,
        status="queued",
        started_at=time.time(),
    )
    jobs[job_id] = job
    if len(jobs) > MAX_JOBS:
        oldest = sorted(jobs.keys(), key=lambda k: jobs[k].started_at)[0]
        jobs.pop(oldest, None)
    return job

def _guess_type(source: str) -> str:
    s = source.lower()
    if s.endswith(".pdf"): return "pdf"
    if s.endswith(".docx"): return "docx"
    if s.endswith(".txt"): return "text"
    if s.endswith(".md"): return "markdown"
    if "github.com" in s: return "github"
    if s.startswith("http"): return "url"
    return "file"

def _fire_notification(project_id: str, user_id: str, notif_type: str, message: str, metadata: dict):
    """
    Fire a MongoDB notification, silently swallowing any errors so it never
    affects the job's success/failure status.
    """
    try:
        create_notification(
            project_id=project_id,
            user_id=user_id,
            type=notif_type,
            message=message,
            metadata=metadata,
        )
        print(f"INFO: Notification fired — type={notif_type} project={project_id} user={user_id}")
    except Exception as notify_err:
        print(f"WARNING: Failed to write notification: {notify_err}")

async def _ingest_task(
    job: JobStatus,
    project_id: str, user_id: str,
    source: str, filename: str, sha256: str, source_type: str,
):
    job.status = "processing"
    ingestion_error: str | None = None
    count = 0

    try:
        from ingestion.pipeline import run_ingestion
        count, chunk_ids = await asyncio.to_thread(run_ingestion, source, project_id, user_id)
        register_file(project_id, filename, source, source_type, sha256, chunk_ids)
        job.chunks = count
        job.status = "complete"
    except Exception as e:
        ingestion_error = str(e)
        job.status = "error"
        job.error  = ingestion_error
        print(f"ERROR: Job {job.job_id} failed: {e}")
    finally:
        job.finished_at = time.time()
    if ingestion_error:
        _fire_notification(
            project_id, user_id,
            "ingestion_failed",
            ingestion_error,
            {"filename": filename, "job_id": job.job_id, "source": source},
        )
    else:
        _fire_notification(
            project_id, user_id,
            "ingestion_complete",
            f"'{filename}' ingested successfully — {count} chunks indexed.",
            {"filename": filename, "chunks": count, "job_id": job.job_id},
        )

async def _ingest_url_task(job: JobStatus, project_id: str, user_id: str, source: str):
    job.status = "processing"
    ingestion_error: str | None = None
    count = 0
    filename = source.split("/")[-1] or source

    try:
        from ingestion.pipeline import run_ingestion
        count, chunk_ids = await asyncio.to_thread(run_ingestion, source, project_id, user_id)
        filename = source.split("/")[-1] or source
        register_file(project_id, filename, source, _guess_type(source), "", chunk_ids)
        job.chunks = count
        job.status = "complete"
    except Exception as e:
        ingestion_error = str(e)
        job.status = "error"
        job.error  = ingestion_error
        print(f"ERROR: Job {job.job_id} failed: {e}")
    finally:
        job.finished_at = time.time()
    if ingestion_error:
        _fire_notification(
            project_id, user_id,
            "ingestion_failed",
            ingestion_error,
            {"source": source, "job_id": job.job_id, "filename": filename},
        )
    else:
        _fire_notification(
            project_id, user_id,
            "ingestion_complete",
            f"'{filename}' ingested successfully — {count} chunks indexed.",
            {"filename": filename, "chunks": count, "job_id": job.job_id, "source": source},
        )
