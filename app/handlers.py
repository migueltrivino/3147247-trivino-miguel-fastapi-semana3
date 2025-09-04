from fastapi import FastAPI
from fastapi.responses import JSONResponse
from .exceptions import (
BookNotFoundError,
DuplicateISBNError,
InvalidBookDataError,
BookNotAvailableError,
LibraryFullError,
)
from .utils import error
import logging


logger = logging.getLogger("library")




def install_exception_handlers(app: FastAPI):
    @app.exception_handler(BookNotFoundError)
    async def not_found_handler(_, exc: BookNotFoundError):
        logger.warning("Book not found: %s", exc.book_id)
        return JSONResponse(status_code=404, content=error("BOOK_NOT_FOUND", str(exc)))


    @app.exception_handler(DuplicateISBNError)
    async def dup_isbn_handler(_, exc: DuplicateISBNError):
        logger.info("Duplicate ISBN: %s", exc.isbn)
        return JSONResponse(status_code=409, content=error("DUPLICATE_ISBN", str(exc)))


    @app.exception_handler(InvalidBookDataError)
    async def invalid_data_handler(_, exc: InvalidBookDataError):
        logger.info("Invalid book data: %s", str(exc))
        return JSONResponse(status_code=400, content=error("INVALID_BOOK_DATA", str(exc)))


    @app.exception_handler(BookNotAvailableError)
    async def not_available_handler(_, exc: BookNotAvailableError):
        logger.info("Book not available: %s", exc.book_id)
        return JSONResponse(status_code=400, content=error("BOOK_NOT_AVAILABLE", str(exc)))


    @app.exception_handler(LibraryFullError)
    async def library_full_handler(_, exc: LibraryFullError):
        logger.error("Borrowing limit reached: %s", exc.limit)
        return JSONResponse(status_code=429, content=error("LIBRARY_FULL", str(exc)))