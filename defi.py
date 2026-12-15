"""
Verus DeFi & Currency Operations Module

Handles currency launches, conversions, sends, liquidity pool monitoring,
and arbitrage detection — all via Verus protocol-level DeFi (no smart contracts).

References:
    - https://docs.verus.io/sendcurrency/#l1-defi
    - https://docs.verus.io/sendcurrency/sendcurrency-examples.html#converting-defi
    - https://docs.verus.io/currencies/#basket-currencies-e-g-liquidity-pools
    - https://docs.verus.io/currencies/launch-currency.html
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from verus_agent.cli_wrapper import VerusCLI, VerusError
from verus_agent.config import DEFAULT_TRADE_THRESHOLD
from verus_agent.currency_review import CurrencyOption, review_currency

logger = logging.getLogger("verus_agent.defi")


def _is_hex(value: Any) -> bool:
    return isinstance(value, str) and len(value) % 2 == 0 and bool(re.fullmatch(r"[A-Fa-f0-9]+", value))


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class CurrencyState:
    """Snapshot of a currency's on-chain state."""
    name: str
    currency_id: str
    supply: float
    reserves: Dict[str, float]  # currency_id → reserve amount
    weights: Dict[str, float]   # currency_id → weight
    prices: Dict[str, float]    # currency_id → implied price vs this currency
    block_height: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversionEstimate:
    """Result of estimateconversion."""
    from_currency: str
    to_currency: str
    input_amount: float
    estimated_output: float
    via: str = ""
    price: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ArbitrageOpportunity:
    """Detected arbitrage opportunity between two baskets."""
    path: List[str]  # e.g. ["VRSC", "Floralis", "tBTC.vETH", "Pure", "VRSC"]
    profit_ratio: float
    estimated_profit: float
    input_amount: float
    conversions: List[ConversionEstimate] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class DeFiOperationResult:
    """Result of a DeFi operation."""
    operation: str
    success: bool
    txid: Optional[str] = None
    opid: Optional[str] = None
    confirmed: bool = False
    error: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# DeFi Manager
# ---------------------------------------------------------------------------

class VerusDeFiManager:
    """
    Manages Verus protocol-level DeFi operations.

    Key principle: Verus DeFi has NO smart contracts. All conversions happen
    at the protocol level with MEV-free pricing — all conversions in the same
    block execute simultaneously at one price in all directions with zero spread.

    Usage::

        cli = VerusCLI(config)
        await cli.initialize()
        defi = VerusDeFiManager(cli, destination_address="RYPb...")

        # Get basket state
        state = await defi.get_currency_state("Floralis")

        # Estimate a conversion
        est = await defi.estimate_conversion("VRSC", "tBTC.vETH", 10.0, via="Floralis")

        # Execute a conversion
        result = await defi.convert("VRSC", "tBTC.vETH", 10.0, via="Floralis")
    """

    def __init__(
        self,
        cli: VerusCLI,
        destination_address: str = "",
        trade_threshold: float = DEFAULT_TRADE_THRESHOLD,
    ):
        self.cli = cli
        self.destination_address = destination_address
        self.trade_threshold = trade_threshold
        self._state_cache: Dict[str, CurrencyState] = {}

    # ------------------------------------------------------------------
    # Currency state
    # ------------------------------------------------------------------

    async def get_currency_state(self, currency_name: str) -> CurrencyState:
        """Fetch the current on-chain state of a currency (reserves, weights, supply)."""
        raw = await self.cli.getcurrencystate(currency_name)

        # Handle both array and dict responses
        state_data = raw[0] if isinstance(raw, list) else raw
        cs = state_data.get("currencystate", state_data)

        reserves_map = {}
        weights_map = {}
        prices_map = {}
        supply = cs.get("supply", 0.0)

        for rc in cs.get("reservecurrencies", []):
            cid = rc["currencyid"]
            reserves_map[cid] = rc["reserves"]
            weights_map[cid] = rc["weight"]
            # Implied price = (reserves / weight) / supply when meaningful
            if rc["weight"] > 0 and supply > 0:
                prices_map[cid] = rc["reserves"] / (rc["weight"] * supply)

        state = CurrencyState(
            name=currency_name,
            currency_id=cs.get("currencyid", ""),
            supply=supply,
            reserves=reserves_map,
            weights=weights_map,
            prices=prices_map,
            block_height=state_data.get("height", 0),
            raw=state_data,
        )

        self._state_cache[currency_name] = state
        return state

    async def get_currency_info(self, currency_name: str) -> Dict[str, Any]:
        """Fetch currency definition (launch parameters, options, etc.)."""
        return await self.cli.getcurrency(currency_name)

    # ------------------------------------------------------------------
    # Conversion estimation
    # ------------------------------------------------------------------

    async def estimate_conversion(
        self,
        from_currency: str,
        to_currency: str,
        amount: float,
        via: str = "",
    ) -> ConversionEstimate:
        """
        Estimate the output of a currency conversion.

        Parameters
        ----------
        from_currency : str
            Source currency name or i-address.
        to_currency : str
            Destination currency name or i-address.
        amount : float
            Amount to convert.
        via : str, optional
            Basket currency to route through (e.g. ``Floralis``).
        """
        if type(amount) not in (float, int) or not math.isfinite(amount) or amount <= 0:
            raise VerusError("The estimate input must be a positive finite amount")
        payload: Dict[str, Any] = {
            "currency": from_currency,
            "convertto": to_currency,
            "amount": amount,
        }
        if via:
            payload["via"] = via

        raw = await self.cli.estimateconversion(payload)
        estimated_out = raw.get("estimatedcurrencyout") if isinstance(raw, dict) else None
        if type(estimated_out) not in (int, float) or not math.isfinite(estimated_out) or estimated_out < 0:
            raise VerusError("Missing or invalid estimatedcurrencyout")

        return ConversionEstimate(
            from_currency=from_currency,
            to_currency=to_currency,
            input_amount=amount,
            estimated_output=estimated_out,
            via=via,
            price=estimated_out / amount if amount > 0 else 0.0,
        )

    # ------------------------------------------------------------------
    # Execute conversions / sends
    # ------------------------------------------------------------------

    async def convert(
        self,
        from_currency: str,
        to_currency: str,
        amount: float,
        via: str = "",
        destination: Optional[str] = None,
        vdxf_tag: Optional[Dict[str, str]] = None,
        poll_interval: float = 5.0,
        max_polls: int = 120,
    ) -> DeFiOperationResult:
        """
        Execute a currency conversion via Verus protocol DeFi.

        All conversions in the same block are MEV-free — solved simultaneously
        at one price in all directions with zero spread.

        Note
        ----
        ``sendcurrency`` returns an operation ID. This method polls
        ``z_getoperationstatus`` and reports success only after terminal
        success yields the actual transaction ID.
        """
        dest = destination or self.destination_address
        if not dest:
            return DeFiOperationResult(
                operation="convert",
                success=False,
                error="No destination address specified",
            )

        output: Dict[str, Any] = {
            "currency": from_currency,
            "address": dest,
            "amount": amount,
            "convertto": to_currency,
        }
        if via:
            output["via"] = via
        if vdxf_tag:
            output["vdxftag"] = vdxf_tag

        try:
            opid = await self.cli.sendcurrency(dest, [output])
            return await self._confirm_sendcurrency(
                operation="convert",
                opid=opid,
                output=output,
                poll_interval=poll_interval,
                max_polls=max_polls,
            )
        except VerusError as exc:
            logger.error("Conversion failed: %s", exc)
            return DeFiOperationResult(
                operation="convert", success=False, error=str(exc),
            )

    async def send_currency(
        self,
        currency: str,
        to_address: str,
        amount: float,
        from_address: Optional[str] = None,
        vdxf_tag: Optional[Dict[str, str]] = None,
        poll_interval: float = 5.0,
        max_polls: int = 120,
    ) -> DeFiOperationResult:
        """Send currency without conversion.

        Note
        ----
        ``sendcurrency`` returns an operation ID. This method polls for a
        terminal status and returns success only with the resulting txid.

        Memos (``memo`` field in outputs) only work when sending to
        z-addresses (``zs...``).  Transparent addresses silently ignore memos.
        """
        sender = from_address or self.destination_address
        if currency.upper() == "VRSC":
            return DeFiOperationResult(
                operation="send",
                success=False,
                error="VRSC Mainnet sends are disabled; use a VRSCTEST currency",
            )
        output: Dict[str, Any] = {
            "currency": currency,
            "address": to_address,
            "amount": amount,
        }
        if vdxf_tag:
            output["vdxftag"] = vdxf_tag

        try:
            opid = await self.cli.sendcurrency(sender, [output])
            return await self._confirm_sendcurrency(
                operation="send",
                opid=opid,
                output=output,
                poll_interval=poll_interval,
                max_polls=max_polls,
            )
        except VerusError as exc:
            logger.error("Send failed: %s", exc)
            return DeFiOperationResult(
                operation="send", success=False, error=str(exc),
            )

    async def _confirm_sendcurrency(
        self,
        *,
        operation: str,
        opid: Any,
        output: Dict[str, Any],
        poll_interval: float,
        max_polls: int,
    ) -> DeFiOperationResult:
        if not isinstance(opid, str) or not opid.strip():
            return DeFiOperationResult(
                operation=operation, success=False, error="Missing operation ID. Reconcile before retry.",
            )
        operation_id = opid
        status = await self.await_opid(
            operation_id,
            poll_interval=poll_interval,
            max_polls=max_polls,
        )
        terminal = status.get("status")
        result = status.get("result") if isinstance(status.get("result"), dict) else {}
        txid = result.get("txid")
        if terminal != "success" or not _is_hex(txid) or len(txid) != 64:
            return DeFiOperationResult(
                operation=operation,
                success=False,
                opid=operation_id,
                confirmed=False,
                error="Operation failed or has no verified transaction ID. Reconcile before retry.",
                data={"output": output, "operation_status": terminal},
            )
        return DeFiOperationResult(
            operation=operation,
            success=True,
            txid=txid,
            opid=operation_id,
            confirmed=True,
            data={"output": output, "operation_status": terminal},
        )

    # ------------------------------------------------------------------
    # Opid tracking helper
    # ------------------------------------------------------------------

    async def await_opid(
        self, opid: str, poll_interval: float = 5.0, max_polls: int = 120
    ) -> Dict[str, Any]:
        """
        Poll ``z_getoperationstatus`` until *opid* resolves or times out.

        Parameters
        ----------
        opid : str
            Operation ID returned by ``sendcurrency`` or ``z_sendmany``.
        poll_interval : float
            Seconds between polls (default 5s).
        max_polls : int
            Maximum number of polls before giving up (default 120 = 10 min).

        Returns
        -------
        dict
            The final operation status dict.  On success it contains
            ``{"status": "success", "result": {"txid": "..."}, ...}``.
        """
        return await self.cli.await_operation(opid, poll_interval=poll_interval, max_polls=max_polls)

    # ------------------------------------------------------------------
    # Currency launch
    # ------------------------------------------------------------------

    async def launch_currency(
        self, definition: Dict[str, Any]
    ) -> DeFiOperationResult:
        """Low-level prototype only. Task activation and RPC grants remain blocked.

        The v1.3.0-1 builder returns tx and hex, potentially partially signed.
        A local transaction ID alone cannot establish broadcast or confirmation.
        """
        try:
            review = review_currency(definition)
            if review["errors"]:
                return DeFiOperationResult(
                    operation="launch_currency", success=False,
                    error=" ".join(review["errors"]), data={"review": review},
                )
            raw = await self.cli.definecurrency(definition)
            hex_tx = raw.get("hex") if isinstance(raw, dict) else None
            if not _is_hex(hex_tx):
                return DeFiOperationResult(
                    operation="launch_currency", success=False, error="Missing valid definition hex",
                )

            signed = (await self.cli.call("signrawtransaction", [hex_tx])).result
            if not (isinstance(signed, dict) and signed.get("complete") is True
                    and _is_hex(signed.get("hex"))):
                return DeFiOperationResult(
                    operation="launch_currency", success=False, error="Incomplete definition signature",
                )
            txid = (await self.cli.call("sendrawtransaction", [signed["hex"]])).result
            if not _is_hex(txid) or len(txid) != 64:
                return DeFiOperationResult(
                    operation="launch_currency", success=False,
                    error="Unverified broadcast outcome. Reconcile before retry.",
                )
            return DeFiOperationResult(
                operation="launch_currency", success=True, txid=txid, confirmed=False,
            )
        except (VerusError, ValueError):
            return DeFiOperationResult(
                operation="launch_currency", success=False, error="Currency definition failed review or dispatch",
            )

    # ------------------------------------------------------------------
    # Arbitrage detection
    # ------------------------------------------------------------------

    async def detect_arbitrage(
        self,
        currency_a: str,
        currency_b: str,
        basket_1: str,
        basket_2: str,
        amount: float,
    ) -> Optional[ArbitrageOpportunity]:
        """
        Detect arbitrage opportunity between two baskets.

        Checks circular path: currency_a → basket_1 → currency_b → basket_2 → currency_a
        """
        try:
            # Forward: A → B via basket_1
            est_forward = await self.estimate_conversion(
                currency_a, currency_b, amount, via=basket_1
            )

            # Return: B → A via basket_2
            est_return = await self.estimate_conversion(
                currency_b, currency_a, est_forward.estimated_output, via=basket_2
            )

            profit_ratio = est_return.estimated_output / amount if amount > 0 else 0
            profit = est_return.estimated_output - amount

            if profit_ratio >= self.trade_threshold:
                opp = ArbitrageOpportunity(
                    path=[currency_a, basket_1, currency_b, basket_2, currency_a],
                    profit_ratio=profit_ratio,
                    estimated_profit=profit,
                    input_amount=amount,
                    conversions=[est_forward, est_return],
                )
                logger.info(
                    "Arbitrage found: profit=%.6f %s (ratio=%.4f)",
                    profit, currency_a, profit_ratio,
                )
                return opp

            return None

        except VerusError as exc:
            logger.warning("Arbitrage detection error: %s", exc)
            return None

    async def execute_arbitrage(
        self,
        opportunity: ArbitrageOpportunity,
        destination: Optional[str] = None,
    ) -> List[DeFiOperationResult]:
        """Execute both legs of an arbitrage opportunity."""
        results = []
        for conv in opportunity.conversions:
            result = await self.convert(
                from_currency=conv.from_currency,
                to_currency=conv.to_currency,
                amount=conv.input_amount,
                via=conv.via,
                destination=destination,
            )
            results.append(result)
            if not result.success:
                logger.error("Arbitrage leg failed, aborting remaining legs")
                break
        return results

    # ------------------------------------------------------------------
    # Market monitoring
    # ------------------------------------------------------------------

    async def get_basket_reserves(self, basket_name: str) -> Dict[str, Dict[str, float]]:
        """
        Get the reserve breakdown for a basket currency.

        Returns dict of currency_id → {reserves, weight}.
        """
        state = await self.get_currency_state(basket_name)
        result = {}
        for cid in state.reserves:
            result[cid] = {
                "reserves": state.reserves[cid],
                "weight": state.weights.get(cid, 0.0),
            }
        return result

    async def monitor_mempool(self, filter_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Monitor the memory pool for pending transactions.

        Uses ``getrawmempool`` type filtering introduced in the 1.2.14 release
        line; the runtime floor is maintained separately in config.
        """
        return await self.cli.getrawmempool(verbose=True, filter_type=filter_type)

    # ------------------------------------------------------------------
    # Revenue-Sharing Basket Currency (Phase 4 — Issue #9 §5.1)
    # ------------------------------------------------------------------

    async def create_revenue_basket(
        self,
        basket_name: str,
        controller_identity: str,
        reserve_currencies: Optional[List[str]] = None,
        reserve_weights: Optional[List[float]] = None,
        initial_supply: float = 1000.0,
        min_preconvert: float = 10.0,
        max_preconvert: float = 100000.0,
        initial_contributions: Optional[List[float]] = None,
    ) -> DeFiOperationResult:
        """Draft a fractional token. A reserve purchase does not distribute dividends.

        Provide explicit funding per reserve. Never infer contributions from
        preconversion bounds or silently preallocate tokens to a controller.
        The legacy controller_identity argument grants no authority. Resolve
        the controlling ID from the basket name and parent before any launch.
        """
        reserves = ["VRSCTEST"] if reserve_currencies is None else reserve_currencies
        definition = {
            "name": basket_name,
            "options": int(CurrencyOption.FRACTIONAL | CurrencyOption.TOKEN),
            "currencies": reserves,
            "minpreconversion": [min_preconvert] * len(reserves),
            "maxpreconversion": [max_preconvert] * len(reserves),
            "initialsupply": initial_supply,
            "initialcontributions": initial_contributions,
        }
        if reserve_weights is not None:
            definition["weights"] = reserve_weights
        return await self.launch_currency(definition)

    async def distribute_revenue(
        self,
        basket_name: str,
        amount: float,
        from_address: str,
        currency: str = "VRSCTEST",
    ) -> DeFiOperationResult:
        """Propose a conversion back to the sender. No payout to holders is guaranteed."""
        return await self.convert(
            from_currency=currency,
            to_currency=basket_name,
            amount=amount,
            destination=from_address,  # tokens go back to sender
        )

    # ------------------------------------------------------------------
    # PBaaS Chain Prototype (Phase 4 — Issue #9 §5.2)
    # ------------------------------------------------------------------

    async def define_pbaas_chain(
        self,
        chain_name: str = "ExampleChain",
        controller_identity: str = "",
        id_registration_fees: float = 10.0,
        id_referral_levels: int = 3,
        block_time: int = 60,
        initial_supply: float = 0.0,
        reserve_currencies: Optional[List[str]] = None,
        reserve_weights: Optional[List[float]] = None,
        era_options: Optional[Dict[str, Any]] = None,
        startup_nodes: Optional[List[Dict[str, str]]] = None,
        conversions: Optional[List[float]] = None,
        notaries: Optional[List[str]] = None,
        min_notaries_confirm: Optional[int] = None,
    ) -> DeFiOperationResult:
        """Draft a native PBaaS chain with permissionless ID issuance and referrals.

        A fractional converter needs its own definition. This prototype does
        not model a co-launch or grant authority to submit a definition.
        """
        if reserve_weights is not None:
            return DeFiOperationResult(
                operation="define_pbaas_chain", success=False,
                error="Place fractional weights on a separate converter token.",
            )
        if bool(reserve_currencies) != bool(conversions):
            return DeFiOperationResult(
                operation="define_pbaas_chain", success=False,
                error="Supply currencies and explicit fixed conversion rates together.",
            )
        if initial_supply < 0 or (initial_supply and not controller_identity):
            return DeFiOperationResult(
                operation="define_pbaas_chain", success=False,
                error="Preallocation requires a positive amount and an explicit recipient.",
            )
        definition: Dict[str, Any] = {
            "name": chain_name,
            "options": int(CurrencyOption.PBAAS | CurrencyOption.ID_REFERRALS),
            "eras": [era_options if era_options is not None else
                     {"reward": 0, "decay": 0, "halving": 0, "eraend": 0}],
            "nodes": startup_nodes or [],
            "idregistrationfees": id_registration_fees,
            "idreferrallevels": id_referral_levels,
            "blocktime": block_time,
        }
        if reserve_currencies:
            definition["currencies"] = reserve_currencies
            definition["conversions"] = conversions
        if notaries:
            definition.update(notaries=notaries, minnotariesconfirm=min_notaries_confirm)
        if initial_supply:
            definition["preallocations"] = [{controller_identity: initial_supply}]
        return await self.launch_currency(definition)

    async def get_pbaas_chain_info(self, chain_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a PBaaS chain, including its connection status.

        Returns the full ``getcurrency`` result or None if not found.
        """
        try:
            if hasattr(self.cli, "execute"):
                resp = await self.cli.execute("getcurrency", chain_name)
                return resp.get("result")
            return await self.cli.getcurrency(chain_name)
        except VerusError:
            return None
