from sqlalchemy.orm import Session
from app.models.camera import Camera

# ========================================================
# CREATE CAMERA
# ========================================================
def create_camera_controller(
    db: Session,
    id_user: int,
    nama_camera: str,
    lokasi: str,
    rtp_url: str
):
    new_camera = Camera(
        id_user=id_user,
        nama_camera=nama_camera,
        lokasi=lokasi,
        rtp_url=rtp_url,
        status="active"
    )

    db.add(new_camera)
    db.commit()
    db.refresh(new_camera)

    return {
        "message": "Camera created",
        "data": new_camera
    }


# ========================================================
# GET ALL CAMERA
# ========================================================
def get_cameras_controller(db: Session, id_user: int):
    return db.query(Camera).filter(Camera.id_user == id_user).all()


# ========================================================
# GET CAMERA BY ID
# ========================================================
def get_camera_controller(db: Session, id_camera: int, id_user: int):
    return db.query(Camera).filter(Camera.id_camera == id_camera, Camera.id_user == id_user).first()


# ========================================================
# UPDATE CAMERA
# ========================================================
def update_camera_controller(
    db: Session,
    id_camera: int,
    id_user: int,
    nama_camera: str,
    lokasi: str,
    status: str
):
    camera = db.query(Camera).filter(Camera.id_camera == id_camera, Camera.id_user == id_user).first()

    if not camera:
        return {
            "status": "error",
            "message": "Camera not found or unauthorized"
        }

    camera.nama_camera = nama_camera
    camera.lokasi = lokasi
    camera.status = status

    db.commit()

    return {
        "message": "Camera updated"
    }


# ========================================================
# DELETE CAMERA
# ========================================================
def delete_camera_controller(db: Session, id_camera: int, id_user: int):
    camera = db.query(Camera).filter(Camera.id_camera == id_camera, Camera.id_user == id_user).first()

    if not camera:
        return {
            "status": "error",
            "message": "Camera not found or unauthorized"
        }

    db.delete(camera)
    db.commit()

    return {
        "message": "Camera deleted"
    }

