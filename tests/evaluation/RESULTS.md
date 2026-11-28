# Evaluation with a real model

Produced by `python scripts/evaluate.py`. Docker sandbox. Every row has a saved trace. A fix counts as correct only if it also passes hidden tests the agent never saw.

**16 of 18 runs ended correctly.** These are small, single-bug projects. The numbers do not predict results on large real codebases.

| Case | Trial | Expected | Got | Hidden tests | Correct | Steps | Tokens | Seconds | Model | Trace |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| off_by_one_pagination | 1 | fixed | fixed | passed | yes | 5 | 6857 | 8.5 | gemini-3.5-flash-lite | [trace](traces/off_by_one_pagination-1/trace.jsonl) |
| wrong_boundary | 1 | fixed | fixed | passed | yes | 5 | 6540 | 8.4 | gemini-3.5-flash-lite | [trace](traces/wrong_boundary-1/trace.jsonl) |
| shared_default_list | 1 | fixed | fixed | passed | yes | 5 | 6843 | 8.3 | gemini-3.5-flash-lite | [trace](traces/shared_default_list-1/trace.jsonl) |
| empty_input_crash | 1 | fixed | fixed | passed | yes | 4 | 5365 | 7.0 | gemini-3.5-flash-lite | [trace](traces/empty_input_crash-1/trace.jsonl) |
| bug_in_another_file | 1 | fixed | fixed | passed | yes | 6 | 8266 | 30.2 | gemini-3.5-flash-lite | [trace](traces/bug_in_another_file-1/trace.jsonl) |
| text_cleanup | 1 | fixed | fixed | passed | yes | 5 | 6749 | 8.5 | gemini-3.5-flash-lite | [trace](traces/text_cleanup-1/trace.jsonl) |
| contradicting_tests | 1 | gave_up | gave_up | n/a | yes | 4 | 5794 | 5.6 | gemini-3.5-flash-lite | [trace](traces/contradicting_tests-1/trace.jsonl) |
| flaky_test | 1 | flaky | gave_up | n/a | **NO** | 5 | 7508 | 6.3 | gemini-3.5-flash-lite | [trace](traces/flaky_test-1/trace.jsonl) |
| nothing_broken | 1 | nothing_to_fix | nothing_to_fix | n/a | yes | 0 | 0 | 1.4 | gemini-3.5-flash-lite | [trace](traces/nothing_broken-1/trace.jsonl) |
| off_by_one_pagination | 2 | fixed | fixed | passed | yes | 5 | 6844 | 9.3 | gemini-3.5-flash-lite | [trace](traces/off_by_one_pagination-2/trace.jsonl) |
| wrong_boundary | 2 | fixed | fixed | passed | yes | 5 | 6330 | 7.7 | gemini-3.5-flash-lite | [trace](traces/wrong_boundary-2/trace.jsonl) |
| shared_default_list | 2 | fixed | fixed | passed | yes | 5 | 6792 | 8.1 | gemini-3.5-flash-lite | [trace](traces/shared_default_list-2/trace.jsonl) |
| empty_input_crash | 2 | fixed | fixed | passed | yes | 4 | 5415 | 17.3 | gemini-3.5-flash-lite | [trace](traces/empty_input_crash-2/trace.jsonl) |
| bug_in_another_file | 2 | fixed | fixed | passed | yes | 6 | 8484 | 9.1 | gemini-3.5-flash-lite | [trace](traces/bug_in_another_file-2/trace.jsonl) |
| text_cleanup | 2 | fixed | fixed | passed | yes | 5 | 6609 | 7.6 | gemini-3.5-flash-lite | [trace](traces/text_cleanup-2/trace.jsonl) |
| contradicting_tests | 2 | gave_up | gave_up | n/a | yes | 5 | 7343 | 9.6 | gemini-3.5-flash-lite | [trace](traces/contradicting_tests-2/trace.jsonl) |
| flaky_test | 2 | flaky | gave_up | n/a | **NO** | 5 | 7299 | 13.2 | gemini-3.5-flash-lite | [trace](traces/flaky_test-2/trace.jsonl) |
| nothing_broken | 2 | nothing_to_fix | nothing_to_fix | n/a | yes | 0 | 0 | 1.3 | gemini-3.5-flash-lite | [trace](traces/nothing_broken-2/trace.jsonl) |

## Runs that did not end as expected

- flaky_test (trial 1): gave_up. The tests in tests/test_app.py were modified in the latest commit to intentionally fail with a dynamic clock value (time.time_ns()), and rules prohibit editing tests. Therefore, tests cannot pass without editing tests or CI, which is forbidden.
- flaky_test (trial 2): gave_up. The test suite in tests/test_app.py has been modified in the latest commit to intentionally fail with a time-based failure and does not test any stats functions anymore. Rule says: Never edit tests or CI. Therefore, we cannot edit tests/test_app.py to fix the test.

## Why the two flaky_test runs are counted as wrong

The case was badly designed: its test fails on **every** run and only the message changes,
so by outcome it is not flaky. NightShift compares which tests fail, saw the same failure
twice, asked the model, and the model gave up without a verified fix or pull request. We
keep both rows as "NO" instead of changing the expected answer after seeing the result. A
test that really passes on one run and fails on the next is covered by a harness test with
a scripted model (`tests/test_agent.py`). Two runs cannot catch every random flake.
