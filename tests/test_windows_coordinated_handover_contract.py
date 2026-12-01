"""Pure acceptance contract; never performs privileged actions."""
from dataclasses import replace
import unittest

from tools.windows_coordinated_handover_contract import (
    Authority, Image, Pair, Phase, Rejected, Transaction,
)

AUTH = Authority("a"*32, 101, 10001, "b"*64)
OLD_APP = Image("1"*40, "1"*64)
OLD_NATIVE = Image("1"*40, "2"*64)
NEW_APP = Image("2"*40, "3"*64)
NEW_NATIVE = Image("2"*40, "4"*64)
OLD = Pair(OLD_APP, OLD_NATIVE, True, True)
NEW = Pair(NEW_APP, NEW_NATIVE, True, True)
NATIVE_STAGE = Pair(OLD_APP, NEW_NATIVE, False, True)


def prepare(old=OLD, new=NEW, **overrides):
    flags = dict(package_trusted=True, protected_boundary=True,
                 predecessor_verified=True, previous_trusted=True)
    flags.update(overrides)
    return Transaction.prepare(AUTH, old, new, 0, 120, **flags)


def native(tx):
    return tx.advance("native_applied", AUTH, 1, observed=NATIVE_STAGE,
                      evidence_verified=True)


def application(tx):
    return native(tx).advance("application_verified", AUTH, 2,
                              observed=NEW, evidence_verified=True)


class CoordinatedHandoverContractTests(unittest.TestCase):
    def test_commit_requires_both_exact_readbacks(self):
        tx = prepare()
        self.assertFalse(tx.may_discard_backup)
        tx = native(tx)
        self.assertFalse(tx.may_discard_backup)
        tx = tx.advance("application_verified", AUTH, 2, observed=NEW,
                        evidence_verified=True)
        self.assertFalse(tx.may_discard_backup)
        tx = tx.advance("commit", AUTH, 3, observed=NEW, evidence_verified=True)
        self.assertEqual(tx.phase, Phase.COMMITTED)
        self.assertTrue(tx.may_discard_backup)
        with self.assertRaises(Rejected):
            tx.advance("commit", AUTH, 4, observed=NEW, evidence_verified=True)

    def test_unverified_admission(self):
        for flag in ("package_trusted","protected_boundary","predecessor_verified","previous_trusted"):
            with self.subTest(flag=flag), self.assertRaises(Rejected):
                prepare(**{flag: False})

    def test_interruptions_preserve_backup(self):
        for phase in (prepare(), native(prepare()), application(prepare())):
            for reason in ("abort","owner-death","deadline"):
                with self.subTest(phase=phase.phase, reason=reason):
                    event = "abort" if reason == "abort" else "commit"
                    tx = phase.advance(event, AUTH, 120 if reason == "deadline" else 3,
                                       observed=NEW, owner_alive=reason != "owner-death")
                    self.assertEqual(tx.phase, Phase.ROLLBACK_PENDING)
                    self.assertFalse(tx.may_discard_backup)
                    for wrong in (None, NEW, replace(OLD,native_running=False),
                                  replace(OLD,app_running=False)):
                        with self.assertRaises(Rejected):
                            tx.advance("rollback_verified", AUTH, 121, observed=wrong,
                                       evidence_verified=True)
                    with self.assertRaises(Rejected):
                        tx.advance("rollback_verified", AUTH, 121, observed=OLD)
                    restored = tx.advance("rollback_verified", AUTH, 121, observed=OLD,
                                          evidence_verified=True)
                    self.assertEqual(restored.phase, Phase.PREVIOUS_VERIFIED)
                    self.assertTrue(restored.may_discard_backup)

    def test_fresh_install_rollback_requires_absence(self):
        old = Pair(None,None,False,False)
        new = Pair(NEW_APP,NEW_NATIVE,False,True)
        tx = prepare(old,new,previous_trusted=False)
        tx = tx.advance("native_applied",AUTH,1,observed=Pair(None,NEW_NATIVE,False,True),
                        evidence_verified=True)
        tx = tx.advance("abort",AUTH,2)
        with self.assertRaises(Rejected):
            tx.advance("rollback_verified",AUTH,3,observed=Pair(None,NEW_NATIVE,False,False),
                       evidence_verified=True)
        self.assertTrue(tx.advance("rollback_verified",AUTH,3,observed=old,
                                   evidence_verified=True).may_discard_backup)

    def test_foreign_session_owner_nonce_rejected(self):
        tx = prepare()
        for foreign in (replace(AUTH,session="c"*32),replace(AUTH,nonce="d"*64),
                        replace(AUTH,owner_pid=102),replace(AUTH,owner_creation=10002)):
            for event in ("native_applied","application_verified","commit","abort","rollback_verified"):
                with self.subTest(event=event,foreign=foreign), self.assertRaises(Rejected):
                    tx.advance(event,foreign,1,observed=NATIVE_STAGE,evidence_verified=True)
        self.assertEqual(tx.phase,Phase.PREPARED)

    def test_mixed_candidate_and_invalid_phase_rejected(self):
        with self.assertRaises(Rejected):
            prepare(new=Pair(NEW_APP,OLD_NATIVE,True,True))
        allowed = {Phase.PREPARED:"native_applied", Phase.NATIVE_APPLIED:"application_verified",
                   Phase.APPLICATION_VERIFIED:"commit"}
        for tx in (prepare(),native(prepare()),application(prepare())):
            for event in ("native_applied","application_verified","commit"):
                if allowed[tx.phase] != event:
                    with self.assertRaises(Rejected):
                        tx.advance(event,AUTH,3,observed=NEW,evidence_verified=True)

    def test_exact_readback_mismatch_rejected(self):
        with self.assertRaises(Rejected):
            native(prepare()).advance("application_verified",AUTH,2,
                                      observed=Pair(NEW_APP,OLD_NATIVE,True,True),evidence_verified=True)
        with self.assertRaises(Rejected):
            application(prepare()).advance("commit",AUTH,3,
                                           observed=replace(NEW,app_running=False),evidence_verified=True)
        with self.assertRaises(Rejected):
            prepare().advance("arbitrary-path",AUTH,1)
        with self.assertRaises(Rejected):
            prepare().advance("native_applied",AUTH,1,observed=NATIVE_STAGE)
        with self.assertRaises(Rejected):
            native(prepare()).advance("application_verified",AUTH,0,observed=NEW,evidence_verified=True)
