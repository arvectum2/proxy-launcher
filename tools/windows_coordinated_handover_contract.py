"""Acceptance oracle for a future coordinated installer; no privileged operations.
Inputs are independently verified facts, not production authorization.
"""
from dataclasses import dataclass, replace
from enum import Enum
import re

class Rejected(ValueError):
    pass

class Phase(str, Enum):
    PREPARED = "prepared"
    NATIVE_APPLIED = "native_applied"
    APPLICATION_VERIFIED = "application_verified"
    ROLLBACK_PENDING = "rollback_pending"
    PREVIOUS_VERIFIED = "previous_verified"
    COMMITTED = "committed"

@dataclass(frozen=True)
class Image:
    commit: str
    sha256: str

    def __post_init__(self):
        if not re.fullmatch("[0-9a-f]{40}", self.commit) or not re.fullmatch("[0-9a-f]{64}", self.sha256):
            raise Rejected("invalid image identity")

@dataclass(frozen=True)
class Pair:
    app: Image | None
    native: Image | None
    app_running: bool
    native_running: bool

    def __post_init__(self):
        if type(self.app_running) is not bool or type(self.native_running) is not bool:
            raise Rejected("invalid running state")
        if (self.app_running and self.app is None) or (self.native_running and self.native is None):
            raise Rejected("absent image cannot run")

@dataclass(frozen=True)
class Authority:
    session: str
    owner_pid: int
    owner_creation: int
    nonce: str

    def __post_init__(self):
        if not re.fullmatch("[0-9a-f]{32}", self.session) or not re.fullmatch("[0-9a-f]{64}", self.nonce):
            raise Rejected("invalid session binding")
        if type(self.owner_pid) is not int or type(self.owner_creation) is not int or min(self.owner_pid,self.owner_creation) <= 0:
            raise Rejected("invalid owner identity")

@dataclass(frozen=True)
class Transaction:
    authority: Authority
    previous: Pair
    candidate: Pair
    deadline: int
    last_observation: int
    phase: Phase = Phase.PREPARED

    @classmethod
    def prepare(cls, authority, previous, candidate, now, deadline, *,
                package_trusted, protected_boundary, predecessor_verified, previous_trusted):
        if not all(flag is True for flag in (package_trusted, protected_boundary, predecessor_verified)):
            raise Rejected("unverified admission")
        if type(now) is not int or type(deadline) is not int or not 0 < deadline-now <= 120:
            raise Rejected("unbounded admission")
        if candidate.app is None or candidate.native is None or not candidate.native_running:
            raise Rejected("incomplete candidate")
        if candidate.app.commit != candidate.native.commit:
            raise Rejected("mixed candidate build")
        if candidate.app_running != previous.app_running:
            raise Rejected("runtime intent changed")
        if previous.native is not None and previous_trusted is not True:
            raise Rejected("untrusted privileged predecessor needs separate migration")
        return cls(authority, previous, candidate, deadline, now)

    @property
    def may_discard_backup(self):
        return self.phase in (Phase.COMMITTED, Phase.PREVIOUS_VERIFIED)

    def advance(self, event, authority, now, *, observed=None, owner_alive=True,
                evidence_verified=False):
        # The real coordinator must authenticate IPC and independently observe
        # process and file state. This method only models its internal decisions.
        if authority != self.authority:
            raise Rejected("foreign authority")
        if self.may_discard_backup:
            raise Rejected("terminal transaction; inspect receipt, never replay")
        if type(now) is not int or now < self.last_observation:
            raise Rejected("invalid observation clock")
        if event not in ("native_applied", "application_verified", "commit", "abort", "rollback_verified"):
            raise Rejected("unknown event")
        if self.phase == Phase.ROLLBACK_PENDING:
            if event == "rollback_verified" and evidence_verified is True and observed == self.previous:
                return replace(self, phase=Phase.PREVIOUS_VERIFIED, last_observation=now)
            raise Rejected("exact independently verified predecessor required")
        if event == "abort" or owner_alive is not True or now >= self.deadline:
            return replace(self, phase=Phase.ROLLBACK_PENDING, last_observation=now)
        if evidence_verified is not True:
            raise Rejected("unverified observation")
        if event == "native_applied" and self.phase == Phase.PREPARED:
            expected = Pair(self.previous.app, self.candidate.native, False, True)
            if observed == expected:
                return replace(self, phase=Phase.NATIVE_APPLIED, last_observation=now)
        if event == "application_verified" and self.phase == Phase.NATIVE_APPLIED:
            if observed == self.candidate:
                return replace(self, phase=Phase.APPLICATION_VERIFIED, last_observation=now)
        if event == "commit" and self.phase == Phase.APPLICATION_VERIFIED:
            if observed == self.candidate:
                return replace(self, phase=Phase.COMMITTED, last_observation=now)
        raise Rejected("phase or exact readback mismatch")
