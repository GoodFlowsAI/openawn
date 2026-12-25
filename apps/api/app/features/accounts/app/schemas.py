"""Request and response bodies for /auth."""

import uuid

from pydantic import BaseModel, Field


class EmailSignInRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    next: str = "/"  # a path in the web app to land on after signing in


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    name: str | None
