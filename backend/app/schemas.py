from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        if v.isdigit() or v.isalpha():
            raise ValueError("Password must mix letters and numbers or symbols.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = None
    document_ids: list[int] | None = Field(default=None, max_length=50)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Question cannot be empty.")
        return v.strip()


class RenameIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
