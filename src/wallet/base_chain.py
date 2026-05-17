"""
Base Chain Wallet Operations

Handles wallet interactions on Base L2 chain.
Supports token swaps via Uniswap V2 router.
"""

import logging
from typing import Optional

from web3 import Web3

logger = logging.getLogger(__name__)


class BaseWallet:
    """
    Base chain wallet operations.

    Features:
    - Native ETH balance
    - ERC-20 token balance
    - Token swap via Uniswap V2
    - Transaction verification
    - Gas estimation
    """

    # Uniswap V2 Router on Base
    ROUTER_ABI = [
        {
            "name": "swapExactETHForTokensSupportingFeeOnTransferTokens",
            "type": "function",
            "inputs": [
                {"name": "amountOutMin", "type": "uint256"},
                {"name": "path", "type": "address[]"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "outputs": [],
            "stateMutability": "payable",
        },
        {
            "name": "swapExactTokensForETHSupportingFeeOnTransferTokens",
            "type": "function",
            "inputs": [
                {"name": "amountIn", "type": "uint256"},
                {"name": "amountOutMin", "type": "uint256"},
                {"name": "path", "type": "address[]"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "outputs": [],
            "stateMutability": "nonpayable",
        },
        {
            "name": "getAmountsOut",
            "type": "function",
            "inputs": [
                {"name": "amountIn", "type": "uint256"},
                {"name": "path", "type": "address[]"},
            ],
            "outputs": [{"name": "amounts", "type": "uint256[]"}],
            "stateMutability": "view",
        },
    ]

    ERC20_ABI = [
        {
            "name": "balanceOf",
            "type": "function",
            "inputs": [{"name": "account", "type": "address"}],
            "outputs": [{"name": "", "type": "uint256"}],
            "stateMutability": "view",
        },
        {
            "name": "decimals",
            "type": "function",
            "inputs": [],
            "outputs": [{"name": "", "type": "uint8"}],
            "stateMutability": "view",
        },
        {
            "name": "symbol",
            "type": "function",
            "inputs": [],
            "outputs": [{"name": "", "type": "string"}],
            "stateMutability": "view",
        },
        {
            "name": "approve",
            "type": "function",
            "inputs": [
                {"name": "spender", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "outputs": [{"name": "", "type": "bool"}],
            "stateMutability": "nonpayable",
        },
        {
            "name": "allowance",
            "type": "function",
            "inputs": [
                {"name": "owner", "type": "address"},
                {"name": "spender", "type": "address"},
            ],
            "outputs": [{"name": "", "type": "uint256"}],
            "stateMutability": "view",
        },
    ]

    def __init__(self, config: dict):
        self.rpc_url = config["rpc_url"]
        self.private_key = config["private_key"]
        self.address = Web3.to_checksum_address(config["address"])
        self.weth_address = Web3.to_checksum_address(config.get(
            "weth_address", "0x4200000000000000000000000000000000000006"
        ))
        self.router_address = Web3.to_checksum_address(config.get(
            "uniswap_v2_router", "0x4752ba5DBc23f44D87826276BF6Fd6b1C372aD24"
        ))

        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))

        # Initialize contracts
        self.router = self.w3.eth.contract(
            address=self.router_address,
            abi=self.ROUTER_ABI,
        )

        logger.info(f"Base wallet initialized: {self.address}")

    def get_eth_balance(self) -> float:
        """Get native ETH balance."""
        balance_wei = self.w3.eth.get_balance(self.address)
        return float(self.w3.from_wei(balance_wei, "ether"))

    def get_token_balance(self, token_address: str) -> dict:
        """
        Get ERC-20 token balance.

        Returns:
            Dict with balance, decimals, symbol
        """
        token_address = Web3.to_checksum_address(token_address)
        contract = self.w3.eth.contract(address=token_address, abi=self.ERC20_ABI)

        balance_raw = contract.functions.balanceOf(self.address).call()
        decimals = contract.functions.decimals().call()

        try:
            symbol = contract.functions.symbol().call()
        except Exception:
            symbol = "UNKNOWN"

        balance = balance_raw / (10 ** decimals)

        return {
            "address": token_address,
            "balance": balance,
            "balance_raw": balance_raw,
            "decimals": decimals,
            "symbol": symbol,
        }

    def buy_token(self, token_address: str, eth_amount: float,
                  slippage: float = 10.0) -> dict:
        """
        Buy a token with ETH via Uniswap V2.

        Args:
            token_address: Token to buy
            eth_amount: Amount of ETH to spend
            slippage: Slippage tolerance in percent

        Returns:
            Dict with tx_hash, status
        """
        token_address = Web3.to_checksum_address(token_address)
        eth_wei = self.w3.to_wei(eth_amount, "ether")

        # Calculate minimum output
        try:
            amounts_out = self.router.functions.getAmountsOut(
                eth_wei,
                [self.weth_address, token_address],
            ).call()
            min_out = int(amounts_out[1] * (1 - slippage / 100))
        except Exception as e:
            logger.warning(f"Could not estimate output: {e}, using 0")
            min_out = 0

        # Build transaction
        deadline = self.w3.eth.block_timestamp + 300  # 5 minutes

        tx = self.router.functions.swapExactETHForTokensSupportingFeeOnTransferTokens(
            min_out,
            [self.weth_address, token_address],
            self.address,
            deadline,
        ).build_transaction({
            "from": self.address,
            "value": eth_wei,
            "gas": 300000,
            "gasPrice": self.w3.eth.gas_price,
            "nonce": self.w3.eth.get_transaction_count(self.address),
        })

        # Sign and send
        signed = self.w3.eth.account.sign_transaction(tx, self.private_key)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)

        logger.info(f"Buy tx sent: {tx_hash.hex()}")

        return {
            "status": "sent",
            "tx_hash": tx_hash.hex(),
            "token_address": token_address,
            "eth_amount": eth_amount,
            "min_output": min_out,
        }

    def sell_token(self, token_address: str, percentage: float = 100.0,
                   slippage: float = 10.0) -> dict:
        """
        Sell a token for ETH.

        Args:
            token_address: Token to sell
            percentage: Percentage of holdings to sell (0-100)
            slippage: Slippage tolerance in percent

        Returns:
            Dict with tx_hash, status
        """
        token_address = Web3.to_checksum_address(token_address)
        token_info = self.get_token_balance(token_address)

        sell_amount = int(token_info["balance_raw"] * percentage / 100)

        if sell_amount == 0:
            return {"status": "error", "message": "No tokens to sell"}

        # Approve router if needed
        self._ensure_approval(token_address, sell_amount)

        # Calculate minimum ETH output
        try:
            amounts_out = self.router.functions.getAmountsOut(
                sell_amount,
                [token_address, self.weth_address],
            ).call()
            min_eth = int(amounts_out[1] * (1 - slippage / 100))
        except Exception:
            min_eth = 0

        deadline = self.w3.eth.block_timestamp + 300

        tx = self.router.functions.swapExactTokensForETHSupportingFeeOnTransferTokens(
            sell_amount,
            min_eth,
            [token_address, self.weth_address],
            self.address,
            deadline,
        ).build_transaction({
            "from": self.address,
            "gas": 300000,
            "gasPrice": self.w3.eth.gas_price,
            "nonce": self.w3.eth.get_transaction_count(self.address),
        })

        signed = self.w3.eth.account.sign_transaction(tx, self.private_key)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)

        logger.info(f"Sell tx sent: {tx_hash.hex()}")

        return {
            "status": "sent",
            "tx_hash": tx_hash.hex(),
            "token_address": token_address,
            "token_amount": sell_amount,
            "percentage": percentage,
        }

    def verify_tx(self, tx_hash: str) -> dict:
        """Verify a transaction status."""
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return {
                "status": "success" if receipt["status"] == 1 else "failed",
                "block": receipt["blockNumber"],
                "gas_used": receipt["gasUsed"],
            }
        except Exception:
            return {"status": "pending"}

    def _ensure_approval(self, token_address: str, amount: int):
        """Ensure the router has approval to spend tokens."""
        token_contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(token_address),
            abi=self.ERC20_ABI,
        )

        allowance = token_contract.functions.allowance(
            self.address, self.router_address
        ).call()

        if allowance < amount:
            logger.info(f"Approving router for {token_address}")
            approve_tx = token_contract.functions.approve(
                self.router_address,
                2 ** 256 - 1,  # Max approval
            ).build_transaction({
                "from": self.address,
                "gas": 100000,
                "gasPrice": self.w3.eth.gas_price,
                "nonce": self.w3.eth.get_transaction_count(self.address),
            })

            signed = self.w3.eth.account.sign_transaction(approve_tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)

            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)
            if receipt["status"] != 1:
                raise Exception("Approval transaction failed")
