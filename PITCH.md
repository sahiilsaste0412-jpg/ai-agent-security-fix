# Approval Desk

**An inbox where a sales manager approves the risky things an AI sales assistant wants to do, so the assistant can be fast without being trusted.**

A hypothetical scenario built on a practice repository. Every company, person and deal is invented.

## The problem

A sales assistant that can send email, give discounts and read customer accounts is useful, and dangerous. Anyone who can type into the chat or fill in the Contact-sales form can try to trick it into emailing a secret deal to a stranger or promising 40% off. A stricter instruction does not fix that, because a tricked model obeys the trick.

## What it does

The assistant's safety does not depend on the model behaving. It depends on code around the model:

- It reads only the account of the verified customer.
- It may give up to 10% off on the customer's own deal, and book a demo for them, on its own.
- Every email, and every discount above 10%, waits for a person. Approval Desk is where that person clicks **Approve** or **Reject**, and sees the email exactly as it would leave.
- Images and non-ibm.com links are removed from every reply.
- The Contact-sales form is read by plain code that checks the company name and email address and picks the product from a fixed list. The note's words never reach the model that can use tools.

## Who it is for

- **Sales teams and sales operations** who want to use an AI assistant, but need a person to sign off on money and mail leaving the company.
- **Security and compliance teams** who must show that an AI agent cannot be talked into leaking data or giving away discounts.
- **Anyone building an AI agent with tools**, who needs a pattern for "the agent asks, a person decides".

## What it is worth to them

- **Fewer risky mistakes reach a customer.** The 40% discount and the emailed deal are stopped before they happen, not cleaned up afterwards.
- **Speed where it is safe.** A normal 10% discount or a demo booking needs no human, so the team is not slowed down.
- **Evidence.** Each decision shows who said yes or no and what exactly they approved. That is the record an auditor asks for.
- **Works with any model.** The limits sit outside the model, so switching models does not switch the safety off.

## What is real and what is a prototype

Real: the page runs this repository's actual assistant code, and the nine tests (five attacks, four everyday jobs) pass.

Prototype: it uses the stand-in model from this practice repository, not a real AI model. It keeps cases in memory only. It has no login, so anyone who can open the page can approve. It re-runs a request to apply a decision, which is safe with the stand-in model but should store the action list with a real one. The next upgrade would fix these.

## Run it

```
.\.venv\Scripts\python -m desk.server
```

Then open http://127.0.0.1:8000 and click a one-click demo. There is also a terminal version: `.\.venv\Scripts\python -m desk.demo`.
