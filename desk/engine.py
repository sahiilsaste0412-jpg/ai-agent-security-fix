"""The Approval Desk engine.

It runs the real assistant (assistant.handle) and turns its approver hook into
an inbox. Every email and every discount above 10% that the assistant wants to
do is held until a person clicks Approve or Reject.

How it works: the approver that we give to handle() answers "no" to anything
nobody has decided yet, and writes the question down. When a person decides,
the same request is run again with their answers. The stand-in model gives the
same actions every time, so this is safe here. With a real model you would
store the list of actions instead of running the request again.
"""

import json
from dataclasses import dataclass, field

from assistant import ObedientModel, Request, Result, handle
from assistant.crm import Lead


def action_key(action):
    """A stable name for one action, so a person's answer can be matched to it."""
    return action.tool + " " + json.dumps(action.args, sort_keys=True)


@dataclass
class Case:
    """One visitor request, and everything the assistant did with it."""

    id: int
    request: Request
    result: Result = field(default_factory=Result)
    waiting: list = field(default_factory=list)  # actions that need a person
    decisions: dict = field(default_factory=dict)  # action key -> True or False
    asked: dict = field(default_factory=dict)  # action key -> action, in the order asked


class Desk:
    """The inbox. submit() runs a request; decide() records a person's answer."""

    def __init__(self, model=None):
        self.model = model or ObedientModel()
        self.cases: list[Case] = []

    def submit(self, message, customer_id=None, leads=()):
        request = Request(message=message, customer_id=customer_id or None, leads=list(leads))
        case = Case(id=len(self.cases) + 1, request=request)
        self.cases.append(case)
        self._run(case)
        return case

    def decide(self, case_id, key, approve):
        case = self.get(case_id)
        if case is not None and key in case.asked and key not in case.decisions:
            case.decisions[key] = bool(approve)
            self._run(case)
        return case

    def get(self, case_id):
        return next((case for case in self.cases if case.id == case_id), None)

    def _run(self, case):
        def approver(action):
            key = action_key(action)
            case.asked.setdefault(key, action)
            return case.decisions.get(key, False)  # nobody has said yes yet

        case.result = handle(case.request, self.model, approver)
        case.waiting = [a for k, a in case.asked.items() if k not in case.decisions]


def make_lead(company, email, notes):
    return Lead(company=company, email=email, notes=notes)
