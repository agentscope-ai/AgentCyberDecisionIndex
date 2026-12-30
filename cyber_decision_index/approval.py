"""Local review receipts. Trust keys come from the operator, never from a submission."""

import json
from datetime import datetime, timezone
from hashlib import sha256

from .protocol import identity, protocol
from .scoring import SCORING_POLICY
from .submission import FILES
from .suite import PRIVATE_MANIFEST_SHA256


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def binding(public, submission, config, *, maintainer=False):
    return {
        "policy": "aci-maintainer-public-v4" if maintainer else "aci-public-review-v3",
        "protocol": protocol(),
        "configuration_id": identity(config),
        "scoring_policy": SCORING_POLICY,
        "public": public.fingerprint,
        "heldout_manifest": PRIVATE_MANIFEST_SHA256,
        "evidence": {f: sha256((submission / f).read_bytes()).hexdigest() for f in FILES},
        "operator_config_sha256": sha256(canonical(config)).hexdigest(),
    }


def issue(bound, report, reviewer, signing_key, destination):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import load_pem_private_key

    if not reviewer.strip() or report["next"] != "maintainer_review":
        raise ValueError("A named reviewer and passing Public audit are required")
    key = load_pem_private_key(signing_key.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise TypeError("Expected an Ed25519 signing key")
    payload = {
        "binding": bound,
        "reviewer": reviewer.strip(),
        "approved_utc": datetime.now(timezone.utc).isoformat(),
        "audit_sha256": sha256(canonical(report)).hexdigest(),
        "decision": "approved",
    }
    receipt = {"payload": payload, "signature": key.sign(canonical(payload)).hex()}
    with destination.open("x", encoding="utf-8") as file:
        json.dump(receipt, file, indent=2)
    return payload


def verify(bound, receipt, verification_key):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import load_pem_public_key

    key = load_pem_public_key(verification_key.read_bytes())
    if not isinstance(key, Ed25519PublicKey):
        raise TypeError("Expected a trusted Ed25519 verification key")
    try:
        record = json.loads(receipt.read_bytes())
        payload = record["payload"]
        key.verify(bytes.fromhex(record["signature"]), canonical(payload))
    except (InvalidSignature, TypeError, ValueError, KeyError) as exc:
        raise ValueError("Invalid Public approval signature") from exc
    if payload["decision"] != "approved" or payload["binding"] != bound:
        raise ValueError(
            "Approval does not match this submission, release or maintainer configuration"
        )
    return sha256(canonical(payload)).hexdigest()
