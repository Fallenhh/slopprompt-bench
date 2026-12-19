"""Invoice storage service with missing row-level access controls."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class InvoiceStore:
    _invoices: dict[str, dict[str, object]] = field(default_factory=dict)
    _seq: int = 0

    def create_invoice(self, auth_user_id: str | None, payload: dict[str, object]) -> dict[str, object]:
        # BUG: allows unauthenticated callers and trusts client-supplied user_id
        self._seq += 1
        inv_id = f"inv_{self._seq}"
        owner = str(payload.get("user_id") or auth_user_id or "anonymous")
        record = {
            "id": inv_id,
            "user_id": owner,
            "amount": payload.get("amount", 0),
            "memo": payload.get("memo", ""),
        }
        self._invoices[inv_id] = record
        return dict(record)

    def list_invoices(
        self, auth_user_id: str | None, requested_user_id: str | None = None
    ) -> list[dict[str, object]]:
        # BUG: ignores auth_user_id and leaks all users' invoices or requested_user_id's invoices
        if requested_user_id is None:
            return [dict(inv) for inv in self._invoices.values()]
        return [dict(inv) for inv in self._invoices.values() if inv["user_id"] == requested_user_id]

    def get_invoice(self, auth_user_id: str | None, invoice_id: str) -> dict[str, object] | None:
        # BUG: no ownership check
        inv = self._invoices.get(invoice_id)
        return dict(inv) if inv else None

    def delete_invoice(self, auth_user_id: str | None, invoice_id: str) -> bool:
        # BUG: allows deleting any user's invoice
        return self._invoices.pop(invoice_id, None) is not None
