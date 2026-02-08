"""
Mapping service – applies MappingRule patterns to unmapped transactions.

Supports three match types:
  - "contains"  : case-insensitive substring match
  - "exact"     : case-insensitive exact match
  - "regex"     : Python regex match against description
"""

import re
from typing import Optional
from sqlalchemy.orm import Session

from app.models.schemas import Transaction, MappingRule, TransactionStatus


def _matches(rule: MappingRule, description: str) -> bool:
    desc_lower = description.lower()
    pattern_lower = rule.pattern.lower()

    if rule.match_type == "exact":
        return desc_lower == pattern_lower
    elif rule.match_type == "regex":
        return bool(re.search(rule.pattern, description, re.IGNORECASE))
    else:  # contains
        return pattern_lower in desc_lower


def apply_mapping_rules(db: Session, batch_id: Optional[int] = None) -> int:
    """Apply all active mapping rules to pending transactions.

    Rules are applied in priority order (highest first). Once a transaction
    matches a rule it is marked as 'mapped' and subsequent rules are skipped.
    """
    rules = (
        db.query(MappingRule)
        .filter(MappingRule.is_active.is_(True))
        .order_by(MappingRule.priority.desc())
        .all()
    )

    q = db.query(Transaction).filter(Transaction.status == TransactionStatus.PENDING)
    if batch_id is not None:
        q = q.filter(Transaction.batch_id == batch_id)
    pending = q.all()

    mapped_count = 0
    for txn in pending:
        for rule in rules:
            if _matches(rule, txn.description):
                txn.account_id = rule.account_id
                txn.status = TransactionStatus.MAPPED
                mapped_count += 1
                break

    db.commit()
    return mapped_count
