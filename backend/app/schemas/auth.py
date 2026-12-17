from pydantic import BaseModel, ConfigDict, Field


class GoogleAuthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(min_length=1, max_length=8192)


class UserResponse(BaseModel):
    id: str
    email: str
    name: str | None = None
    picture: str | None = None
