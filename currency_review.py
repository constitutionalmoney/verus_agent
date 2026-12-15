"""Offline checks for synthetic VRSCTEST definition drafts. See knowledge/CURRENCY_OPTIONS.md."""

from decimal import Decimal, InvalidOperation
from enum import IntFlag
import re
from typing import Any


class CurrencyOption(IntFlag):
    """CCurrencyDefinition flags in VerusCoin v1.3.0-1, src/pbaas/crosschainrpc.h."""

    FRACTIONAL = 1
    ID_ISSUANCE = 2
    ID_STAKING = 4
    ID_REFERRALS = 8
    ID_REFERRALREQUIRED = 16
    TOKEN = 32
    SINGLECURRENCY = 64
    GATEWAY = 128
    PBAAS = 256
    GATEWAY_CONVERTER = 512
    GATEWAY_NAMECONTROLLER = 1024
    NFT_TOKEN = 2048
    NO_IDS = 4096


PROOFS = {1: "PROOF_PBAASMMR", 2: "PROOF_CHAINID", 3: "PROOF_ETHNOTARIZATION"}
NOTARIZATIONS = {1: "AUTO", 2: "NOTARY_CONFIRM", 3: "NOTARY_CHAINID"}
UNITS = 100_000_000
MAX_RESERVES = 20


def _units(value: Any) -> int:
    """Parse non-negative amounts without float multiplication or rounding."""
    if type(value) not in (str, int, float) or len(str(value)) > 40:
        raise ValueError
    if isinstance(value, str) and not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,8})?", value):
        raise ValueError
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError from None
    if not number.is_finite() or number < 0 or number.as_tuple().exponent < -8 or number >= 10**11:
        raise ValueError
    units = int(number * UNITS)
    if units > 2**63 - 1:
        raise ValueError
    return units


def _names(value: Any) -> bool:
    return (isinstance(value, list)
            and all(isinstance(v, str) and v.strip() == v and v for v in value)
            and len({v.casefold() for v in value}) == len(value))


def _reserves(d: dict, fractional: bool, errors: list[str]) -> None:
    currencies = d.get("currencies", [])
    if not _names(currencies):
        errors.append("Use an ordered list of distinct reserve names.")
        return
    count = len(currencies)
    names = {v.casefold() for v in currencies}
    if "vrsc" in names:
        errors.append("Use VRSCTEST instead of VRSC in Testnet reserve drafts.")
    arrays = {}
    for key in ("weights", "conversions", "minpreconversion", "maxpreconversion", "initialcontributions"):
        if key not in d:
            continue
        if not isinstance(d[key], list) or len(d[key]) != count:
            errors.append(f"{key} must have one entry per currency.")
            continue
        try:
            arrays[key] = [_units(value) for value in d[key]]
        except ValueError:
            errors.append(f"{key} requires nonnegative amounts with at most eight decimals.")
    if any(lo > hi for lo, hi in zip(arrays.get("minpreconversion", []), arrays.get("maxpreconversion", []))):
        errors.append("Minimum preconversion exceeds maximum.")
    if not fractional:
        if "weights" in d or "initialsupply" in d:
            errors.append("Reserve weights and initialsupply belong on a fractional token.")
        return

    for key in ("prelaunchdiscount", "prelaunchcarveout"):
        try:
            if _units(d.get(key, 0)) >= UNITS:
                raise ValueError
        except ValueError:
            errors.append(f"{key} must be at least zero and below one.")
    if not 1 <= count <= MAX_RESERVES:
        errors.append("Fractional tokens need 1 to 20 reserves in the v1.3.0-1 source.")
    if "vrsctest" not in names:
        errors.append("Use the VRSCTEST launch currency by name in this offline review.")
    try:
        if not _units(d.get("initialsupply")):
            raise ValueError
    except ValueError:
        errors.append("Fractional tokens need a positive initialsupply with at most eight decimals.")
    if "conversions" in d:
        errors.append("Omit fixed conversions on a fractional token.")
    if not arrays.get("initialcontributions") or not all(arrays["initialcontributions"]):
        errors.append("Provide positive initialcontributions for every reserve.")
    weights = arrays.get("weights")
    if weights:
        # The parser converts each relative input to int32 units, then normalizes
        # by total weight. The final entry gets the remaining units.
        if min(weights) <= 0 or max(weights) > 2**31 - 1:
            errors.append("Use positive relative weights within signed 32-bit fixed-point range.")
        else:
            total = sum(weights)
            shares = [w * UNITS // total for w in weights[:-1]]
            shares.append(UNITS - sum(shares))
            if min(shares) < UNITS // 20:
                errors.append("Each normalized reserve weight must reach 5% before dilution.")


def review_currency(definition: dict[str, Any]) -> dict[str, Any]:
    """Explain a definition without resolving names, touching a wallet or emitting a transaction."""
    if not isinstance(definition, dict):
        raise ValueError("definition must be an object")
    d = definition
    errors, notes = [], []
    mask = d.get("options")
    if type(mask) is not int or not 0 <= mask <= 0x1FFF:
        raise ValueError("options must be an integer using only the 0x1fff currency flags")
    flags = CurrencyOption(mask)
    proof = d.get("proofprotocol", 1)
    notarization = d.get("notarizationprotocol", 1)
    if type(proof) is not int or proof not in PROOFS:
        raise ValueError("proofprotocol must be 1, 2 or 3")
    if type(notarization) is not int or notarization not in NOTARIZATIONS:
        raise ValueError("notarizationprotocol must be 1, 2 or 3")
    if not isinstance(d.get("name"), str) or not d["name"].strip():
        errors.append("Specify the controlling identity name.")
    if any(isinstance(d.get(k), str) and d[k].strip().casefold() == "vrsc"
           for k in ("parent", "systemid", "launchsystemid")):
        errors.append("Do not target VRSC in a VRSCTEST draft.")
    if not flags & (CurrencyOption.TOKEN | CurrencyOption.GATEWAY | CurrencyOption.PBAAS):
        errors.append("Choose a token, gateway or PBaaS chain for this review.")
    if flags & CurrencyOption.SINGLECURRENCY:
        errors.append("0x40 is reserved in RPC help. Exclude it from new drafts.")
    if flags & CurrencyOption.PBAAS:
        if flags & (CurrencyOption.NO_IDS | CurrencyOption.NFT_TOKEN | CurrencyOption.TOKEN
                    | CurrencyOption.FRACTIONAL | CurrencyOption.GATEWAY):
            errors.append("Keep PBaaS chains separate from tokens, gateways, fractional and ID-disabled currencies.")
        if proof == 2:
            errors.append("Local PBaaS launch does not support PROOF_CHAINID.")
        if not isinstance(d.get("eras"), list) or not d["eras"]:
            errors.append("Include a chain reward schedule even for zero rewards.")
        elif len(d["eras"]) > 3:
            errors.append("Use at most three reward eras to avoid truncation.")
        elif any(not isinstance(era, dict) or type(era.get("reward")) is not int
                 or not 0 <= era["reward"] <= 100_000 * UNITS for era in d["eras"]):
            errors.append("Give each era a nonnegative integer reward up to 100000 coins in base units.")
        block_time = d.get("blocktime", 60)
        if type(block_time) is not int or not 10 <= block_time <= 120:
            errors.append("Use an integer blocktime from 10 to 120 seconds.")
    if flags & (CurrencyOption.PBAAS | CurrencyOption.GATEWAY):
        nodes = d.get("nodes")
        if not isinstance(nodes, list) or not any(
            isinstance(node, dict) and isinstance(node.get("networkaddress"), str)
            and node["networkaddress"].strip() for node in nodes
        ):
            errors.append("A chain or gateway requires initial launch nodes.")
    if flags & CurrencyOption.FRACTIONAL:
        if not flags & CurrencyOption.TOKEN:
            errors.append("Fractional currencies must be tokens.")
        notes.append("Recheck 5% after carve-outs, discounts and preallocations. Verify cleanup and network status.")
    if flags & (CurrencyOption.TOKEN | CurrencyOption.GATEWAY) and d.get("eras"):
        errors.append("Tokens and gateways cannot specify chain rewards.")
    if flags & CurrencyOption.NFT_TOKEN and not flags & CurrencyOption.TOKEN:
        errors.append("Tokenized control requires the token flag.")
    if proof == 3 or flags & (CurrencyOption.GATEWAY | CurrencyOption.GATEWAY_CONVERTER):
        notes.append("Mapping and converter rules require a separate system-specific review.")
    notaries = d.get("notaries", [])
    threshold = d.get("minnotariesconfirm")
    if not _names(notaries) or (notaries and (
        type(threshold) is not int or not len(notaries) // 2 < threshold <= len(notaries)
    )):
        errors.append("Use distinct notaries and an attainable strict majority.")
    elif notarization == 3 and notaries:
        if len(notaries) != 1:
            errors.append("Chain-ID notarization requires a single chain ID when notaries are listed.")
        notes.append("Resolve the listed notary and verify it is the chain ID.")
    _reserves(d, bool(flags & CurrencyOption.FRACTIONAL), errors)

    levels = d.get("idreferrallevels", 3)
    referrals = bool(flags & CurrencyOption.ID_REFERRALS)
    no_ids = bool(flags & (CurrencyOption.NO_IDS | CurrencyOption.NFT_TOKEN))
    if type(levels) is not int or not 0 <= levels <= 5:
        raise ValueError("idreferrallevels must be an integer from 0 to 5")
    if flags & CurrencyOption.ID_REFERRALREQUIRED and not referrals:
        notes.append("Requiring a referral alone does not enable rewards.")
    if no_ids and flags & (CurrencyOption.ID_REFERRALS | CurrencyOption.ID_REFERRALREQUIRED | CurrencyOption.ID_ISSUANCE):
        errors.append("ID-disabled currencies cannot use ID issuance or referral policies.")
    amounts = None
    if "idregistrationfees" in d and not no_ids:
        try:
            full = _units(d["idregistrationfees"])
        except ValueError:
            errors.append("Invalid idregistrationfees amount.")
        else:
            # Independent integer divisions in CCurrencyDefinition. Do not
            # compute the referral reward by subtracting the referred price.
            referred = full * (levels + 1) // (levels + 2) if referrals else full
            amounts = {"full": full, "referred": referred, "discount": full - referred,
                       "per_level": full // (levels + 2) if referrals else 0}
            notes.append("Base units only. Eligibility, pricing currency and actual payouts require chain state.")
    return {
        "flags": [flag.name for flag in CurrencyOption if flag & flags],
        "proof": PROOFS[proof], "notarization": NOTARIZATIONS[notarization],
        "id_fee_units": amounts, "errors": errors, "notes": notes,
        "scope": "Offline VRSCTEST draft checks only. No consensus validation or launch authority.",
        "knowledge_topic": "currency",
    }
