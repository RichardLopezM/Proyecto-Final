# src/orders_platform/adapters/presenters.py
from pydantic import BaseModel, Field

from orders_platform.application.create_order import CreateOrderOutput
from orders_platform.application.get_order import OrderDetailOutput


class OrderHttpViewModel(BaseModel):
    reference_code: str = Field(..., examples=["ORD-000001"])
    order_id: int = Field(..., examples=[1])
    customer_id: int = Field(..., examples=[42])
    product_sku: str = Field(..., examples=["GPU-5080"])
    quantity: int = Field(..., examples=[2])
    unit_price: float = Field(..., examples=[1100.0])
    total_amount: float = Field(..., examples=[2200.0])
    total_formatted: str = Field(..., examples=["$2,200.00 USD"])
    status_label: str = Field(..., examples=["CREATED"])
    created_at: str


class JsonOrderPresenter:
    @staticmethod
    def _build(
        *,
        order_id: int,
        customer_id: int,
        product_sku: str,
        quantity: int,
        unit_price: float,
        total_amount: float,
        status_value: str,
        created_at_iso: str,
    ) -> OrderHttpViewModel:
        return OrderHttpViewModel(
            reference_code=f"ORD-{order_id:06d}",
            order_id=order_id,
            customer_id=customer_id,
            product_sku=product_sku,
            quantity=quantity,
            unit_price=unit_price,
            total_amount=total_amount,
            total_formatted=f"${total_amount:,.2f} USD",
            status_label=status_value.upper(),
            created_at=created_at_iso,
        )

    def present_created(self, output: CreateOrderOutput) -> OrderHttpViewModel:
        return self._build(
            order_id=output.order_id,
            customer_id=output.customer_id,
            product_sku=output.product_sku,
            quantity=output.quantity,
            unit_price=output.unit_price,
            total_amount=output.total_amount,
            status_value=output.status.value,
            created_at_iso=output.created_at_iso,
        )

    def present_detail(self, output: OrderDetailOutput) -> OrderHttpViewModel:
        return self._build(
            order_id=output.order_id,
            customer_id=output.customer_id,
            product_sku=output.product_sku,
            quantity=output.quantity,
            unit_price=output.unit_price,
            total_amount=output.total_amount,
            status_value=output.status.value,
            created_at_iso=output.created_at_iso,
        )