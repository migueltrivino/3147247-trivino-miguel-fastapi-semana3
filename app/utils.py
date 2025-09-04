from datetime import datetime
from typing import Any, Dict, List, Optional


SUCCESS = {"success": True}
FAILURE = {"success": False}




def now_iso() -> str:
    return datetime.utcnow().isoformat()




def ok(data: Any = None, message: str = "Operation completed successfully") -> Dict[str, Any]:
    return {
    **SUCCESS,
    "data": data,
    "message": message,
    "timestamp": now_iso(),
    }




def error(error_code: str, message: str, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {
    **FAILURE,
    "error_code": error_code,
    "message": message,
    "details": details or {},
    "timestamp": now_iso(),
    }




def paginate(items: List[Any], page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": items[start:end],
        "total": len(items),
        "page": page,
        "page_size": page_size,
        "pages": (len(items) + page_size - 1) // page_size,
}