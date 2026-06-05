from pydantic import BaseModel, EmailStr

class RegisterSchema(BaseModel):
    nama: str
    email: EmailStr
    password: str
    
class LoginSchema(BaseModel):
    email: EmailStr
    password: str

class GoogleLoginSchema(BaseModel):
    nama: str
    email: EmailStr
