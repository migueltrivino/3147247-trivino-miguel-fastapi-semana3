class BookNotFoundError(Exception):
    def __init__(self, book_id: int):
        super().__init__(f"Book with ID {book_id} not found")
        self.book_id = book_id




class DuplicateISBNError(Exception):
    def __init__(self, isbn: str):
        super().__init__(f"Book with ISBN {isbn} already exists")
        self.isbn = isbn




class InvalidBookDataError(Exception):
    pass




class BookNotAvailableError(Exception):
    def __init__(self, book_id: int):
        super().__init__(f"Book {book_id} is not available for borrowing")
        self.book_id = book_id




class LibraryFullError(Exception):
    def __init__(self, limit: int):
        super().__init__(f"Library reached active borrowing limit ({limit})")
        self.limit = limit