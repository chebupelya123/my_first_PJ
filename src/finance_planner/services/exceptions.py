from datetime import date


class TransactionNotFoundError(Exception):
    """Транзакция с указанным id не найдена."""
    def __init__(self, tx_id: int) -> None:
        self.tx_id = tx_id
        super().__init__(f"Transaction {tx_id} not found")

class BudgetAlreadyExistsError(Exception):
    """Бюджет на эту категорию и месяц уже существует."""
    def __init__(self, category: str, month: date) -> None:
        self.category = category
        self.month = month
        super().__init__(f"Budget for {category} in {month:%Y-%m} already exists")


class BudgetNotFoundError(Exception):
    """Бюджет с указанным id не найден."""
    def __init__(self, budget_id: int) -> None:
        self.budget_id = budget_id
        super().__init__(f"Budget {budget_id} not found")

