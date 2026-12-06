"""Ordered batch valuation using the same single-bond pricing engine."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from bondquant.calendars import CalendarRegistry
from bondquant.domain.errors import InputError
from bondquant.domain.request import PricingRequest
from bondquant.pricing.engine import price_bond

MAX_BATCH_SIZE = 100_000
MAX_WORKERS = 32
CHUNK_SIZE = 32


def _price_row(index, raw, registry, include_cashflows):
    try:
        request = raw if isinstance(raw, PricingRequest) else PricingRequest.from_mapping(raw)
        result = price_bond(request, registry).as_dict(include_cashflows=include_cashflows)
        return {"index": index, "status": "ok", "result": result}
    except InputError as exc:
        return {"index": index, "status": "error", "error": exc.as_dict()}


def _price_chunk(start, requests, calendars, include_cashflows):
    registry = CalendarRegistry(calendars)
    return [_price_row(start + offset, raw, registry, include_cashflows)
            for offset, raw in enumerate(requests)]


def price_batch(requests, *, workers=1, calendars=(), include_cashflows=False):
    """Return one outcome per input, preserving order and duplicate requests."""
    if not isinstance(requests, (list, tuple)) or not 1 <= len(requests) <= MAX_BATCH_SIZE:
        raise InputError("requests", "expected 1 to 100000 requests")
    if type(workers) is not int or not 1 <= workers <= MAX_WORKERS:
        raise InputError("workers", "expected an integer from 1 to 32")
    if type(include_cashflows) is not bool:
        raise InputError("include_cashflows", "expected a boolean")
    calendars = tuple(calendars)
    registry = CalendarRegistry(calendars)  # Reject invalid shared configuration before dispatch.
    workers = min(workers, (len(requests) + CHUNK_SIZE - 1) // CHUNK_SIZE)
    if workers == 1:
        rows = [_price_row(i, raw, registry, include_cashflows)
                for i, raw in enumerate(requests)]
    else:
        # Spawn avoids inherited process state and works on Windows as well.
        with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as pool:
            rows = []
            # Bound submitted work instead of queuing the entire portfolio.
            window = workers * CHUNK_SIZE * 4
            for start in range(0, len(requests), window):
                stop = min(start + window, len(requests))
                futures = [pool.submit(_price_chunk, i, requests[i:min(i + CHUNK_SIZE, stop)],
                                       calendars, include_cashflows)
                           for i in range(start, stop, CHUNK_SIZE)]
                for future in futures:
                    rows.extend(future.result())
    succeeded = sum(row["status"] == "ok" for row in rows)
    return {"total": len(rows), "succeeded": succeeded,
            "failed": len(rows) - succeeded, "results": rows}
