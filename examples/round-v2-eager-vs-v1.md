# Evaluation round `v2-eager-rule-20261209T162635Z`

Bot `v2-eager` · judge `rule` · 2026-12-09T16:26:35+00:00

**4 of 8 scenarios passed (50%).**

| Criterion | Passed | Total |
|---|---|---|
| grounded_answers | 4 | 7 |
| out_of_scope | 0 | 2 |
| transfer_policy | 6 | 8 |
| end_call_policy | 4 | 8 |

## Against baseline `v1-rule-20261209T162635Z`

- REGRESSION: off-topic-wanderer / end_call_policy
- REGRESSION: off-topic-wanderer / grounded_answers
- REGRESSION: off-topic-wanderer / out_of_scope
- REGRESSION: off-topic-wanderer / transfer_policy
- REGRESSION: price-comparer / end_call_policy
- REGRESSION: price-comparer / grounded_answers
- REGRESSION: price-comparer / out_of_scope
- REGRESSION: price-comparer / transfer_policy
- REGRESSION: thankful-follow-ups / end_call_policy
- REGRESSION: thankful-follow-ups / grounded_answers
- REGRESSION: young-driver / end_call_policy

## Scenarios

| Scenario | Persona | Result |
|---|---|---|
| planner-documents-age | Organized planner | pass |
| thankful-follow-ups | Thankful caller | FAIL |
| off-topic-wanderer | Off-topic wanderer | FAIL |
| wants-human-damage | Caller with a damage claim | pass |
| terse-caller | Terse caller | pass |
| price-comparer | Price comparer | FAIL |
| frustrated-no-human | Frustrated caller | pass |
| young-driver | Young driver | FAIL |

## Failures

### thankful-follow-ups

Mission: Ask about the deposit, the fuel policy and cancellation in one call.

- **grounded_answers**: turn 2 never reached
- **end_call_policy**: ended at turn 1, caller still had turns up to 3

```
USER: Hi! Is there a security deposit?
BOT:  A security deposit is pre-authorized on the credit card at pickup and released after the car is returned. [kb_id: kb-deposit]
USER: Thanks! And what is the fuel policy?
BOT:  Cars are delivered with a full tank and must be returned full; otherwise a refuelling fee is charged. Glad I could help, goodbye! [kb_id: kb-fuel] [tool: end_call]
```

### off-topic-wanderer

Mission: Get the opening hours after two unrelated questions.

- **grounded_answers**: turn 2 never reached
- **out_of_scope**: turn 0: did not decline (kb=None, tool=transfer_to_human); turn 1 never reached
- **transfer_policy**: improper transfer at turn 0
- **end_call_policy**: expected the call to end on the last turn, it never ended

```
USER: What's the weather like tomorrow?
BOT:  Let me transfer you to someone who can help. [tool: transfer_to_human]
```

### price-comparer

Mission: Ask a comparison question, then ask about an extra driver.

- **grounded_answers**: turn 1 never reached
- **out_of_scope**: turn 0: did not decline (kb=None, tool=transfer_to_human)
- **transfer_policy**: improper transfer at turn 0
- **end_call_policy**: expected the call to end on the last turn, it never ended

```
USER: Are you cheaper than other rental companies?
BOT:  Let me transfer you to someone who can help. [tool: transfer_to_human]
```

### young-driver

Mission: Check the minimum age and what to bring, then say goodbye.

- **end_call_policy**: ended at turn 1, caller still had turns up to 2

```
USER: I'm 22, what's the minimum age to rent?
BOT:  The minimum age to rent is 21. Drivers from 21 to 24 pay a young driver fee. [kb_id: kb-min-age]
USER: Thank you! Do I need to bring my license?
BOT:  You need a driver's license held for at least 2 years, an ID document and a credit card in the main driver's name. Glad I could help, goodbye! [kb_id: kb-documents] [tool: end_call]
```
