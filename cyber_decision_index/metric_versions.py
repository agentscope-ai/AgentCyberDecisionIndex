"""Stable metric identifiers, independent of the toolkit and frozen suite."""

LEGACY_POLICY = "v0.3-zero-missing-units"
R1 = "aci-decision-macroap-brier-r1"
R2 = "aci-decision-macroap-brier-r2"
VERSIONS = {"1.0.0": R1, "2.0.0": R2}
VERSION_BY_POLICY = {policy: version for version, policy in VERSIONS.items()}
PUBLISHED = R2
CURRENT_VERSION = VERSION_BY_POLICY[PUBLISHED]


def resolve(value):
    if value in VERSIONS:
        return VERSIONS[value]
    if value in (*VERSIONS.values(), LEGACY_POLICY):
        return value
    raise ValueError(f"Unknown scoring policy {value!r}")
