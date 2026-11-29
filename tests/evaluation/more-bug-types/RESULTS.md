# Evaluation with a real model

Produced by `python scripts/evaluate.py`. Docker sandbox. Every row has a saved trace. A fix counts as correct only if it also passes hidden tests the agent never saw.

**10 of 10 runs ended correctly.** These are small, single-bug projects. The numbers do not predict results on large real codebases.

| Case | Trial | Expected | Got | Hidden tests | Correct | Steps | Tokens | Seconds | Model | Trace |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| missing_value | 1 | fixed | fixed | passed | yes | 4 | 5183 | 13.6 | gemini-3.5-flash-lite | [trace](traces/missing_value-1/trace.jsonl) |
| wrong_data_type | 1 | fixed | fixed | passed | yes | 5 | 6641 | 15.2 | gemini-3.5-flash-lite | [trace](traces/wrong_data_type-1/trace.jsonl) |
| date_mistake | 1 | fixed | fixed | passed | yes | 5 | 6970 | 25.7 | gemini-3.5-flash-lite | [trace](traces/date_mistake-1/trace.jsonl) |
| bad_error_handling | 1 | fixed | fixed | passed | yes | 5 | 7105 | 9.3 | gemini-3.5-flash-lite | [trace](traces/bad_error_handling-1/trace.jsonl) |
| wrong_sorting | 1 | fixed | fixed | passed | yes | 4 | 5749 | 15.0 | gemini-3.5-flash-lite | [trace](traces/wrong_sorting-1/trace.jsonl) |
| missing_value | 2 | fixed | fixed | passed | yes | 4 | 5555 | 16.2 | gemini-3.5-flash-lite | [trace](traces/missing_value-2/trace.jsonl) |
| wrong_data_type | 2 | fixed | fixed | passed | yes | 5 | 6648 | 10.5 | gemini-3.5-flash-lite | [trace](traces/wrong_data_type-2/trace.jsonl) |
| date_mistake | 2 | fixed | fixed | passed | yes | 5 | 6968 | 32.7 | gemini-3.5-flash-lite | [trace](traces/date_mistake-2/trace.jsonl) |
| bad_error_handling | 2 | fixed | fixed | passed | yes | 4 | 5559 | 10.2 | gemini-3.5-flash-lite | [trace](traces/bad_error_handling-2/trace.jsonl) |
| wrong_sorting | 2 | fixed | fixed | passed | yes | 5 | 7118 | 28.9 | gemini-3.5-flash-lite | [trace](traces/wrong_sorting-2/trace.jsonl) |
