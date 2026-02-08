from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import MappingRule
from app.models.pydantic_schemas import MappingRuleCreate, MappingRuleUpdate, MappingRuleOut

router = APIRouter()


@router.get("/", response_model=list[MappingRuleOut])
def list_rules(active_only: bool = True, db: Session = Depends(get_db)):
    q = db.query(MappingRule)
    if active_only:
        q = q.filter(MappingRule.is_active.is_(True))
    return q.order_by(MappingRule.priority.desc()).all()


@router.post("/", response_model=MappingRuleOut, status_code=201)
def create_rule(payload: MappingRuleCreate, db: Session = Depends(get_db)):
    rule = MappingRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/{rule_id}", response_model=MappingRuleOut)
def update_rule(rule_id: int, payload: MappingRuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(MappingRule).get(rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rule, k, v)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(MappingRule).get(rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    db.delete(rule)
    db.commit()
