"""
Dialogue State Tracking and Session Memory.
Ensures constraints accumulate across turns and are never dropped unexpectedly.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import uuid
from vitalforge.core.schema import ConstraintState
from vitalforge.dialogue.parser import ExtractedCriteria, QueryIntent


@dataclass
class TurnRecord:
    """Audit log of a single conversation turn."""
    turn_number: int
    user_message: str
    extracted_criteria: ExtractedCriteria
    response_summary: Optional[str] = None


class DialogueSession:
    """Manages conversational session state and cumulative constraint memory."""

    def __init__(self, session_id: Optional[str] = None) -> None:
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.state = ConstraintState()
        self.turns: List[TurnRecord] = []

    def process_turn(self, user_utterance: str, criteria: ExtractedCriteria) -> ConstraintState:
        """
        Incorporate new turn into session state.
        Preserves existing constraints unless explicitly overridden or reset.
        """
        turn_num = len(self.turns) + 1
        record = TurnRecord(
            turn_number=turn_num,
            user_message=user_utterance,
            extracted_criteria=criteria,
        )
        self.turns.append(record)
        self.state.raw_query_history.append(user_utterance)

        # Handle Reset
        if criteria.intent == QueryIntent.RESET:
            self.state.reset()
            self.state.intent = "reset"
            return self.state

        self.state.intent = criteria.intent.value

        # Handle clear price bounds request (e.g. 'any price', 'no budget limit')
        if criteria.clear_price_bounds:
            self.state.min_price = None
            self.state.max_price = None

        # Update categories: if new category introduced, update active categories
        if criteria.categories:
            is_new_category = set(criteria.categories) != set(self.state.categories)
            if is_new_category and self.state.categories:
                # Category switch: clear category-specific attributes to prevent cross-contamination
                self.state.required_attributes.clear()
                self.state.brand_preferences.clear()
            self.state.categories = list(criteria.categories)

        # Update price bounds (override previous values if newly provided)
        if criteria.min_price is not None:
            self.state.min_price = criteria.min_price
        if criteria.max_price is not None:
            self.state.max_price = criteria.max_price

        # Update brands
        if criteria.brands:
            for b in criteria.brands:
                if b not in self.state.brand_preferences:
                    self.state.brand_preferences.append(b)

        # Merge required attributes
        if criteria.required_attributes:
            self.state.required_attributes.update(criteria.required_attributes)

        # Update target SKUs if specified
        if criteria.target_skus:
            self.state.target_skus = list(criteria.target_skus)

        return self.state

    def record_turn_response(self, summary: str) -> None:
        """Attach assistant response summary to latest turn record."""
        if self.turns:
            self.turns[-1].response_summary = summary

    def get_summary_of_constraints(self) -> Dict[str, Any]:
        """Return a readable dictionary of active filters."""
        active: Dict[str, Any] = {}
        if self.state.categories:
            active["categories"] = self.state.categories
        if self.state.min_price is not None:
            active["min_price"] = self.state.min_price
        if self.state.max_price is not None:
            active["max_price"] = self.state.max_price
        if self.state.brand_preferences:
            active["brands"] = self.state.brand_preferences
        if self.state.required_attributes:
            active["attributes"] = self.state.required_attributes
        if self.state.target_skus:
            active["target_skus"] = self.state.target_skus
        return active
