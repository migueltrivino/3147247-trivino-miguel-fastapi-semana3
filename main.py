from fastapi import FastAPI, HTTPException, Query, Path, status, Depends
from fastapi.responses import JSONResponse
from typing import Optional, List
from fastapi import Body
from datetime import datetime
import logging
from models.product_models import (
    ProductCreate, ProductUpdate, ProductResponse,
    ProductList, CategoryEnum, ErrorResponse, Order, UserRegistration
)
from data.products_data import (
    get_all_products, get_product_by_id, create_product,
    update_product, delete_product, filter_products
)

app = FastAPI(
    title="API de Inventario - Semana 3",
    description="API REST completa para manejo de productos",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

@app.get("/", summary="Endpoint de bienvenida")
async def root():
    """Endpoint básico de bienvenida"""
    return {
        "message": "API de Inventario - Semana 3",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.post(
    "/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nuevo producto",
    description="Crea un nuevo producto en el inventario"
)
async def create_new_product(product: ProductCreate):
    try:
        # Validar que no existe producto con el mismo nombre
        existing_products = get_all_products()
        for existing in existing_products:
            if existing["name"].lower() == product.name.lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe un producto con el nombre '{product.name}'"
                )

        # Crear producto
        product_data = product.dict()
        new_product = create_product(product_data)

        return ProductResponse(**new_product)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear producto: {str(e)}"
        )

@app.get(
    "/products",
    response_model=ProductList,
    summary="Obtener lista de productos",
    description="Obtiene una lista paginada de productos con filtros opcionales"
)
async def get_products(
    # Filtros opcionales
    category: Optional[CategoryEnum] = Query(None, description="Filtrar por categoría"),
    in_stock: Optional[bool] = Query(None, description="Filtrar por disponibilidad"),
    min_price: Optional[float] = Query(None, ge=0, description="Precio mínimo"),
    max_price: Optional[float] = Query(None, ge=0, description="Precio máximo"),

    # Paginación
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=100, description="Productos por página"),

    # Búsqueda
    search: Optional[str] = Query(None, min_length=1, description="Buscar en nombre y descripción")
):
    try:
        # Obtener productos filtrados
        products = filter_products(
            category=category.value if category else None,
            in_stock=in_stock,
            min_price=min_price,
            max_price=max_price
        )

        # Búsqueda por texto
        if search:
            search_lower = search.lower()
            products = [
                p for p in products
                if search_lower in p["name"].lower() or
                   (p["description"] and search_lower in p["description"].lower())
            ]

        # Calcular paginación
        total = len(products)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_products = products[start_index:end_index]

        return ProductList(
            products=paginated_products,
            total=total,
            page=page,
            page_size=page_size
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )
    
@app.put(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Actualizar producto completo",
    description="Actualiza completamente un producto existente"
)
async def update_existing_product(
    product_id: int = Path(..., gt=0, description="ID del producto a actualizar"),
    product: ProductUpdate = Body(...)
):
    try:
        # Verificar que el producto existe
        existing_product = get_product_by_id(product_id)
        if not existing_product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Producto con ID {product_id} no encontrado"
            )

        # Validar que no hay conflicto de nombres (excepto consigo mismo)
        all_products = get_all_products()
        for existing in all_products:
            if (existing["id"] != product_id and
                existing["name"].lower() == product.name.lower()):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Ya existe otro producto con el nombre '{product.name}'"
                )

        # Actualizar producto
        product_data = product.dict()
        updated_product = update_product(product_id, product_data)

        return ProductResponse(**updated_product)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al actualizar producto: {str(e)}"
        )
    
@app.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar producto",
    description="Elimina un producto del inventario",
    responses={
        204: {"description": "Producto eliminado exitosamente"},
        404: {"description": "Producto no encontrado"}
    }
)
async def delete_existing_product(
    product_id: int = Path(..., gt=0, description="ID del producto a eliminar")
):
    # Verificar que el producto existe
    existing_product = get_product_by_id(product_id)
    if not existing_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto con ID {product_id} no encontrado"
        )

    # Eliminar producto
    deleted = delete_product(product_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al eliminar el producto"
        )

    # Return 204 No Content (sin body)
    return None

@app.get(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Obtener producto por ID",
    description="Obtiene un producto específico por su ID",
    responses={
        200: {"description": "Producto encontrado"},
        404: {"description": "Producto no encontrado"},
        400: {"description": "ID inválido"}
    }
)
async def get_product(
    product_id: int = Path(..., gt=0, description="ID del producto a obtener")
):
    # Buscar producto
    product = get_product_by_id(product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto con ID {product_id} no encontrado"
        )

    return ProductResponse(**product)

@app.post("/orders/validate")
def create_order(order: Order):
    return {
        "message": "Orden válida",
        "order": order.dict(),
        "calculated_total": order.total_price
    }

@app.post("/users/register")
def register_user(user: UserRegistration):
    # Remover confirm_password antes de guardar
    user_data = user.dict()
    del user_data['confirm_password']

    return {
        "message": "Usuario registrado exitosamente",
        "user": user_data
    }

class ProductFilters:
    def __init__(
        self,
        name: Optional[str] = Query(None, min_length=2, max_length=50),
        min_price: Optional[float] = Query(None, ge=0, le=1000000),
        max_price: Optional[float] = Query(None, ge=0, le=1000000),
        category: Optional[str] = Query(None, regex=r'^[a-zA-Z\s]+$'),
        in_stock: Optional[bool] = Query(None),
        tags: Optional[List[str]] = Query(None),
        page: int = Query(1, ge=1, le=100),
        limit: int = Query(10, ge=1, le=50)
    ):
        # Validar que min_price <= max_price
        if min_price is not None and max_price is not None:
            if min_price > max_price:
                raise ValueError("min_price no puede ser mayor que max_price")

        self.name = name
        self.min_price = min_price
        self.max_price = max_price
        self.category = category
        self.in_stock = in_stock
        self.tags = tags
        self.page = page
        self.limit = limit

@app.get("/products/search/by-filters")
def search_products(filters: ProductFilters = Depends()):
    # Simular base de datos
    all_products = [
        {"id": 1, "name": "Laptop Gaming", "price": 1500.0, "category": "electronics", "in_stock": True, "tags": ["gaming", "powerful"]},
        {"id": 2, "name": "Mouse Wireless", "price": 50.0, "category": "electronics", "in_stock": True, "tags": ["wireless", "ergonomic"]},
        {"id": 3, "name": "Teclado Mecánico", "price": 120.0, "category": "electronics", "in_stock": False, "tags": ["mechanical", "rgb"]},
        {"id": 4, "name": "Monitor 4K", "price": 800.0, "category": "electronics", "in_stock": True, "tags": ["4k", "gaming"]},
        {"id": 5, "name": "Camiseta Deportiva", "price": 25.0, "category": "clothing", "in_stock": True, "tags": ["sport", "comfortable"]}
    ]

    # Aplicar filtros
    filtered_products = all_products.copy()

    if filters.name:
        filtered_products = [p for p in filtered_products
                           if filters.name.lower() in p["name"].lower()]

    if filters.min_price is not None:
        filtered_products = [p for p in filtered_products
                           if p["price"] >= filters.min_price]

    if filters.max_price is not None:
        filtered_products = [p for p in filtered_products
                           if p["price"] <= filters.max_price]

    if filters.category:
        filtered_products = [p for p in filtered_products
                           if p["category"].lower() == filters.category.lower()]

    if filters.in_stock is not None:
        filtered_products = [p for p in filtered_products
                           if p["in_stock"] == filters.in_stock]

    if filters.tags:
        filtered_products = [p for p in filtered_products
                           if any(tag in p["tags"] for tag in filters.tags)]

    # Paginación
    start = (filters.page - 1) * filters.limit
    end = start + filters.limit
    paginated_products = filtered_products[start:end]

    return {
        "products": paginated_products,
        "total": len(filtered_products),
        "page": filters.page,
        "limit": filters.limit,
        "total_pages": (len(filtered_products) + filters.limit - 1) // filters.limit,
        "filters_applied": {
            "name": filters.name,
            "price_range": f"{filters.min_price}-{filters.max_price}",
            "category": filters.category,
            "in_stock": filters.in_stock,
            "tags": filters.tags
        }
    }

@app.get("/products/price-range")
def get_products_by_price(
    min_price: float = Query(..., ge=0, le=1000000, description="Precio mínimo"),
    max_price: float = Query(..., ge=0, le=1000000, description="Precio máximo")
):
    # Validación manual adicional
    if min_price > max_price:
        raise HTTPException(
            status_code=400,
            detail="El precio mínimo no puede ser mayor al precio máximo"
        )

    return {
        "message": f"Buscando productos entre ${min_price} y ${max_price}",
        "range": {"min": min_price, "max": max_price},
        "range_valid": True
    }

@app.get("/products/{product_id}")
def get_product(product_id: int):
    return {"message": f"Producto con ID {product_id}"}


products = [
    {"id": 1, "name": "Laptop", "price": 1500.0, "stock": 10},
    {"id": 2, "name": "Mouse", "price": 25.0, "stock": 50},
    {"id": 3, "name": "Teclado", "price": 75.0, "stock": 0}
]

# Endpoint con manejo de errores básico
@app.get("/products/{product_id}")
def get_product(product_id: int):
    # Error: ID inválido
    if product_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="ID del producto debe ser mayor a 0"
        )

    # Buscar producto
    for product in products:
        if product["id"] == product_id:
            return {"success": True, "product": product}

    # Error: No encontrado
    raise HTTPException(
        status_code=404,
        detail=f"Producto con ID {product_id} no encontrado"
    )

@app.post("/products")
def create_product(product: dict):
    # Validación básica
    if "name" not in product:
        raise HTTPException(
            status_code=400,
            detail="El campo 'name' es obligatorio"
        )

    if "price" not in product:
        raise HTTPException(
            status_code=400,
            detail="El campo 'price' es obligatorio"
        )

    if product["price"] <= 0:
        raise HTTPException(
            status_code=400,
            detail="El precio debe ser mayor a 0"
        )

    # Verificar que no exista el nombre
    for existing in products:
        if existing["name"].lower() == product["name"].lower():
            raise HTTPException(
                status_code=409,
                detail=f"Ya existe un producto con el nombre '{product['name']}'"
            )

    # Crear producto
    new_id = max([p["id"] for p in products]) + 1
    new_product = {
        "id": new_id,
        "name": product["name"],
        "price": product["price"],
        "stock": product.get("stock", 0)
    }

    products.append(new_product)
    return {"success": True, "product": new_product}

@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    # Buscar y eliminar
    for i, product in enumerate(products):
        if product["id"] == product_id:
            deleted_product = products.pop(i)
            return {"success": True, "message": f"Producto '{deleted_product['name']}' eliminado"}

    # Error: No encontrado
    raise HTTPException(
        status_code=404,
        detail=f"No se puede eliminar: producto con ID {product_id} no existe"
    )

def create_error_response(message: str, status_code: int, details: dict = None):
    return {
        "success": False,
        "error": {
            "message": message,
            "status_code": status_code,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
    }

# Función para crear respuestas de éxito consistentes
def create_success_response(message: str, data: dict = None):
    return {
        "success": True,
        "message": message,
        "data": data or {},
        "timestamp": datetime.now().isoformat()
    }

# Actualizar endpoints con respuestas consistentes
@app.get("/products/{product_id}")
def get_product(product_id: int):
    if product_id <= 0:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="ID del producto debe ser mayor a 0",
                status_code=400,
                details={"provided_id": product_id, "min_id": 1}
            )
        )

    for product in products:
        if product["id"] == product_id:
            return create_success_response(
                message="Producto encontrado",
                data={"product": product}
            )

    raise HTTPException(
        status_code=404,
        detail=create_error_response(
            message=f"Producto con ID {product_id} no encontrado",
            status_code=404,
            details={"requested_id": product_id, "available_ids": [p["id"] for p in products]}
        )
    )

@app.post("/products")
def create_product(product: dict):
    # Validaciones con respuestas consistentes
    if "name" not in product:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El campo 'name' es obligatorio",
                status_code=400,
                details={"missing_field": "name", "received_fields": list(product.keys())}
            )
        )

    if "price" not in product:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El campo 'price' es obligatorio",
                status_code=400,
                details={"missing_field": "price", "received_fields": list(product.keys())}
            )
        )

    if product["price"] <= 0:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El precio debe ser mayor a 0",
                status_code=400,
                details={"provided_price": product["price"], "min_price": 0.01}
            )
        )

    # Verificar duplicados
    for existing in products:
        if existing["name"].lower() == product["name"].lower():
            raise HTTPException(
                status_code=409,
                detail=create_error_response(
                    message=f"Ya existe un producto con el nombre '{product['name']}'",
                    status_code=409,
                    details={
                        "conflicting_name": product["name"],
                        "existing_product_id": existing["id"]
                    }
                )
            )

    # Crear producto
    new_id = max([p["id"] for p in products]) + 1 if products else 1
    new_product = {
        "id": new_id,
        "name": product["name"],
        "price": product["price"],
        "stock": product.get("stock", 0)
    }

    products.append(new_product)
    return create_success_response(
        message=f"Producto '{new_product['name']}' creado exitosamente",
        data={"product": new_product}
    )

# Endpoint para listar todos los productos
@app.get("/products")
def get_all_products():
    return create_success_response(
        message=f"Se encontraron {len(products)} productos",
        data={
            "products": products,
            "total": len(products)
        }
    )

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Actualizar endpoints con logging
@app.get("/products/{product_id}")
def get_product(product_id: int):
    logger.info(f"Buscando producto con ID: {product_id}")

    if product_id <= 0:
        logger.warning(f"ID inválido recibido: {product_id}")
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="ID del producto debe ser mayor a 0",
                status_code=400,
                details={"provided_id": product_id, "min_id": 1}
            )
        )

    for product in products:
        if product["id"] == product_id:
            logger.info(f"Producto encontrado: {product['name']}")
            return create_success_response(
                message="Producto encontrado",
                data={"product": product}
            )

    logger.warning(f"Producto no encontrado: ID {product_id}")
    raise HTTPException(
        status_code=404,
        detail=create_error_response(
            message=f"Producto con ID {product_id} no encontrado",
            status_code=404,
            details={"requested_id": product_id, "available_ids": [p["id"] for p in products]}
        )
    )

@app.post("/products")
def create_product(product: dict):
    logger.info(f"Intentando crear producto: {product.get('name', 'SIN_NOMBRE')}")

    # Validaciones con logging
    if "name" not in product:
        logger.error("Intento de crear producto sin nombre")
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El campo 'name' es obligatorio",
                status_code=400,
                details={"missing_field": "name", "received_fields": list(product.keys())}
            )
        )

    if "price" not in product:
        logger.error(f"Intento de crear producto '{product['name']}' sin precio")
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El campo 'price' es obligatorio",
                status_code=400,
                details={"missing_field": "price", "received_fields": list(product.keys())}
            )
        )

    if product["price"] <= 0:
        logger.error(f"Precio inválido para producto '{product['name']}': {product['price']}")
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                message="El precio debe ser mayor a 0",
                status_code=400,
                details={"provided_price": product["price"], "min_price": 0.01}
            )
        )

    # Verificar duplicados
    for existing in products:
        if existing["name"].lower() == product["name"].lower():
            logger.warning(f"Intento de crear producto duplicado: '{product['name']}'")
            raise HTTPException(
                status_code=409,
                detail=create_error_response(
                    message=f"Ya existe un producto con el nombre '{product['name']}'",
                    status_code=409,
                    details={
                        "conflicting_name": product["name"],
                        "existing_product_id": existing["id"]
                    }
                )
            )

    # Crear producto
    new_id = max([p["id"] for p in products]) + 1 if products else 1
    new_product = {
        "id": new_id,
        "name": product["name"],
        "price": product["price"],
        "stock": product.get("stock", 0)
    }

    products.append(new_product)
    logger.info(f"Producto creado exitosamente: ID {new_id}, Nombre: {new_product['name']}")

    return create_success_response(
        message=f"Producto '{new_product['name']}' creado exitosamente",
        data={"product": new_product}
    )

@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    logger.info(f"Intentando eliminar producto con ID: {product_id}")

    for i, product in enumerate(products):
        if product["id"] == product_id:
            deleted_product = products.pop(i)
            logger.info(f"Producto eliminado: ID {product_id}, Nombre: {deleted_product['name']}")
            return create_success_response(
                message=f"Producto '{deleted_product['name']}' eliminado exitosamente",
                data={"deleted_product": deleted_product}
            )

    logger.warning(f"Intento de eliminar producto inexistente: ID {product_id}")
    raise HTTPException(
        status_code=404,
        detail=create_error_response(
            message=f"No se puede eliminar: producto con ID {product_id} no existe",
            status_code=404,
            details={"requested_id": product_id, "available_ids": [p["id"] for p in products]}
        )
    )

# Endpoint para estadísticas (con logging)
@app.get("/stats")
def get_stats():
    logger.info("Consultando estadísticas de la API")

    total_products = len(products)
    total_stock = sum(p.get("stock", 0) for p in products)
    avg_price = sum(p["price"] for p in products) / total_products if total_products > 0 else 0

    stats = {
        "total_products": total_products,
        "total_stock": total_stock,
        "average_price": round(avg_price, 2)
    }

    logger.info(f"Estadísticas calculadas: {stats}")

    return create_success_response(
        message="Estadísticas calculadas exitosamente",
        data={"stats": stats}
    )