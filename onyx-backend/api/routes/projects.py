
from fastapi import APIRouter, HTTPException
from api.models import CreateProjectRequest
from ingestion.uploader import delete_upload
from ingestion.storage.mongo_vector_store import delete_chunks, delete_namespace
from db.mongo import (
    upsert_project,
    list_projects,
    delete_project as db_delete_project,
    list_project_files,
    get_file,
    delete_file_record,
)

router = APIRouter()

@router.get("/projects")
async def get_projects():
    return {"projects": list_projects()}

@router.post("/project/{project_id}")
async def create_project_route(project_id: str, req: CreateProjectRequest):
    upsert_project(project_id, req.user_id)
    return {"status": "created", "project_id": project_id}

@router.get("/project/{project_id}/files")
async def get_project_files(project_id: str):
    return {"project_id": project_id, "files": list_project_files(project_id)}

@router.delete("/project/{project_id}/file/{file_id}")
async def delete_file(project_id: str, file_id: str):
    file_doc = get_file(file_id)
    if not file_doc:
        raise HTTPException(status_code=404, detail="File not found")
    if file_doc["project_id"] != project_id:
        raise HTTPException(status_code=403, detail="File does not belong to this project")

    chunk_ids = file_doc.get("chunk_ids", [])
    if chunk_ids:
        try:
            delete_chunks(chunk_ids, project_id)
        except Exception as e:
            print(f"WARNING: MongoDB chunk delete failed: {e}")

    source_path = file_doc.get("source_path", "")
    if source_path:
        delete_upload(source_path)

    delete_file_record(file_id)
    return {"status": "deleted", "file_id": file_id, "filename": file_doc.get("filename")}

@router.delete("/project/{project_id}")
async def delete_project_route(project_id: str):
    try:
        delete_namespace(project_id)
    except Exception as e:
        print(f"WARNING: ChromaDB namespace delete failed: {e}")

    files = list_project_files(project_id)
    for f in files:
        if f.get("source_path"):
            delete_upload(f["source_path"])

    deleted = db_delete_project(project_id)
    return {"status": "deleted", "project_id": project_id, "files_deleted": deleted}
