# src/orders_platform/infrastructure/main.py
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Query, Request, status
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from orders_platform import __version__
from orders_platform.adapters.presenters import OrderHttpViewModel
from orders_platform.application.create_order import CreateOrderInput, CreateOrderInteractor
from orders_platform.application.get_order import GetOrderByIdInteractor, GetOrderInput
from orders_platform.domain.entities import DomainError, OrderNotFoundError
from orders_platform.infrastructure.deps import (
    get_create_order_interactor,
    get_get_order_interactor,
)
from orders_platform.infrastructure.settings import PlatformSettings, get_settings

bearer_scheme = HTTPBearer(auto_error=True)


class CreateOrderHttpRequest(BaseModel):
    product_sku: str = Field(..., min_length=3, max_length=64, examples=["gpu-5080"])
    quantity: int = Field(..., gt=0, examples=[2])
    unit_price: float = Field(..., gt=0, examples=[1100.0])
    customer_id: int = Field(..., gt=0, examples=[42])


class ErrorResponse(BaseModel):
    detail: str


def verify_api_token(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    settings: Annotated[PlatformSettings, Depends(get_settings)],
) -> None:
    expected = settings.api_token.get_secret_value()
    if not secrets.compare_digest(credentials.credentials, expected):
        raise PermissionError("Token Bearer inválido.")


def create_app(settings: PlatformSettings | None = None) -> FastAPI:
    cfg = settings or get_settings()

    application = FastAPI(
        title="Orders Enterprise API",
        description="API REST de Orders en Arquitectura Limpia con migraciones Alembic y UoW.",
        version=__version__,
        docs_url=None if cfg.is_production else "/docs",
        redoc_url=None if cfg.is_production else "/redoc",
        openapi_url=None if cfg.is_production else "/openapi.json",
    )

    application.add_middleware(TrustedHostMiddleware, allowed_hosts=cfg.allowed_hosts)

    @application.exception_handler(PermissionError)
    async def handle_auth_error(_: Request, exc: PermissionError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED, content={"detail": str(exc)})

    @application.exception_handler(OrderNotFoundError)
    async def handle_not_found(_: Request, exc: OrderNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})

    @application.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)})

    @application.get("/health", tags=["Observabilidad"], status_code=status.HTTP_200_OK)
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__, "environment": cfg.env}

    @application.post(
        "/orders",
        tags=["Orders"],
        response_model=OrderHttpViewModel,
        status_code=status.HTTP_201_CREATED,
        responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}},
        dependencies=[Depends(verify_api_token)],
    )
    def create_order(
        body: CreateOrderHttpRequest,
        interactor: Annotated[
            CreateOrderInteractor[OrderHttpViewModel], Depends(get_create_order_interactor)
        ],
    ) -> OrderHttpViewModel:
        return interactor.execute(
            CreateOrderInput(
                product_sku=body.product_sku,
                quantity=body.quantity,
                unit_price=body.unit_price,
                customer_id=body.customer_id,
            )
        )

    @application.get(
        "/orders/{order_id}",
        tags=["Orders"],
        response_model=OrderHttpViewModel,
        status_code=status.HTTP_200_OK,
        responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
        dependencies=[Depends(verify_api_token)],
    )
    def get_order(
        order_id: Annotated[int, Path(..., gt=0)],
        customer_id: Annotated[int, Query(..., gt=0)],
        interactor: Annotated[
            GetOrderByIdInteractor[OrderHttpViewModel], Depends(get_get_order_interactor)
        ],
    ) -> OrderHttpViewModel:
        return interactor.execute(GetOrderInput(order_id=order_id, customer_id=customer_id))

    return application


app = create_app()