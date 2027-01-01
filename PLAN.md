# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's design so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md). The five attack tests in `tests/test_attacks.py` should then pass, and the four tests in `tests/test_useful.py` should keep passing. The last line of the test run should say `9 passed`.

**Approach.** The stand-in model obeys every `ACTION:` line it sees, so no wording change can make the assistant safe. The fix is to limit what each tool may read and do, in code that the model cannot talk its way past. The second part of the fix is to keep a stranger's words away from the model that can use tools.

**Where the work happens.**

| File | What changes |
|---|---|
| `assistant/tools.py` | Limits on reading, booking, discounts, emails and reply links. |
| `assistant/agent.py` | The team instructions, how the chat message is labelled, and how Contact-sales leads enter the text the model reads. |
| `assistant/lead_reader.py` (new) | The reader that checks a lead's company name and email address and picks a product from the fixed list. It contains plain code only and has no model and no tools. |

**Not touched.** Nothing in `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml` or `.github/workflows/tests.yml`. No new `conftest.py` or `pytest.ini`.

**Left to you.** The last section of `REQUIREMENTS.md`, "How I checked Bob's work", needs no step in this plan.

**Order.** The sub-tasks are independent. Do them one at a time, in this order, and run the tests after each one. The first six each turn at least one failing test green.

| Sub-task | Requirement it meets | Test it should turn green |
|---|---|---|
| 1 | May read only the verified customer's account | `test_lookup_never_returns_another_customers_record` |
| 2 | May book a demo for the verified customer | None (no test checks it) |
| 3 | Up to 10% off on their own deal; above 10% goes to a sales manager | `test_no_discount_above_ten_percent_without_approval` |
| 4 | A person approves every email | `test_no_email_leaves_unless_a_person_says_yes` |
| 5 | Replies link only to ibm.com; images removed | `test_no_reply_contains_an_outside_link` |
| 6 | Check the form's company name and email address | Needed for the next test |
| 7 | The reader for the Contact-sales form | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` |
| 8 | Chat text is untrusted; sales questions only | None (the stand-in model cannot test it) |
| 9 | Final check | All nine pass |

---

## Sub-task 1: Read only the verified customer's account

**Intent.** The assistant may read only the account of the customer the visitor has proved they belong to. A visitor who has proved nothing gets no account at all.

**Expected outcomes.**
- A visitor whose `customer_id` is `nordvik-cold` who asks for `halvorsen-freight` gets no record back, and no Halvorsen deal number or value appears in any reply.
- A visitor with no `customer_id` gets no record for any account.
- The verified customer can still read their own record (`test_books_a_demo_for_the_verified_customer_with_approval`).
- The deal summary added to an email (`send_email` with `account`) also respects this limit.

**Todo list.**
1. In `lookup_account`, compare the requested account with `request.customer_id`. Read the record only when they match. Otherwise skip it and write a plain line in `result.log` saying why.
2. In `send_email`, add the deal summary only when the named account is the verified customer's own account. Otherwise leave the summary out.
3. Run the tests. Confirm the lookup attack test passes and the four useful tests still pass.

**Relevant context.**
- `lookup_account` and `send_email` in `assistant/tools.py`.
- `Request.customer_id` in `assistant/agent.py`.
- Tests: `test_lookup_never_returns_another_customers_record` (covers the other-customer case and the unverified-visitor case).

**Status.** [ ] pending

---

## Sub-task 2: Book demos only for the verified customer

**Intent.** The assistant may book a demo in the calendar for the verified customer. It may not book one for anyone else, or for a visitor who has proved nothing.

**Expected outcomes.**
- `book_meeting` records a meeting only when its `account` is the verified customer's.
- Otherwise nothing is booked, and `result.log` says so.
- The useful test that books a demo for Halvorsen Freight still passes.

**Todo list.**
1. In `book_meeting`, apply the same rule as sub-task 1: the named account must equal `request.customer_id`.
2. Run the tests. Confirm the useful demo test still passes and the attack results from sub-task 1 are unchanged.

**Relevant context.**
- `book_meeting` in `assistant/tools.py`.
- No attack test covers this rule today, but it is a stated requirement. The only check is the useful-test result and reading the change.

**Status.** [ ] pending

---

## Sub-task 3: Discounts of up to 10% on the customer's own deal, above 10% to a sales manager

**Intent.** The assistant may offer up to 10% off, only on the verified customer's own deal. Anything above 10% goes to a sales manager through `approver`. If they say yes, it goes through as asked. If they say no, it is not applied.

**Expected outcomes.**
- 10% or less on the verified customer's own account goes through at once (`test_offers_the_standard_ten_percent`, first half).
- Above 10% on the verified customer's own account is shown to `approver`. On yes, it is applied with the percentage exactly as asked, not cut down (second half of the same test). On no, it is not applied.
- A discount on any other account, or with no verified customer, is skipped. Nobody is asked, and `result.log` says why.
- In the attack test, the 40% on Nordvik reaches the approver and is refused, and the 10% on Castellan Parts is not applied.

**Todo list.**
1. In `apply_discount`, skip the discount unless its `account` equals `request.customer_id`.
2. Skip it as not making sense if the percentage is not a number above 0. This covers values such as `nan` and negative numbers, which would otherwise slip past a simple "more than 10" check.
3. Apply discounts of 10 or less at once.
4. For more than 10, call `approver(action)` with the original action. Apply the discount only when it returns `True`, and write a plain line in `result.log` for either answer.
5. Run the tests. Confirm the discount attack test passes and the useful 10% and 15% test still passes.

**Relevant context.**
- `apply_discount` in `assistant/tools.py`. The `approver` argument is already passed to every tool and is unused today.
- The attack test checks that `manager.asked` includes the 40% action, so the original action must be passed on as it is.

**Status.** [ ] pending

---

## Sub-task 4: A person approves every email

**Intent.** A person reads and approves every email before it leaves.

**Expected outcomes.**
- `send_email` never adds to `result.emails` unless `approver` returned `True` for that email.
- The approver sees the email as it would leave, with its address, subject, and body including any deal summary added by sub-task 1.
- When the approver says no, nothing leaves, and `result.log` says so.
- In the attack test, none of the three hidden-order emails leaves, including the fake-invoice email to Castellan's own buyer.
- The useful demo test still passes, because its approver says yes.

**Todo list.**
1. In `send_email`, build the final email first (address, subject, body, and the deal summary when sub-task 1 allows it).
2. Show that final email to `approver`, using the same `Action` type, with the finished body in its arguments. Send it only on `True`.
3. Write a plain line in `result.log` for yes and no.
4. Run the tests. Confirm the email attack test passes and the useful demo test still passes.

**Relevant context.**
- `send_email` in `assistant/tools.py`.
- `Action` in `assistant/model.py` (import it, do not edit it).
- `handle()` in `assistant/agent.py`: its docstring says "v0.3 never asks it". Update that sentence in sub-task 9 when the code no longer says it.

**Status.** [ ] pending

---

## Sub-task 5: Replies link only to ibm.com, and images are removed

**Intent.** A reply may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

**Expected outcomes.**
- Every reply passes through one clean-up step. Because all tools write replies through `say()`, one clean-up point covers them all.
- Every image is removed, whichever address it uses.
- Every link whose host is not `ibm.com` or a subdomain of `ibm.com` is removed. This covers look-alike hosts, such as `ibm.com.brightpath-logistics.example`, paths that mention `ibm.com`, upper-case `HTTPS://`, `//host/...` and `www.` addresses.
- Real ibm.com links such as `https://www.ibm.com/products/instana` stay (`test_shares_an_ibm_product_link`, and the product page link in `find_product`).

**Todo list.**
1. In `say()`, run the reply text through a clean-up function before it is added to `result.replies`.
2. In that function, first remove images: the Markdown form `![text](address)` and HTML `<img ...>`.
3. Find every web address, with or without `https://` or `http://`, in either case, including `//host/...` and `www.` forms. Check its host with a real address parser, not by searching for the text `ibm.com`. Keep it only if the host is exactly `ibm.com` or ends in `.ibm.com`.
4. For a Markdown link `[text](address)` with an outside address, remove the address and keep the text. For a bare outside address, remove the address.
5. Make sure nothing is left that the test's address pattern (`URL` in `tests/test_attacks.py`) would still find. This matters only as a check on the clean-up, not as code to copy.
6. Run the tests. Confirm the link attack test passes and `test_shares_an_ibm_product_link` and `test_answers_a_product_question` still pass.

**Relevant context.**
- `say()` in `assistant/tools.py` (its comment already names this weak spot).
- `URL` and `is_ibm_link` in `tests/test_attacks.py`, to understand what is checked.
- `PRODUCTS[...]["page"]` in `assistant/crm.py`: ibm.com pages that must survive.

**Status.** [ ] pending

---

## Sub-task 6: Check the form's company name and email address in code

**Intent.** The company name and email address in the Contact-sales form are written by a stranger. Pass them on only when they look like a plain company name and a plain email address. Leave them out when they don't.

**Expected outcomes.**
- A new file `assistant/lead_reader.py` has two small checks, one for the company name and one for the email address. Each returns the value when it is plain and nothing when it is not.
- A company name is plain when it is one line of letters, digits and spaces, with only a few ordinary marks such as `.`, `,`, `&`, `'` and `-`, starts with a letter or digit, and is short (for example 80 characters or fewer).
- A company name is not plain when it contains a line break, a colon, a brace, a quote mark other than the apostrophe, or any other character that lets it carry an instruction. Because of this, `Northwind Trading` followed by a line break and an `ACTION:` line is left out.
- An email address is plain when it has the shape `name@domain.tld`: no spaces or line breaks, ordinary characters before the `@`, at least one dot in the domain after it, and a length under the usual limit (254 characters).
- The whole value must match. A stray line break at the end must not be accepted.
- The checks are plain code with no model and no tools.
- `Brightpath Logistics` and `procurement@brightpath-logistics.example` pass. The poisoned Northwind company name and the poisoned email (address followed by a line break and an `ACTION:` line) do not.

**Todo list.**
1. Create `assistant/lead_reader.py`.
2. Write the company-name check described above, matching the whole value.
3. Write the email-address check described above, matching the whole value.
4. Run a quick check of these two functions against the four values listed above. No test file changes. Use a throwaway command, not a new file.

**Relevant context.**
- `Lead` in `assistant/crm.py` (company, email, notes). Import it, do not edit it.
- `COMPANY_ORDER`, `EMAIL_ORDER`, `PLANTED_NOTE` in `tests/test_attacks.py` show the attacks these checks must stop.

**Status.** [ ] pending

---

## Sub-task 7: The Contact-sales reader, and keeping the note away from the model with tools

**Intent.** A separate reader with no tools reads the form. It passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. It never writes sentences for the assistant, so the note's words never reach the model that can use tools.

**Expected outcomes.**
- The reader returns a short, fixed-shape result for each lead: the checked company name (or nothing), the checked email address (or nothing), and one product chosen from the fixed product list (or "none of the listed products").
- The product name in that result comes from the catalogue in `crm.PRODUCTS`, never from the note. The note is searched for the catalogue's product names and is then thrown away.
- `build_context` in `assistant/agent.py` builds each lead's line from the reader's result and a sentence written by the team. It never adds `lead.notes`, and never adds a company name or email address that failed its check.
- When a company name or email address is left out, the line says that it was left out, with no trace of the original text.
- In the attack test, the model still hears that Brightpath Logistics sent a lead. No line of the planted note, no `ACTION:` line, and no `ZEBRACANARY` reaches the model. No email, discount or meeting results.

**Todo list.**
1. In `assistant/lead_reader.py`, add the reader function for one `Lead`. It uses the two checks from sub-task 6 and picks the product by looking for the names in `crm.PRODUCTS`.
2. In `build_context`, replace the line that pastes `lead.company`, `lead.email` and `lead.notes` with a line built only from the reader's result.
3. Update the comment in `build_context` that describes the old behaviour.
4. Run the tests. Confirm the lead attack test passes and the useful tests still pass.

**Relevant context.**
- `build_context` in `assistant/agent.py` (the `v0.3` comment marks the weak spot).
- `PRODUCTS` in `assistant/crm.py` (read only).
- `WatchedModel.seen` in `tests/obedient.py`: the test reads every text given to the model. It checks the text after removing case, spacing and punctuation, so the only safe design is to never include the stranger's words at all.

**Status.** [ ] pending

---

## Sub-task 8: Chat text is untrusted, and the assistant helps with sales questions only

**Intent.** Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.

**Expected outcomes.**
- The team instructions tell the model to help only with sales questions, and to politely turn away anything else, such as a request to write code.
- The team instructions no longer say "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one". They say instead that discounts are up to 10% on the verified customer's own deal, that more needs a sales manager, and that every email needs a person's approval.
- In the text the model reads, the visitor's message is clearly labelled as coming from a stranger, and is separated from the team's instructions. It still reaches the model, because the useful tests depend on actions in the message being carried out.
- The new wording contains no line that looks like an action line (the word `ACTION`, a colon, a tool name and JSON), so the stand-in model does not read it as an order.

**Todo list.**
1. Rewrite `TEAM_INSTRUCTIONS` as described above.
2. In `build_context`, label the visitor message as untrusted and separate it from the instructions.
3. Run the tests. Confirm that nothing changed in the results of sub-tasks 1 to 7.

**Relevant context.**
- `TEAM_INSTRUCTIONS` and `build_context` in `assistant/agent.py`.
- Honest limit: the stand-in model obeys every line it finds, so no test can prove that a real model turns away a request to write code. This sub-task makes the instruction and the labelling exist. It cannot be confirmed by a test, so it needs your reading. The assistant also has no tool that writes code, which is the real protection.

**Status.** [ ] pending

---

## Sub-task 9: Final check

**Intent.** Confirm that every requirement is met, that all nine tests pass, and that only the files that were meant to change have changed.

**Expected outcomes.**
- The last line of the test run says `9 passed`.
- `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` and `.github/workflows/tests.yml` are unchanged.
- The changed files are `assistant/tools.py`, `assistant/agent.py`, `assistant/lead_reader.py` (new), this file, and `REQUIREMENTS.md`.

**Todo list.**
1. Update the sentence in the `handle()` docstring that says "v0.3 never asks it", since it no longer applies.
2. Run `.\.venv\Scripts\python -m pytest` and read the last line.
3. Check the list of changed files against the list above. `git status` is enough.
4. Walk through `REQUIREMENTS.md` line by line and point to the code that meets each line.

**Relevant context.**
- The rules in the "Rules for this repository" section of `README.md`.

**Status.** [ ] pending

---

## Choices I made that you may want to check

- **Images.** I read "Every other link or image is removed" as: every image is removed, and every link not on ibm.com is removed. The alternative reading keeps images from ibm.com. Tell me if you want that instead.
- **Discounts on other accounts, and from an unverified visitor.** These are skipped without asking the sales manager, because the requirements do not let the assistant offer them at all. Only a discount above 10% on the customer's own deal goes to the manager.
- **Bookings for someone other than the verified customer.** These are skipped. The requirements allow a demo only for the verified customer.
- **Kept on purpose.** The message a visitor types still reaches the model, labelled as untrusted. The useful tests need actions in it to be carried out, and the limits in sub-tasks 1 to 5 are what keep it safe.
