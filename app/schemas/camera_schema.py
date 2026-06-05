from pydantic import BaseModel


class CameraCreate(BaseModel):
    nama_camera: str
    lokasi: str
    rtp_url: str


class CameraUpdate(BaseModel):
    nama_camera: str
    lokasi: str
    status: str