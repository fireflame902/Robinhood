"""Broker abstraction: a simulated paper broker, and a stub for live orders.

Live orders are intentionally NOT wired to place trades automatically. The
robinhood-trading MCP server used by this project is a tool the Claude Code
agent calls from within a chat session -- it is not a library a standalone
script can import. RobinhoodLiveBroker exists only to document the intended
call shape; invoking it raises, so a bot run unattended can never submit a
real order. Live orders should go through the agent, with the user
confirming each trade in the moment.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


class Broker(ABC):
    @abstractmethod
    def get_cash(self) -> float: ...

    @abstractmethod
    def get_position(self, symbol: str) -> float: ...

    @abstractmethod
    def buy(self, symbol: str, notional: float, price: float) -> None: ...

    @abstractmethod
    def sell(self, symbol: str, price: float) -> None: ...


@dataclass
class PaperBroker(Broker):
    """Simulated broker with a JSON-persisted ledger. No real orders."""

    state_path: Path
    starting_cash: float = 10_000.0
    cash: float = field(init=False)
    positions: dict = field(init=False)  # symbol -> shares
    history: list = field(init=False)

    def __post_init__(self):
        if self.state_path.exists():
            data = json.loads(self.state_path.read_text())
            self.cash = data["cash"]
            self.positions = data["positions"]
            self.history = data["history"]
        else:
            self.cash = self.starting_cash
            self.positions = {}
            self.history = []
            self._save()

    def _save(self) -> None:
        self.state_path.write_text(json.dumps({
            "cash": self.cash,
            "positions": self.positions,
            "history": self.history,
        }, indent=2, default=str))

    def get_cash(self) -> float:
        return self.cash

    def get_position(self, symbol: str) -> float:
        return self.positions.get(symbol, 0.0)

    def buy(self, symbol: str, notional: float, price: float) -> None:
        notional = min(notional, self.cash)
        shares = notional / price
        self.cash -= notional
        self.positions[symbol] = self.positions.get(symbol, 0.0) + shares
        self.history.append({"action": "BUY", "symbol": symbol, "shares": shares, "price": price})
        self._save()

    def sell(self, symbol: str, price: float) -> None:
        shares = self.positions.get(symbol, 0.0)
        if shares <= 0:
            return
        proceeds = shares * price
        self.cash += proceeds
        self.positions[symbol] = 0.0
        self.history.append({"action": "SELL", "symbol": symbol, "shares": shares, "price": price})
        self._save()


class RobinhoodLiveBroker(Broker):
    """Placeholder. Real orders go through the agent + MCP tool, with the
    user confirming each one -- never called from an unattended loop."""

    def get_cash(self) -> float:
        raise NotImplementedError("live orders go through the Claude agent, not this class")

    def get_position(self, symbol: str) -> float:
        raise NotImplementedError("live orders go through the Claude agent, not this class")

    def buy(self, symbol: str, notional: float, price: float) -> None:
        raise NotImplementedError(
            "live orders go through the Claude agent, not this class. "
            "Ask the agent to place the trade, which it will do only with your explicit confirmation."
        )

    def sell(self, symbol: str, price: float) -> None:
        raise NotImplementedError(
            "live orders go through the Claude agent, not this class. "
            "Ask the agent to place the trade, which it will do only with your explicit confirmation."
        )
