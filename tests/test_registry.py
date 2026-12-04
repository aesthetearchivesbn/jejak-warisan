"""Unit tests for registry.py (Jejak Warisan blockchain logic).

Run from the project folder:
    python -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from registry import (ROLES, SAMPLE_RECORDS, Registry, content_id, fingerprint,  # noqa: E402
                      merkle_root, public_id, verify_signature)

FIELDS = dict(
    title="Test recording",
    ich_element="Traditional Dance",
    community="Test community",
    practitioner="Test Practitioner",
    media_type="video",
    consent="Named",
    access_tier="Public",
    licence="CC BY 4.0",
)


def register(reg, content, **overrides):
    """Register content with default fields. Returns (tx, practitioner key)."""
    tx, key = reg.register_media(content=content, **{**FIELDS, **overrides})
    return tx, key


def register_and_mine(reg, content, **overrides):
    tx, key = register(reg, content, **overrides)
    reg.mine_pending()
    return tx["fingerprint"], key


class TestChainBasics(unittest.TestCase):
    def test_01_new_chain_is_valid(self):
        reg = Registry()
        self.assertEqual(len(reg.chain), 1)
        self.assertEqual(reg.validate(), (True, []))

    def test_02_registration_is_mined_into_block_1(self):
        reg = Registry()
        tx, _ = register(reg, b"recording one")
        self.assertEqual(reg.pending, [tx])
        block = reg.mine_pending()
        self.assertEqual(block.index, 1)
        self.assertIn(tx, reg.chain[1].transactions)
        self.assertEqual(reg.pending, [])
        self.assertTrue(block.hash.startswith("0" * reg.difficulty))
        self.assertTrue(reg.validate()[0])

    def test_15_sample_registry_is_valid_with_three_assets(self):
        reg = Registry()
        reg.seed_samples()
        self.assertTrue(reg.validate()[0])
        self.assertEqual(len(reg.replay()), 3)
        self.assertEqual(reg.record_counts()["total"], 3)


class TestRegistration(unittest.TestCase):
    def setUp(self):
        self.reg = Registry()

    def test_03_same_bytes_give_same_content_id(self):
        data = b"identical bytes"
        self.assertEqual(content_id(fingerprint(data)), content_id(fingerprint(bytes(data))))
        self.assertNotEqual(content_id(fingerprint(data)), content_id(fingerprint(b"different bytes")))
        # The registered transaction carries the same content ID.
        tx, _ = register(self.reg, data)
        self.assertEqual(tx["content_id"], content_id(fingerprint(data)))

    def test_04_duplicate_file_is_rejected(self):
        register(self.reg, b"duplicate me")
        with self.assertRaisesRegex(ValueError, "already registered"):
            register(self.reg, b"duplicate me", title="Another title")  # still pending
        self.reg.mine_pending()
        with self.assertRaisesRegex(ValueError, "already registered"):
            register(self.reg, b"duplicate me")  # now on the chain

    def test_05_blank_title_is_rejected(self):
        for blank in ("", "   "):
            with self.assertRaisesRegex(ValueError, "Title"):
                register(self.reg, b"content", title=blank)
        self.assertEqual(self.reg.pending, [])

    def test_05b_registration_without_licence_is_accepted(self):
        # The Register media form no longer asks for a licence; it passes an empty one.
        tx, key = register(self.reg, b"no licence", licence="")
        self.assertEqual(tx["licence"], "")
        self.assertTrue(verify_signature(tx, key))
        self.reg.mine_pending()
        self.assertEqual(self.reg.certificate(tx["fingerprint"])["licence"], "-")
        self.assertTrue(self.reg.validate()[0])

    def test_06_anonymous_name_never_appears_in_any_transaction(self):
        name = "Secret Name Bin Example"
        fp, key = register_and_mine(self.reg, b"anonymous recording", consent="Anonymous",
                                    practitioner=name, access_tier="Registered")
        # Generate every other kind of transaction for this record.
        self.reg.request_access(fp, "Public visitor")
        self.reg.update_record(fp, "Practitioner", key, access_tier="Community-only")
        self.reg.commit(fp, "Practitioner", key, "Annotation", "Notes added.")
        self.reg.mine_pending()
        for block in self.reg.chain:
            for tx in block.transactions:
                self.assertNotIn(name, json.dumps(tx))
                self.assertNotIn("practitioner", tx)
        self.assertNotIn(name, json.dumps(self.reg.certificate(fp)))


class TestSignaturesAndMerkle(unittest.TestCase):
    def test_07_signature_verifies_and_fails_if_field_changed(self):
        reg = Registry()
        tx, key = register(reg, b"signed content")
        self.assertTrue(verify_signature(tx, key))
        changed = dict(tx, title="Changed title")
        self.assertFalse(verify_signature(changed, key))
        other_key = register(reg, b"someone else")[1]
        self.assertFalse(verify_signature(tx, other_key))

    def test_08_changing_one_transaction_changes_merkle_root(self):
        txs = [{"data": f"tx {i}", "timestamp": "t"} for i in range(5)]
        root = merkle_root(txs)
        for i in range(len(txs)):
            changed = [dict(t) for t in txs]
            changed[i]["data"] += "!"
            self.assertNotEqual(merkle_root(changed), root, f"transaction {i}")
        self.assertEqual(merkle_root([dict(t) for t in txs]), root)


class TestAccessAndConsent(unittest.TestCase):
    def setUp(self):
        self.reg = Registry()
        self.records = {}
        for tier in ("Public", "Registered", "Community-only"):
            fp, key = register_and_mine(self.reg, tier.encode(), access_tier=tier)
            self.records[tier] = (fp, key)

    def decision(self, tier, role, key=None):
        return self.reg.request_access(self.records[tier][0], role, key)["decision"]

    def test_09_access_rules_for_every_role(self):
        expected = {
            "Public": {"Public visitor": "GRANTED", "Registered learner": "GRANTED",
                       "Community member": "GRANTED", "Practitioner": "GRANTED"},
            "Registered": {"Public visitor": "DENIED", "Registered learner": "GRANTED",
                           "Community member": "GRANTED", "Practitioner": "GRANTED"},
            "Community-only": {"Public visitor": "DENIED", "Registered learner": "DENIED",
                               "Community member": "GRANTED", "Practitioner": "GRANTED"},
        }
        for tier, by_role in expected.items():
            for role in ROLES:
                with self.subTest(tier=tier, role=role):
                    self.assertEqual(self.decision(tier, role), by_role[role])

        # Revoked record: only the Practitioner role with the right key gets in.
        fp, key = self.records["Public"]
        wrong_key = self.records["Registered"][1]
        self.reg.update_record(fp, "Practitioner", key, revoked=True)
        self.reg.mine_pending()
        for role in ROLES:
            with self.subTest(revoked=True, role=role):
                expected_decision = "GRANTED" if role == "Practitioner" else "DENIED"
                self.assertEqual(self.decision("Public", role, key), expected_decision)
        self.assertEqual(self.decision("Public", "Practitioner"), "DENIED")             # no key
        self.assertEqual(self.decision("Public", "Practitioner", wrong_key), "DENIED")  # wrong key
        with self.assertRaises(ValueError):
            self.reg.request_access(fp, "Unknown role")

    def test_10_only_practitioner_can_revoke_and_revocation_blocks_community(self):
        fp, key = self.records["Community-only"]
        wrong_key = self.records["Public"][1]
        self.assertEqual(self.decision("Community-only", "Community member"), "GRANTED")
        for role, k in [("Community member", key), ("Public visitor", key),
                        ("Practitioner", None), ("Practitioner", wrong_key)]:
            with self.subTest(role=role, key="right" if k == key else "wrong/none"):
                with self.assertRaises(PermissionError):
                    self.reg.update_record(fp, role, k, revoked=True)
        self.reg.update_record(fp, "Practitioner", key, revoked=True)
        self.assertEqual(self.decision("Community-only", "Community member"), "GRANTED",
                         "revocation takes effect only once mined")
        self.reg.mine_pending()
        self.assertTrue(self.reg.replay()[fp]["revoked"])
        self.assertEqual(self.decision("Community-only", "Community member"), "DENIED")


class TestProvenanceCertificateTamper(unittest.TestCase):
    def setUp(self):
        self.reg = Registry()
        self.fp, self.key = register_and_mine(self.reg, b"heritage recording")

    def test_11_commit_appears_in_history(self):
        tx = self.reg.commit(self.fp, "Practitioner", self.key, "Translation",
                             "Translated into English.", "A translator")
        pending = self.reg.provenance(self.fp)
        self.assertEqual(pending[-1], {"block": None, "tx": tx})
        self.reg.mine_pending()
        history = self.reg.provenance(self.fp)
        self.assertEqual([e["tx"]["type"] for e in history], ["REGISTER", "COMMIT"])
        self.assertEqual(history[-1]["block"], 2)
        self.assertEqual(history[-1]["tx"]["event_type"], "Translation")
        self.assertTrue(verify_signature(history[-1]["tx"], self.key))

    def test_12_certificate_has_valid_signature_and_chain(self):
        cert = self.reg.certificate(self.fp, self.key)
        self.assertTrue(cert["signature_status"].startswith("Verified"))
        self.assertTrue(cert["chain_status"].startswith("VALID"))
        self.assertEqual(cert["fingerprint"], self.fp)
        self.assertEqual(cert["content_id"], content_id(self.fp))
        self.assertEqual(cert["block_index"], 1)
        self.assertEqual(cert["practitioner_id"], public_id(self.key))
        html = Registry.certificate_html(cert)
        self.assertIn("SIMULATION", html)
        self.assertIn(cert["content_id"], html)

    def test_13_tampering_detected_at_right_block_and_restore_repairs(self):
        register_and_mine(self.reg, b"second recording")
        register_and_mine(self.reg, b"third recording")
        original_title = self.reg.chain[2].transactions[0]["title"]
        self.reg.tamper(2, 0, "title", "Forged title")
        valid, problems = self.reg.validate()
        self.assertFalse(valid)
        self.assertTrue(problems)
        self.assertTrue(all(p.startswith("Block 2:") for p in problems), problems)
        self.assertTrue(any("Merkle root" in p for p in problems))
        self.assertTrue(any("stored hash" in p for p in problems))
        self.reg.restore_original()
        self.assertEqual(self.reg.validate(), (True, []))
        self.assertEqual(self.reg.chain[2].transactions[0]["title"], original_title)
        self.assertFalse(self.reg.is_tampered)

    def test_14_one_character_change_gives_no_match(self):
        fp, status, _ = self.reg.verify(b"heritage recording")
        self.assertEqual(status, "registered")
        for altered in (b"heritage recordinG", b"heritage recording ", b"Heritage recording"):
            with self.subTest(altered=altered):
                fp2, status2, record = self.reg.verify(altered)
                self.assertEqual(status2, "none")
                self.assertIsNone(record)
                self.assertNotEqual(fp2, fp)


if __name__ == "__main__":
    unittest.main()
