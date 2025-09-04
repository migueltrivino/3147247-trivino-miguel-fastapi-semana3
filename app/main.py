from fastapi import FastAPI, Query
from typing import List, Optional
from app.models import Book, BookOut, BookCreate, BookUpdate
from app.exceptions import (
    BookNotFoundError,
    DuplicateISBNError,
    InvalidBookDataError,
    BookNotAvailableError,
    LibraryFullError,
)
from app.handlers import install_exception_handlers
from app.utils import ok, error, paginate
import logging
from datetime import datetime

app = FastAPI(
    title="Library Management API",
    version="1.0.0",
    description="API de gestión de biblioteca (Semana 3 - Bootcamp)",
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger("library")

install_exception_handlers(app)

# ---- In-memory store ----
BOOKS: dict[int, Book] = {}
ISBN_INDEX: dict[str, int] = {}
NEXT_ID = 1
ACTIVE_BORROWINGS: set[int] = set()
BORROW_LIMIT = 10


# ---- Helpers ----
def _add_book(book: Book) -> Book:
    global NEXT_ID
    if book.isbn in ISBN_INDEX:
        raise DuplicateISBNError(book.isbn)
    book.id = NEXT_ID
    BOOKS[NEXT_ID] = book
    ISBN_INDEX[book.isbn] = NEXT_ID
    NEXT_ID += 1
    return book


def _get_book(book_id: int) -> Book:
    book = BOOKS.get(book_id)
    if not book:
        raise BookNotFoundError(book_id)
    return book


# ---- Health ----
@app.get("/health", tags=["health"], summary="Health check")
async def health():
    return ok({"status": "ok", "time": datetime.utcnow().isoformat()})


# ---- CRUD Books ----
@app.post("/api/v1/books/", response_model=BookOut, tags=["books"], summary="Crear libro")
async def create_book(payload: BookCreate):
    try:
        book = Book(**payload.model_dump())
        created = _add_book(book)
        return created
    except ValueError as ve:
        raise InvalidBookDataError(str(ve))


@app.get("/api/v1/books/", response_model=List[BookOut], tags=["books"], summary="Listar libros")
async def list_books(
    page: int = 1,
    page_size: int = 10,
    sort_by: Optional[str] = Query(None, description="Campo de ordenamiento (title, author, year, rating, price)"),
    sort_order: Optional[str] = Query("asc", description="asc|desc"),
):
    items = [b for b in BOOKS.values()]
    if sort_by:
        if sort_by not in {"title", "author", "year", "rating", "price"}:
            return error("INVALID_SORT", "Campo de ordenamiento inválido")
        items.sort(key=lambda x: (getattr(x, sort_by) is None, getattr(x, sort_by)))
        if sort_order == "desc":
            items.reverse()
    # 🔹 Paginamos antes de devolver
    start = (page - 1) * page_size
    end = start + page_size
    return items[start:end]


@app.get("/api/v1/books/{book_id}", response_model=BookOut, tags=["books"], summary="Obtener libro")
async def get_book(book_id: int):
    """Obtener un libro por su ID"""
    book = _get_book(book_id)
    return book


@app.put("/api/v1/books/{book_id}", response_model=BookOut, tags=["books"], summary="Actualizar libro")
async def update_book(book_id: int, payload: BookUpdate):
    """Actualizar un libro existente"""
    book = _get_book(book_id)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(book, field, value)

    BOOKS[book_id] = book
    return book


@app.delete("/api/v1/books/{book_id}", response_model=dict, tags=["books"], summary="Eliminar libro")
async def delete_book(book_id: int):
    """Eliminar un libro por su ID"""
    book = _get_book(book_id)
    del BOOKS[book_id]
    ISBN_INDEX.pop(book.isbn, None)
    return ok({}, f"Book {book_id} eliminado")