# -*- coding: utf-8 -*-
"""Lifecycle coordinator for the WinDivert Windows routing backend."""
from __future__ import annotations

import json
import sys
import threading
from typing import Mapping

from routing_ownership import RoutingOwnershipError, RoutingOwnershipStore
from windows_windivert_service_contract import (
    OWNED_RESOURCES,
    PIPE_NAME,
    WindowsWinDivertContractError,
    build_apply_request,
    build_restore_request,
    build_status_request,
    canonical_plan_json,
    validate_service_response,
)


class NamedPipeWindowsWinDivertClient:
    """Length-delimited JSON over the local WinDivert service named pipe."""

    def __init__(self, pipe_name: str = PIPE_NAME):
        self.pipe_name = str(pipe_name)

    def request(self, payload: Mapping[str, object]) -> Mapping[str, object]:
        if not sys.platform.lower().startswith("win"):
            raise WindowsWinDivertContractError(
                "WinDivert routing service requires Windows"
            )
        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(encoded) > 1024 * 1024:
            raise WindowsWinDivertContractError(
                "WinDivert routing service request is too large"
            )
        frame = len(encoded).to_bytes(4, "little") + encoded
        try:
            with open(self.pipe_name, "r+b", buffering=0) as stream:
                stream.write(frame)
                header = stream.read(4)
                if len(header) != 4:
                    raise WindowsWinDivertContractError(
                        "WinDivert routing service returned a short frame"
                    )
                length = int.from_bytes(header, "little")
                if length <= 0 or length > 1024 * 1024:
                    raise WindowsWinDivertContractError(
                        "WinDivert routing service response length is invalid"
                    )
                body = stream.read(length)
        except WindowsWinDivertContractError:
            raise
        except OSError as exc:
            raise WindowsWinDivertContractError(
                "WinDivert routing service is unavailable"
            ) from exc
        if len(body) != length:
            raise WindowsWinDivertContractError(
                "WinDivert routing service returned a truncated frame"
            )
        try:
            response = json.loads(body.decode("utf-8"))
        except Exception as exc:
            raise WindowsWinDivertContractError(
                "WinDivert routing service returned invalid JSON"
            ) from exc
        if not isinstance(response, Mapping):
            raise WindowsWinDivertContractError(
                "WinDivert routing service response is not an object"
            )
        return response


# At most one outstanding read-only probe per process. A wedged pipe
# cannot accumulate threads or block the GUI/worker indefinitely.
_STATUS_LOCK = threading.Lock()
STATUS_TIMEOUT_SECONDS = 2.0


def _bounded_status(client, payload):
    if not _STATUS_LOCK.acquire(blocking=False):
        return None
    done = threading.Event()
    abandoned = threading.Event()
    answer = []
    def probe():
        try:
            # Only retry transport-open collisions on the read-only command.
            # Never retry a rejected/malformed response or any mutation.
            for attempt in range(4):
                if abandoned.is_set():
                    break
                try:
                    answer.append(client.request(payload))
                    break
                except WindowsWinDivertContractError as exc:
                    if not isinstance(exc.__cause__, OSError) or attempt == 3:
                        break
                    if abandoned.wait(.05 * (attempt + 1)):
                        break
                except Exception:
                    break
        finally:
            _STATUS_LOCK.release()
            done.set()
    try:
        threading.Thread(target=probe, daemon=True).start()
    except Exception:
        _STATUS_LOCK.release()
        return None
    if not done.wait(STATUS_TIMEOUT_SECONDS):
        abandoned.set()
        return None
    return answer[0] if answer else None


def _resource_ids():
    return {item.resource_id for item in OWNED_RESOURCES}


class WindowsWinDivertController:
    def __init__(self, ownership_store: RoutingOwnershipStore, client=None):
        self.ownership_store = ownership_store
        self.client = client or NamedPipeWindowsWinDivertClient(PIPE_NAME)
        self._activated_state = None
        self._lost = False

    def activate(
        self,
        plans,
        *,
        proxy_pid: int,
        direct_listener_port: int,
    ):
        plan_json = canonical_plan_json(plans)
        state = self.ownership_store.prepare(
            platform="windows",
            canonical_plan_json=plan_json,
            resources=OWNED_RESOURCES,
        )
        request = build_apply_request(
            plans,
            session_id=state.session_id,
            plan_digest=state.plan_digest,
            proxy_pid=proxy_pid,
            direct_listener_port=direct_listener_port,
        )
        try:
            response = validate_service_response(
                self.client.request(request),
                command="apply_plan",
                session_id=state.session_id,
                plan_digest=state.plan_digest,
            )
            applied = set(response.get("applied_resources", ()))
            if applied != _resource_ids():
                raise WindowsWinDivertContractError(
                    "WinDivert routing service did not confirm "
                    "the exact owned resource set"
                )
            self._activated_state = self.ownership_store.transition("applied")
            self._lost = False
            return self._activated_state
        except Exception:
            try:
                self.ownership_store.transition("restoring")
            except RoutingOwnershipError:
                pass
            raise

    def session_verified(self):
        if self._lost:
            return False
        try:
            state = self.ownership_store.load()
            if (state.platform != "windows" or state.phase != "applied" or
                    (self._activated_state is not None and state != self._activated_state)):
                return False
            response = validate_service_response(
                _bounded_status(self.client, build_status_request(
                    session_id=state.session_id, plan_digest=state.plan_digest)),
                command="status", session_id=state.session_id,
                plan_digest=state.plan_digest,
            )
            resources = response.get("applied_resources")
            return (isinstance(resources, list) and
                    len(resources) == len(_resource_ids()) and
                    set(resources) == _resource_ids() and
                    self.ownership_store.load() == state)
        except Exception:
            return False

    def mark_lost(self):
        self._lost = True
        state = self.ownership_store.load()
        if self._activated_state is not None and state == self._activated_state:
            self.ownership_store.transition("restoring")

    def restore(self):
        state = self.ownership_store.load()
        if state.platform != "windows":
            raise RoutingOwnershipError(
                "WinDivert routing ownership state is not Windows"
            )
        if state.phase != "restoring":
            state = self.ownership_store.transition("restoring")
        response = validate_service_response(
            self.client.request(
                build_restore_request(
                    session_id=state.session_id,
                    plan_digest=state.plan_digest,
                )
            ),
            command="restore",
            session_id=state.session_id,
            plan_digest=state.plan_digest,
        )
        removed = set(response.get("removed_resources", ()))
        remaining = set(response.get("remaining_owned_resources", ()))
        if removed != _resource_ids() or remaining:
            raise WindowsWinDivertContractError(
                "WinDivert routing service did not verify complete restoration"
            )
        self.ownership_store.clear_after_verified_restore(verified=True)
        return True


def routing_session_health(core, running):
    """Read-only verification; a durable journal alone is not live evidence."""
    if not core.is_windows():
        return "not_required"
    try:
        import os
        store = RoutingOwnershipStore(os.path.join(
            core.runtime_dir(), "windows_windivert_routing_ownership.json"))
        if not store.exists():
            return ("degraded" if running and core.load_application_exclusions()
                    else "not_required")
        if not running:
            return "degraded"
        return ("verified" if WindowsWinDivertController(store).session_verified()
                else "degraded")
    except Exception:
        return "degraded"
