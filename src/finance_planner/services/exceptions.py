class TransactionNotFoundError(Exception):
    """Транзакция с указанным id не найдена."""
    def __init__(self, tx_id: int) -> None:
        self.tx_id = tx_id
        super().__init__(f"Transaction {tx_id} not found")
