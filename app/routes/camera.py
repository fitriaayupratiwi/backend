from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

# Import database session generator
from app.database import get_db

# Import middleware/auth dependency
from app.middlewares.auth_middleware import verify_token

# FIX: Diarahkan ke camera_controller.py sesuai struktur project Anda
from app.controllers.camera_controller import (
    create_camera_controller,
    get_cameras_controller,
    get_camera_controller,
    update_camera_controller,
    delete_camera_controller
)

router = APIRouter(
    prefix="/camera",
    tags=["Camera"]
)

# ========================================================
# PYDANTIC SCHEMAS (Untuk Validasi Request Body)
# ========================================================
class CameraCreateSchema(BaseModel):
    nama_camera: str
    lokasi: str
    rtp_url: str

class CameraUpdateSchema(BaseModel):
    nama_camera: str
    lokasi: str
    status: str


# ========================================================
# ROUTES / ENDPOINTS
# ========================================================

# 1. GET ALL CAMERAS (DIFILTER BERDASARKAN USER LOGGED IN)
@router.get("", status_code=status.HTTP_200_OK)
def get_cameras(
    db: Session = Depends(get_db), 
    user: dict = Depends(verify_token)
):
    # Menggunakan id_user sesuai dengan parameter di controller
    return get_cameras_controller(db, id_user=user["user_id"])


# 2. GET CAMERA BY ID
@router.get("/{id_camera}", status_code=status.HTTP_200_OK)
def get_camera_by_id(
    id_camera: int, 
    db: Session = Depends(get_db), 
    user: dict = Depends(verify_token)
):
    camera = get_camera_controller(db, id_camera=id_camera, id_user=user["user_id"])
    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Camera not found or unauthorized"
        )
    return camera


# 3. CREATE NEW CAMERA
@router.post("", status_code=status.HTTP_201_CREATED)
def create_camera(
    payload: CameraCreateSchema, 
    db: Session = Depends(get_db), 
    user: dict = Depends(verify_token)
):
    return create_camera_controller(
        db=db,
        id_user=user["user_id"],
        nama_camera=payload.nama_camera,
        lokasi=payload.lokasi,
        rtp_url=payload.rtp_url
    )


# 4. UPDATE CAMERA
@router.put("/{id_camera}", status_code=status.HTTP_200_OK)
def update_camera(
    id_camera: int, 
    payload: CameraUpdateSchema, 
    db: Session = Depends(get_db), 
    user: dict = Depends(verify_token)
):
    result = update_camera_controller(
        db=db,
        id_camera=id_camera,
        id_user=user["user_id"],
        nama_camera=payload.nama_camera,
        lokasi=payload.lokasi,
        status=payload.status
    )
    
    if isinstance(result, dict) and result.get("status") == "error":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result.get("message"))
        
    return result


# 5. DELETE CAMERA
@router.delete("/{id_camera}", status_code=status.HTTP_200_OK)
def delete_camera(
    id_camera: int, 
    db: Session = Depends(get_db), 
    user: dict = Depends(verify_token)
):
    result = delete_camera_controller(db, id_camera=id_camera, id_user=user["user_id"])
    
    if isinstance(result, dict) and result.get("status") == "error":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result.get("message"))
        
    return result