from pydantic.dataclasses import dataclass
from datetime import datetime
from enum import auto

from pydantic import field_validator, model_validator
from monopoly.enums import AutoEnum
from monopoly.statements.transaction import Transaction

class Columns(AutoEnum):
    AMOUNT = auto()
    DATE = auto()
    TIMESTAMP = auto()
    DESCRIPTION = auto()
    BALANCE = auto()
    CATEGORY = auto()
    POLARITY = auto()
    TAGS = auto()


@dataclass
class UnifiedTransaction(Transaction):
    """
    Transaction model with unified columns.
    Extends the base Transaction model to include additional fields for categorization and tagging.
    """
    timestamp: datetime | None = None
    category: str | None = "unclassified"
    tags: tuple[str, ...] | None = ()

    def as_raw_dict(self, *_, show_polarity=False):
        """Return stringified dictionary version of the transaction."""
        items = {
            Columns.DATE.value: self.date,
            Columns.TIMESTAMP.value: self.timestamp.isoformat(" ", "minutes") if self.timestamp else "",
            Columns.DESCRIPTION.value: self.description,
            Columns.AMOUNT.value: str(self.amount),
            Columns.BALANCE.value: str(self.balance),
            Columns.CATEGORY.value: self.category if self.category else "",
            Columns.TAGS.value: ",".join(self.tags) if self.tags else "",
        }
        if show_polarity:
            items[Columns.POLARITY.value] = self.polarity
        return items

    @field_validator("timestamp", mode="before")
    def validate_timestamp(cls, v, values):
        if isinstance(v, str):
            try:
                v = datetime.fromisoformat(v)
            except ValueError:
                raise ValueError(f"Invalid timestamp string: {v}") from None
        elif isinstance(v, datetime):
            return v
        elif v is None:
            return v
        else:
            raise ValueError(f"Invalid timestamp value: {v} of type {type(v)}. Must be str, datetime or None.")


    @field_validator("tags", mode="before")
    def validate_tags(cls, v, values):
        if not v:
            v = tuple()
        return v
    
    @field_validator("category", mode="before")
    def validate_category(cls, v, values):
        if not v:
            v = "unclassified"
        return v
    
    @model_validator(mode="after")
    def check_datetime_consistency(cls, model):
        if model.timestamp:
            date_str = model.timestamp.date().isoformat()
            if model.date != date_str:
                raise ValueError(f"Inconsistent date: {model.date} vs timestamp date: {date_str}")
        return model
    
    @staticmethod
    def write_to_csv(transactions: list["UnifiedTransaction"], file_path: str) -> None:
        import csv

        with open(file_path, mode="w", encoding="utf8", newline='') as csvfile:
            fieldnames = [
                Columns.DATE.value,
                Columns.TIMESTAMP.value,
                Columns.DESCRIPTION.value,
                Columns.AMOUNT.value,
                Columns.BALANCE.value,
                Columns.CATEGORY.value,
                Columns.TAGS.value,
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for transaction in transactions:
                writer.writerow(transaction.as_raw_dict())