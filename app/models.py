from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
import re


OLD_YEAR_THRESHOLD = 1900




class Book(BaseModel):
    id: Optional[int] = Field(None, description="Internal ID")
    title: str = Field(..., min_length=1, description="Book title")
    author: str = Field(..., min_length=1, description="Author full name")
    isbn: str = Field(..., description="ISBN-10/13")
    year: int = Field(..., ge=0, le=2100, description="Publication year")
    price: float = Field(..., gt=0, description="Price in USD")
    rating: Optional[float] = Field(None, ge=0, le=5, description="Average rating")
    tags: List[str] = Field(default_factory=list, description="Unique tags")
    is_available: bool = Field(True)
    is_bestseller: bool = Field(False)
    genre: str = Field(..., min_length=1)
    stock: int = Field(1, ge=0, description="Available copies in library")
    special_price: Optional[bool] = Field(None, description="Required True if year < 1900")


# 1) Title capitalization
    @field_validator("title")
    @classmethod
    def validate_title_capitalize(cls, v: str) -> str:
        fixed = " ".join(w.capitalize() for w in v.strip().split())
        if not fixed:
            raise ValueError("El título no puede estar vacío")
        return fixed


# 2) Author not numeric only
    @field_validator("author")
    @classmethod
    def validate_author(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El autor no puede estar vacío")
        if re.fullmatch(r"\d+", v.strip()):
            raise ValueError("El autor no puede ser solo números")
        return v.strip()


# 4) Tags unique + normalized
    @field_validator("tags")
    @classmethod
    def validate_tags_unique(cls, tags: List[str]) -> List[str]:
        norm = [t.strip().lower() for t in tags if t and t.strip()]
        if len(norm) != len(set(norm)):
            raise ValueError("Los tags no pueden tener duplicados")
        return norm


# Cross-field rules
    @model_validator(mode="after")
    def cross_field_rules(self):
# 3) Bestsellers must have rating >= 4.0
        if self.is_bestseller and (self.rating is None or self.rating < 4.0):
            raise ValueError("Los libros bestseller deben tener rating >= 4.0")


# 5) Very old books require special_price flag
        if self.year < OLD_YEAR_THRESHOLD:
            if self.special_price is not True:
                raise ValueError("Los libros muy antiguos (< 1900) deben tener precio especial")


# Basic ISBN sanity (lightweight)
        if not re.fullmatch(r"[0-9\-Xx]{10,17}", self.isbn):
            raise ValueError("ISBN inválido")
        return self




# Public response model (to decouple internal fields if needed)
class BookOut(Book):
    pass




class BookCreate(BaseModel):
    title: str
    author: str
    isbn: str
    year: int
    price: float
    rating: Optional[float] = None
    tags: List[str] = []
    is_bestseller: bool = False
    genre: str
    stock: int = 1
    special_price: Optional[bool] = None




class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    year: Optional[int] = None
    price: Optional[float] = None
    rating: Optional[float] = None
    tags: Optional[List[str]] = None
    is_available: Optional[bool] = None
    is_bestseller: Optional[bool] = None
    genre: Optional[str] = None
    stock: Optional[int] = None
    special_price: Optional[bool] = None


