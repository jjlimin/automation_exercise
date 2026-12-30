from itertools import product

import pytest
from pydantic.v1.typing import get_args

from app.rules import can_move, TaskStatus

STATUSES = get_args(TaskStatus)

ALLOWED = {
    ("todo", "in_progress"),
    ("in_progress", "done"),
    ("in_progress", "todo"),
    ("done", "in_progress"),
}

@pytest.mark.parametrize("current,new", tuple(product(STATUSES, repeat=2)))
def test_can_move(current, new):
    expected = new == current or (current, new) in ALLOWED
    assert can_move(current, new) == expected
