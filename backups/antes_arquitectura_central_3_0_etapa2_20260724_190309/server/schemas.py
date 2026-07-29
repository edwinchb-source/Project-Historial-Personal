from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class DeviceInfo(BaseModel):
    code: str = Field(min_length=8, max_length=80)
    name: str = Field(default="Equipo sin nombre", max_length=160)
    operating_system: str = Field(default="", max_length=160)
    app_version: str = Field(default="", max_length=40)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)
    device: DeviceInfo


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: dict
    device_status: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class DeviceStatusUpdate(BaseModel):
    status: str = Field(pattern="^(AUTORIZADO|BLOQUEADO|PENDIENTE)$")


class UserInfo(BaseModel):
    idUsuario: int
    usuario: str
    nombres: str
    apellidos: str
    rol: str
    permisos: List[str]
