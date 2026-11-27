"""Database abstraction supporting Cloud Firestore and an in-memory Firestore-compatible mock for tests."""

from __future__ import annotations

import copy
import os
import uuid
from typing import Any, Optional

import firebase_admin
from firebase_admin import credentials, firestore

from app.core.config import get_settings


class _MockSnapshot:
    def __init__(self, doc_id: str, data: Optional[dict[str, Any]]):
        self.id = doc_id
        self._data = copy.deepcopy(data) if data is not None else None

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> Optional[dict[str, Any]]:
        return copy.deepcopy(self._data) if self._data is not None else None


class _MockDocumentRef:
    def __init__(self, store: dict[str, dict[str, Any]], col_name: str, doc_id: str):
        self._store = store
        self._col_name = col_name
        self.id = doc_id

    def get(self, transaction: Any = None) -> _MockSnapshot:
        col = self._store.setdefault(self._col_name, {})
        return _MockSnapshot(self.id, col.get(self.id))

    def set(self, data: dict[str, Any], merge: bool = False) -> None:
        col = self._store.setdefault(self._col_name, {})
        if merge and self.id in col:
            merged = copy.deepcopy(col[self.id])
            merged.update(copy.deepcopy(data))
            col[self.id] = merged
        else:
            col[self.id] = copy.deepcopy(data)

    def update(self, data: dict[str, Any]) -> None:
        col = self._store.setdefault(self._col_name, {})
        if self.id not in col:
            raise KeyError(f"Document {self._col_name}/{self.id} not found")
        existing = copy.deepcopy(col[self.id])
        existing.update(copy.deepcopy(data))
        col[self.id] = existing

    def delete(self) -> None:
        col = self._store.setdefault(self._col_name, {})
        col.pop(self.id, None)


class _MockQuery:
    def __init__(
        self,
        store: dict[str, dict[str, Any]],
        col_name: str,
        filters: Optional[list[tuple[str, str, Any]]] = None,
        orders: Optional[list[tuple[str, str]]] = None,
        limit_val: Optional[int] = None,
    ):
        self._store = store
        self._col_name = col_name
        self._filters = filters or []
        self._orders = orders or []
        self._limit = limit_val

    def where(self, field_path: str, op_string: str, value: Any) -> _MockQuery:
        return _MockQuery(
            self._store,
            self._col_name,
            self._filters + [(field_path, op_string, value)],
            self._orders,
            self._limit,
        )

    def order_by(self, field_path: str, direction: str = "ASCENDING") -> _MockQuery:
        return _MockQuery(
            self._store,
            self._col_name,
            self._filters,
            self._orders + [(field_path, direction)],
            self._limit,
        )

    def limit(self, count: int) -> _MockQuery:
        return _MockQuery(
            self._store,
            self._col_name,
            self._filters,
            self._orders,
            count,
        )

    def _matches(self, data: dict[str, Any]) -> bool:
        for field_path, op, val in self._filters:
            curr = data.get(field_path)
            if op == "==" and curr != val:
                return False
            if op == "!=" and curr == val:
                return False
            if op == ">" and (curr is None or not (curr > val)):
                return False
            if op == ">=" and (curr is None or not (curr >= val)):
                return False
            if op == "<" and (curr is None or not (curr < val)):
                return False
            if op == "<=" and (curr is None or not (curr <= val)):
                return False
            if op == "in" and curr not in val:
                return False
        return True

    def stream(self):
        col = self._store.get(self._col_name, {})
        items = [(doc_id, data) for doc_id, data in col.items() if self._matches(data)]
        for field_path, direction in reversed(self._orders):
            reverse = str(direction).upper() == "DESCENDING"
            items.sort(key=lambda x: (x[1].get(field_path) is None, x[1].get(field_path, "")), reverse=reverse)
        if self._limit is not None:
            items = items[: self._limit]
        for doc_id, data in items:
            yield _MockSnapshot(doc_id, data)


class _MockCollectionRef(_MockQuery):
    def document(self, doc_id: Optional[str] = None) -> _MockDocumentRef:
        if doc_id is None:
            doc_id = uuid.uuid4().hex[:16]
        return _MockDocumentRef(self._store, self._col_name, doc_id)

    def add(self, data: dict[str, Any]) -> tuple[None, _MockDocumentRef]:
        ref = self.document()
        ref.set(data)
        return None, ref


class _MockTransaction:
    def get(self, doc_ref: _MockDocumentRef) -> _MockSnapshot:
        return doc_ref.get()

    def set(self, doc_ref: _MockDocumentRef, data: dict[str, Any], merge: bool = False) -> None:
        doc_ref.set(data, merge=merge)

    def update(self, doc_ref: _MockDocumentRef, data: dict[str, Any]) -> None:
        doc_ref.update(data)


class _MockBatch:
    def __init__(self) -> None:
        self._ops: list[tuple[str, Any, Any]] = []

    def set(self, doc_ref: _MockDocumentRef, data: dict[str, Any], merge: bool = False) -> None:
        self._ops.append(("set", doc_ref, (data, merge)))

    def update(self, doc_ref: _MockDocumentRef, data: dict[str, Any]) -> None:
        self._ops.append(("update", doc_ref, data))

    def delete(self, doc_ref: _MockDocumentRef) -> None:
        self._ops.append(("delete", doc_ref, None))

    def commit(self) -> None:
        for op, ref, arg in self._ops:
            if op == "set":
                data, merge = arg
                ref.set(data, merge=merge)
            elif op == "update":
                ref.update(arg)
            elif op == "delete":
                ref.delete()
        self._ops.clear()


class MockFirestoreClient:
    """In-memory Firestore-compatible store for deterministic automated tests."""

    def __init__(self):
        self._store: dict[str, dict[str, Any]] = {}

    def collection(self, col_name: str) -> _MockCollectionRef:
        return _MockCollectionRef(self._store, col_name)

    def transaction(self) -> _MockTransaction:
        return _MockTransaction()

    def batch(self) -> _MockBatch:
        return _MockBatch()

    def clear(self) -> None:
        self._store.clear()


_mock_db = MockFirestoreClient()
_firebase_initialized = False


def init_firebase() -> None:
    global _firebase_initialized
    if _firebase_initialized or firebase_admin._apps:
        _firebase_initialized = True
        return
    settings = get_settings()
    cred_path = settings.FIREBASE_CREDENTIALS_PATH
    if os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred, {"projectId": settings.FIREBASE_PROJECT_ID})
    else:
        firebase_admin.initialize_app(options={"projectId": settings.FIREBASE_PROJECT_ID})
    _firebase_initialized = True


def get_db() -> Any:
    settings = get_settings()
    if settings.USE_MOCK_DB:
        return _mock_db
    init_firebase()
    return firestore.client()


def get_mock_db() -> MockFirestoreClient:
    return _mock_db
