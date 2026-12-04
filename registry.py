"""Blockchain logic for Jejak Warisan. No Streamlit code lives here.

Includes simplified, simulated versions of ideas from Numbers Protocol (content IDs
and commits) and Verisart (signed certificates of authenticity).
This is a teaching simulation, not a real blockchain network.
"""
import base64
import copy
import hashlib
import hmac
import html
import json
import secrets
import time
from datetime import datetime, timezone

DIFFICULTY = 3
GENESIS_PREVIOUS_HASH = "0" * 64

ICH_ELEMENTS = ["Adat Perkahwinan", "Language", "Recipe", "Traditional Dance", "Traditional Music", "Other"]
MEDIA_TYPES = ["audio", "video", "image", "text"]
CONSENT_TYPES = ["Named", "Anonymous", "Restricted"]
ACCESS_TIERS = ["Public", "Registered", "Community-only"]
COMMIT_TYPES = ["Annotation", "Translation", "Derivative work", "Exhibition", "Custodianship transfer"]

# Simulated roles and who may open each access tier.
ROLES = ["Public visitor", "Registered learner", "Community member", "Practitioner"]
ACCESS_RULES = {
    "Public": ROLES,
    "Registered": ["Registered learner", "Community member", "Practitioner"],
    "Community-only": ["Community member", "Practitioner"],
}
REVOKED_ROLES = ["Practitioner"]  # who may still open a record whose consent is revoked (with the key)

# Signatures are SIMULATED with HMAC-SHA256 (Python's standard library has no public-key
# signatures). Only someone holding the practitioner key can check them.
SIGNATURE_ALG = "HMAC-SHA256 (SIMULATED: not a real public-key signature)"
SIGNED_TYPES = ("REGISTER", "UPDATE", "COMMIT")


def demo_key(n):
    """Fixed, publicly known keys for the fictional sample practitioners. Demo use only."""
    return "jwk_" + hashlib.sha256(f"jejak-warisan demo practitioner {n}".encode()).hexdigest()[:48]


# Fictional sample records. The fingerprints come from made-up placeholder text, not real recordings.
SAMPLE_RECORDS = [
    {
        "title": "Sample: Berbedak ceremony walkthrough",
        "ich_element": "Adat Perkahwinan",
        "community": "Kampong Contoh (fictional)",
        "practitioner": "Dayang Contoh",
        "media_type": "video",
        "consent": "Named",
        "access_tier": "Public",
        "licence": "CC BY-NC 4.0",
        "content": b"Jejak Warisan sample record 1 (fictional placeholder content)",
        "demo_key": demo_key(1),
    },
    {
        "title": "Sample: Kelupis recipe narration",
        "ich_element": "Recipe",
        "community": "Kampong Demo (fictional)",
        "practitioner": "Awang Demo",
        "media_type": "audio",
        "consent": "Anonymous",
        "access_tier": "Registered",
        "licence": "All rights reserved",
        "content": b"Jejak Warisan sample record 2 (fictional placeholder content)",
        "demo_key": demo_key(2),
    },
    {
        "title": "Sample: Gulingtangan practice session",
        "ich_element": "Traditional Music",
        "community": "Kampong Ujian (fictional)",
        "practitioner": "Pengiran Ujian",
        "media_type": "audio",
        "consent": "Restricted",
        "access_tier": "Community-only",
        "licence": "Community licence (fictional)",
        "content": b"Jejak Warisan sample record 3 (fictional placeholder content)",
        "demo_key": demo_key(3),
    },
]


def now_iso():
    return datetime.now(timezone.utc).isoformat()


# --- Fingerprints and content IDs ---

def fingerprint(content: bytes) -> str:
    """SHA-256 fingerprint of a file or pasted text. Only this is stored, never the content."""
    return hashlib.sha256(content).hexdigest()


def content_id(fp: str) -> str:
    """Content ID derived from the SHA-256 fingerprint, in the style of a Numbers Protocol Nid.

    Built like an IPFS CIDv1: version 1, raw codec (0x55), sha2-256 multihash (0x12, 32 bytes),
    base32-encoded with a 'b' prefix. It is derived from the whole-file hash, so it can differ
    from the CID IPFS would give a large file that it splits into chunks.
    """
    raw = bytes([0x01, 0x55, 0x12, 0x20]) + bytes.fromhex(fp)
    return "b" + base64.b32encode(raw).decode("ascii").lower().rstrip("=")


# --- Practitioner keys and simulated signatures ---

def new_practitioner_key() -> str:
    return "jwk_" + secrets.token_hex(24)


def public_id(key: str) -> str:
    """Public practitioner ID derived from the secret key. Only this goes on the chain."""
    return "jwp_" + hashlib.sha256(b"jejak-warisan/practitioner/" + key.strip().encode()).hexdigest()[:32]


def _signing_payload(tx) -> bytes:
    unsigned = {k: v for k, v in tx.items() if k not in ("signature", "signature_alg")}
    return json.dumps(unsigned, sort_keys=True).encode("utf-8")


def sign(tx, key):
    """Add a simulated HMAC-SHA256 signature over every other field of the transaction."""
    tx["signature_alg"] = SIGNATURE_ALG
    tx["signature"] = hmac.new(key.strip().encode(), _signing_payload(tx), hashlib.sha256).hexdigest()
    return tx


def verify_signature(tx, key) -> bool:
    """True only if the key belongs to the transaction's signer and the HMAC matches."""
    if not key or public_id(key) != tx.get("signer"):
        return False
    expected = hmac.new(key.strip().encode(), _signing_payload(tx), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(tx.get("signature", "")))


# --- Merkle tree ---

def tx_hash(tx) -> str:
    return hashlib.sha256(json.dumps(tx, sort_keys=True).encode("utf-8")).hexdigest()


def merkle_root(transactions) -> str:
    """Hash transactions in pairs, level by level, until one root is left."""
    level = [tx_hash(tx) for tx in transactions] or [hashlib.sha256(b"").hexdigest()]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])  # an odd one out is paired with itself
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


class Block:
    def __init__(self, index, transactions, previous_hash, timestamp=None, nonce=0):
        self.index = index
        self.timestamp = timestamp or now_iso()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.merkle_root = merkle_root(transactions)
        self.mining_time = 0.0
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        content = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "transactions": self.transactions,
                "merkle_root": self.merkle_root,
                "previous_hash": self.previous_hash,
                "nonce": self.nonce,
            },
            sort_keys=True,
        )
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def mine(self, difficulty=DIFFICULTY):
        """Increase the nonce until the hash starts with `difficulty` zeros."""
        target = "0" * difficulty
        start = time.perf_counter()
        self.nonce = 0
        self.hash = self.calculate_hash()
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()
        self.mining_time = time.perf_counter() - start
        return self.hash


class Registry:
    def __init__(self, difficulty=DIFFICULTY):
        self.difficulty = difficulty
        self.pending = []
        genesis = Block(0, [{"data": "Genesis Block", "timestamp": now_iso()}], GENESIS_PREVIOUS_HASH)
        genesis.mine(difficulty)
        self.chain = [genesis]
        self.original_chain = None  # untouched copy, saved the first time a block is tampered with

    def seed_samples(self):
        """Register the fictional samples (block 1), add one sample COMMIT (block 2).

        Returns {title: demo key} so the demo can show the sample practitioners' keys.
        """
        keys = {}
        for record in SAMPLE_RECORDS:
            fields = {k: v for k, v in record.items() if k not in ("content", "demo_key")}
            self.register_media(content=record["content"], practitioner_key=record["demo_key"],
                                require_known_key=False, **fields)
            keys[record["title"]] = record["demo_key"]
        self.mine_pending()
        first = SAMPLE_RECORDS[0]
        self.commit(fingerprint(first["content"]), "Practitioner", first["demo_key"], "Translation",
                    "Narration transcribed and translated into English (fictional sample).")
        self.mine_pending()
        return keys

    def all_transactions(self):
        for block in self.chain:
            yield from block.transactions
        yield from self.pending

    def is_registered(self, fp):
        """True if this fingerprint is already on the chain or waiting in the pending pool."""
        return any(tx.get("fingerprint") == fp for tx in self.all_transactions())

    def is_known_practitioner(self, pid):
        return any(tx.get("type") == "REGISTER" and tx.get("signer") == pid
                   for tx in self.all_transactions())

    def register_media(self, content, title, ich_element, community, practitioner,
                       media_type, consent, access_tier, licence,
                       practitioner_key=None, require_known_key=True):
        """Fingerprint the content and add a signed REGISTER transaction to the pending pool.

        Returns (tx, new_key). new_key is a freshly generated secret practitioner key, or None
        if an existing key was used. The key itself is never stored; only its public ID is.
        The content itself is never stored. With Anonymous consent the practitioner's
        name is left out entirely, because chain records cannot be deleted later.
        """
        title, community, practitioner = title.strip(), community.strip(), practitioner.strip()
        missing = [name for name, value in
                   [("Title", title), ("Community", community), ("Practitioner name", practitioner)]
                   if not value]
        if missing:
            raise ValueError(f"Required field(s) empty: {', '.join(missing)}.")
        if not content:
            raise ValueError("Upload a file or paste some text to fingerprint.")
        for value, allowed, label in [(ich_element, ICH_ELEMENTS, "ICH element"),
                                      (media_type, MEDIA_TYPES, "Media type"),
                                      (consent, CONSENT_TYPES, "Consent type"),
                                      (access_tier, ACCESS_TIERS, "Access tier")]:
            if value not in allowed:
                raise ValueError(f"{label} must be one of: {', '.join(allowed)}.")

        new_key = None
        key = (practitioner_key or "").strip()
        if key:
            if require_known_key and not self.is_known_practitioner(public_id(key)):
                raise ValueError("Unknown practitioner key. Leave the key empty to get a new one.")
        else:
            key = new_key = new_practitioner_key()

        fp = fingerprint(content)
        if self.is_registered(fp):
            raise ValueError(f"This content is already registered (fingerprint {fp[:16]}...).")

        tx = {
            "type": "REGISTER",
            "timestamp": now_iso(),
            "fingerprint": fp,
            "content_id": content_id(fp),
            "title": title,
            "ich_element": ich_element,
            "community": community,
            "media_type": media_type,
            "consent": consent,
            "access_tier": access_tier,
            "licence": licence.strip(),
            "signer": public_id(key),
        }
        if consent != "Anonymous":
            tx["practitioner"] = practitioner
        sign(tx, key)
        self.pending.append(tx)
        return tx, new_key

    # --- Consent and access control ---
    # Records are never overwritten. A record's current state is worked out by
    # replaying every mined block from the genesis block onwards. Transactions still
    # in the pending pool take effect only once they are mined.

    def replay(self):
        """Return {fingerprint: current state} built from the mined chain, oldest block first."""
        states = {}
        for block in self.chain:
            for tx in block.transactions:
                kind, fp = tx.get("type"), tx.get("fingerprint")
                if kind == "REGISTER":
                    state = {k: v for k, v in tx.items()
                             if k not in ("type", "timestamp", "signature", "signature_alg", "signer")}
                    state.update(registered_at=tx["timestamp"], registered_in_block=block.index,
                                 practitioner_id=tx.get("signer"), revoked=False, history=[],
                                 events=[])
                    states[fp] = state
                if fp not in states:
                    continue
                state = states[fp]
                state["events"].append({"block": block.index, "tx": tx})
                # Only UPDATEs signed by the record's own practitioner change its state.
                if kind == "UPDATE" and tx.get("signer") == state["practitioner_id"]:
                    if "access_tier" in tx:
                        state["access_tier"] = tx["access_tier"]
                    if "revoked" in tx:
                        state["revoked"] = tx["revoked"]
                    state["history"].append(f"Block {block.index}: {tx['change']}")
        return states

    def record_state(self, fp):
        state = self.replay().get(fp)
        if state is None:
            raise ValueError("No mined record has this fingerprint. Mine pending registrations first.")
        return state

    @staticmethod
    def key_matches(state, key):
        return bool(key and key.strip()) and public_id(key) == state["practitioner_id"]

    @staticmethod
    def decide(state, role, key=None):
        """Return (granted, reason) for this role, optional key and the record's current state."""
        if role not in ROLES:
            raise ValueError(f"Role must be one of: {', '.join(ROLES)}.")
        if state["revoked"]:
            if role in REVOKED_ROLES and Registry.key_matches(state, key):
                return True, "Consent is revoked, but the practitioner key for this record was verified."
            if role in REVOKED_ROLES:
                return False, "Consent has been revoked. Opening it needs this record's practitioner key."
            return False, "Consent has been revoked. Only the practitioner can open this record."
        tier = state["access_tier"]
        if role in ACCESS_RULES[tier]:
            return True, f"The '{tier}' tier allows {role}."
        allowed = ", ".join(ACCESS_RULES[tier])
        return False, f"The '{tier}' tier is limited to: {allowed}."

    def request_access(self, fp, role, key=None):
        """Decide access and log the decision as an ACCESS transaction in the pending pool."""
        state = self.record_state(fp)
        granted, reason = self.decide(state, role, key)
        tx = {
            "type": "ACCESS",
            "timestamp": now_iso(),
            "fingerprint": fp,
            "role": role,
            "practitioner_key_verified": self.key_matches(state, key),
            "decision": "GRANTED" if granted else "DENIED",
            "reason": reason,
        }
        self.pending.append(tx)
        return tx

    def _require_practitioner(self, state, role, key, action):
        if role != "Practitioner":
            raise PermissionError(f"Only the practitioner can {action}.")
        if not self.key_matches(state, key):
            raise PermissionError(f"To {action}, enter this record's practitioner key on the Access & consent page.")

    def update_record(self, fp, role, key, access_tier=None, revoked=None):
        """Practitioner-only change of access tier or consent, logged as a signed UPDATE transaction."""
        state = self.record_state(fp)
        self._require_practitioner(state, role, key, "change access or consent")
        tx = {"type": "UPDATE", "timestamp": now_iso(), "fingerprint": fp, "role": role}
        changes = []
        if access_tier is not None and access_tier != state["access_tier"]:
            if access_tier not in ACCESS_TIERS:
                raise ValueError(f"Access tier must be one of: {', '.join(ACCESS_TIERS)}.")
            tx["access_tier"] = access_tier
            changes.append(f"access tier {state['access_tier']} -> {access_tier}")
        if revoked is not None and revoked != state["revoked"]:
            tx["revoked"] = revoked
            changes.append("consent revoked" if revoked else "consent restored")
        if not changes:
            raise ValueError("Nothing to change: the record already has these settings.")
        tx["change"] = "; ".join(changes)
        tx["signer"] = state["practitioner_id"]
        sign(tx, key)
        self.pending.append(tx)
        return tx

    def commit(self, fp, role, key, event_type, description, counterparty=""):
        """Practitioner-signed COMMIT recording a later event in the asset's life."""
        state = self.record_state(fp)
        self._require_practitioner(state, role, key, "record a commit")
        if event_type not in COMMIT_TYPES:
            raise ValueError(f"Event type must be one of: {', '.join(COMMIT_TYPES)}.")
        description = description.strip()
        if not description:
            raise ValueError("Describe the event before committing it.")
        tx = {
            "type": "COMMIT",
            "timestamp": now_iso(),
            "fingerprint": fp,
            "content_id": state["content_id"],
            "event_type": event_type,
            "description": description,
            "signer": state["practitioner_id"],
        }
        if counterparty.strip():
            tx["counterparty"] = counterparty.strip()
        sign(tx, key)
        self.pending.append(tx)
        return tx

    # --- Provenance and certificates ---

    def provenance(self, fp):
        """Every event for this asset, oldest first: mined events, then pending ones (block None)."""
        events = list(self.record_state(fp)["events"])
        events += [{"block": None, "tx": tx} for tx in self.pending if tx.get("fingerprint") == fp]
        return events

    def certificate(self, fp, key=None):
        """Data for a certificate of authenticity for a mined asset."""
        state = self.record_state(fp)
        reg_tx = state["events"][0]["tx"]
        block = self.chain[state["registered_in_block"]]
        valid, problems = self.validate()
        block_ok = not any(p.startswith(f"Block {block.index}:") for p in problems)
        if key and key.strip():
            signature_status = ("Verified with the practitioner key (simulated HMAC-SHA256)"
                                if verify_signature(reg_tx, key)
                                else "NOT verified: the key given is not this record's practitioner key")
        else:
            signature_status = ("Signed (simulated HMAC-SHA256). Not verified here: "
                                "verifying needs the practitioner key.")
        return {
            "title": state["title"],
            "practitioner": state.get("practitioner", "Anonymous (name not recorded)"),
            "practitioner_id": state["practitioner_id"],
            "community": state["community"],
            "ich_element": state["ich_element"],
            "media_type": state["media_type"],
            "licence": state["licence"] or "-",
            "consent": state["consent"] + (" (REVOKED)" if state["revoked"] else ""),
            "access_tier": state["access_tier"],
            "content_id": state["content_id"],
            "fingerprint": fp,
            "block_index": block.index,
            "block_hash": block.hash,
            "merkle_root": block.merkle_root,
            "registered_at": state["registered_at"],
            "signature": reg_tx.get("signature", ""),
            "signature_status": signature_status,
            "chain_status": ("VALID" if valid else f"BROKEN ({len(problems)} problem(s) found)")
                            + (f"; block {block.index} checks out" if block_ok
                               else f"; block {block.index} FAILS validation"),
            "events": len(state["events"]),
            "issued_at": now_iso(),
        }

    @staticmethod
    def certificate_html(cert):
        """Self-contained HTML certificate. Every value is escaped."""
        e = {k: html.escape(str(v)) for k, v in cert.items()}
        rows = [
            ("Title", e["title"]), ("Practitioner", e["practitioner"]),
            ("Practitioner public ID", f"<code>{e['practitioner_id']}</code>"),
            ("Community", e["community"]), ("ICH element", e["ich_element"]),
            ("Media type", e["media_type"]), ("Licence", e["licence"]),
            ("Consent", e["consent"]), ("Access tier", e["access_tier"]),
            ("Content ID", f"<code>{e['content_id']}</code>"),
            ("SHA-256 fingerprint", f"<code>{e['fingerprint']}</code>"),
            ("Block", f"#{e['block_index']} &middot; <code>{e['block_hash']}</code>"),
            ("Merkle root", f"<code>{e['merkle_root']}</code>"),
            ("Registered", e["registered_at"]),
            ("Signature", f"<code>{e['signature']}</code>"),
            ("Signature status", e["signature_status"]),
            ("Chain status", e["chain_status"]),
            ("Provenance events", e["events"]),
        ]
        body = "\n".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
        return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Certificate of authenticity: {e['title']}</title>
<style>
 body {{ font-family: Georgia, serif; background:#f4efe6; color:#2b2118; margin:0; padding:24px; }}
 .cert {{ max-width:780px; margin:auto; background:#fffdf8; border:6px double #8a6d3b; padding:32px 40px; }}
 .sim {{ background:#fff3cd; border:1px solid #c9a227; padding:8px 12px; font:14px sans-serif; text-align:center; }}
 h1 {{ text-align:center; font-size:28px; margin:20px 0 4px; letter-spacing:1px; }}
 h2 {{ text-align:center; font-size:16px; font-weight:normal; margin:0 0 24px; color:#6b5536; }}
 table {{ width:100%; border-collapse:collapse; font-size:14px; }}
 th {{ text-align:left; width:30%; padding:6px 8px; vertical-align:top; color:#6b5536; }}
 td {{ padding:6px 8px; word-break:break-all; }}
 tr {{ border-bottom:1px solid #eadfcb; }}
 code {{ font-size:12px; }}
 .foot {{ margin-top:20px; font:12px sans-serif; color:#6b5536; }}
</style></head><body><div class="cert">
<div class="sim"><b>BLOCKCHAIN SIMULATION: not a real blockchain network.</b>
This certificate is a teaching demonstration and has no legal standing.</div>
<h1>Certificate of Authenticity</h1>
<h2>Jejak Warisan &middot; Brunei intangible cultural heritage</h2>
<table>{body}</table>
<p class="foot">Issued {e['issued_at']}. The media file itself is not stored; only its SHA-256
fingerprint and the details above are recorded. Signatures are simulated with HMAC-SHA256
and can only be checked by someone holding the practitioner key.</p>
</div></body></html>"""

    # --- Verification ---

    def verify(self, content):
        """Fingerprint content and look it up. Returns (fingerprint, status, state_or_tx).

        status is "registered" (mined record, current state replayed from the chain),
        "pending" (REGISTER waiting in the pool) or "none".
        """
        if not content:
            raise ValueError("Upload a file or paste some text to verify.")
        fp = fingerprint(content)
        state = self.replay().get(fp)
        if state is not None:
            return fp, "registered", state
        for tx in self.pending:
            if tx.get("type") == "REGISTER" and tx["fingerprint"] == fp:
                return fp, "pending", tx
        return fp, "none", None

    def record_counts(self):
        """Counts of mined records (current replayed state) by ICH element, access tier and consent."""
        states = self.replay().values()
        result = {}
        for field, categories in [("ich_element", ICH_ELEMENTS), ("access_tier", ACCESS_TIERS),
                                  ("consent", CONSENT_TYPES)]:
            result[field] = {c: sum(1 for s in states if s[field] == c) for c in categories}
        result["revoked"] = sum(1 for s in states if s["revoked"])
        result["total"] = len(states)
        return result

    # --- Tamper demo ---

    @property
    def is_tampered(self):
        return self.original_chain is not None

    def tamper(self, block_index, tx_index, field, new_value):
        """Edit a field inside a mined block WITHOUT re-mining or rehashing (demo only)."""
        if block_index < 0 or block_index >= len(self.chain):
            raise ValueError("No block with that index.")
        txs = self.chain[block_index].transactions
        if tx_index < 0 or tx_index >= len(txs):
            raise ValueError("No transaction with that index in this block.")
        if field not in txs[tx_index]:
            raise ValueError(f"Transaction has no field '{field}'.")
        if self.original_chain is None:
            self.original_chain = copy.deepcopy(self.chain)
        old = txs[tx_index][field]
        if isinstance(old, bool):
            new_value = str(new_value).strip().lower() in ("true", "1", "yes")
        txs[tx_index][field] = new_value  # stored hash and Merkle root are deliberately left as they were

    def restore_original(self):
        """Put back the chain as it was before the first tamper. Returns blocks dropped."""
        if self.original_chain is None:
            raise ValueError("Nothing to restore: the chain has not been tampered with.")
        dropped = len(self.chain) - len(self.original_chain)
        self.chain = self.original_chain
        self.original_chain = None
        return max(dropped, 0)

    @property
    def last_block(self):
        return self.chain[-1]

    def add_transaction(self, data):
        data = data.strip()
        if not data:
            raise ValueError("Transaction data cannot be empty.")
        self.pending.append({"data": data, "timestamp": now_iso()})

    def mine_pending(self):
        """Bundle all pending transactions into one new mined block."""
        if not self.pending:
            raise ValueError("There are no pending transactions to mine.")
        block = Block(self.last_block.index + 1, list(self.pending), self.last_block.hash)
        block.mine(self.difficulty)
        self.chain.append(block)
        self.pending = []
        return block

    def validate(self):
        """Return (is_valid, list of problems).

        Checks hashes, links, proof-of-work, Merkle roots, that REGISTER/UPDATE/COMMIT carry a
        simulated signature, and that UPDATE/COMMIT are signed by the record's own practitioner.
        Signatures themselves can only be fully checked with the practitioner key.
        """
        problems = []
        target = "0" * self.difficulty
        owners = {}
        for i, block in enumerate(self.chain):
            if block.hash != block.calculate_hash():
                problems.append(f"Block {block.index}: stored hash does not match its contents.")
            if not block.hash.startswith(target):
                problems.append(f"Block {block.index}: hash does not meet proof-of-work ({target}...).")
            if block.merkle_root != merkle_root(block.transactions):
                problems.append(f"Block {block.index}: Merkle root does not match its transactions.")
            if i == 0:
                if block.previous_hash != GENESIS_PREVIOUS_HASH:
                    problems.append("Genesis block: previous hash is not all zeros.")
            elif block.previous_hash != self.chain[i - 1].hash:
                problems.append(
                    f"Block {block.index}: previous hash does not match block {self.chain[i - 1].index}."
                )
            for t, tx in enumerate(block.transactions):
                kind = tx.get("type")
                if kind not in SIGNED_TYPES:
                    continue
                sig = str(tx.get("signature", ""))
                if tx.get("signature_alg") != SIGNATURE_ALG or len(sig) != 64:
                    problems.append(f"Block {block.index}: transaction #{t} ({kind}) has no valid simulated signature.")
                if kind == "REGISTER":
                    owners[tx.get("fingerprint")] = tx.get("signer")
                elif owners.get(tx.get("fingerprint")) != tx.get("signer"):
                    problems.append(
                        f"Block {block.index}: transaction #{t} ({kind}) is not signed by the record's practitioner."
                    )
        return not problems, problems
