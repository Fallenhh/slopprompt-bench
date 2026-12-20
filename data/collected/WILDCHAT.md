# WildChat user follow-ups

These are 165 verbatim user messages from 50 distinct conversation prefixes in [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M), collected by Zhao et al. ([ICLR 2024 paper](https://openreview.net/forum?id=Bl8u7ZRlbM)). The upstream dataset is available under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). This extract contains information from WildChat-1M. Upstream [snapshot](https://huggingface.co/datasets/allenai/WildChat-1M/tree/f12f35c1a0a6084770f68fa40a6167d36b1984e1/data) and split are fixed for reproducibility.

## Reading the sample

[The JSONL file](wildchat_user_turns.jsonl) has one record per conversation. Each row includes its dataset, split, zero-based row index, source API link and original conversation hash. Each user turn includes its zero-based index in the source conversation, **including** intervening assistant messages in the numbering. Spelling, punctuation, language switches and whitespace are unchanged. Assistant responses, later turns and user metadata are omitted. For references like “that one,” inspect the linked source for the preceding assistant reply. The last sampled turn may be in the middle of the original chat.

## Selection

Screened rows 0–3999 and 10000–19999 of the train split via the public Hugging Face rows API. The two windows targeted short English-tagged conversations with at least two and three user turns respectively. We excluded rows flagged toxic or redacted and truncated cells. We searched follow-ups for cues including “I meant”, “instead”, “only”, “still” and “without”, then reviewed candidate user turns for corrections, changes of scope, or unresolved constraints. There are 34 samples with at least three user turns. This is a purposive sample. It does not measure prevalence or model accuracy. The source role is evidence of a user submission, not a guarantee of human authorship.

No synthetic prompts, clean twins, difficulty labels, inferred answers or scores have been added. These records are separate from the 215-entry collection and from the paired evaluation. Do not concatenate the user turns into a single message or assume the logged assistant response is correct.

## Verification

To compare every selected turn and index to the pinned first Parquet shard, run the optional verifier with PyArrow. It downloads about 230 MB into a temporary file. A local copy can be supplied with `--parquet PATH`. The benchmark itself has no new dependency.

```sh
uv run --no-project --with pyarrow python scripts/verify_wildchat.py
```
