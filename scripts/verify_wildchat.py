"""Check the WildChat user turns against the original Parquet shard, without running any conversations."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

SOURCE = Path(__file__).resolve().parents[1] / "data/collected/wildchat_user_turns.jsonl"
REVISION = "f12f35c1a0a6084770f68fa40a6167d36b1984e1"
SHARD = (
    f"https://huggingface.co/datasets/allenai/WildChat-1M/resolve/{REVISION}/"
    "data/train-00000-of-00014.parquet"
)


def check_shard(records, source):
    import pyarrow.parquet as pq

    wanted = {r["conversation_hash"]: r for r in records}
    if not wanted or len(wanted) != len(records):
        raise ValueError("Empty sample or duplicate conversation hashes")
    if len({r["row_idx"] for r in records}) != len(records):
        raise ValueError("Duplicate source rows")

    columns = ["conversation_hash", "conversation.role", "conversation.content"]
    # Parquet encodes conversations as lists of structs. Select only the two
    # message fields and the identifier, never user location or HTTP headers.
    parquet = pq.ParquetFile(source)
    fields = [parquet.schema.column(i).path for i in range(len(parquet.schema))]
    paths = [path for path in fields if path.replace(".list.element.", ".").replace(".list.item.", ".") in columns]
    if len(paths) != len(columns):
        raise ValueError("Unexpected upstream conversation schema")
    count = 0
    row_idx = -1
    for batch in parquet.iter_batches(batch_size=256, columns=paths):
        for row in batch.to_pylist():
            row_idx += 1
            record = wanted.pop(row["conversation_hash"], None)
            if record is None:
                continue
            if record["row_idx"] != row_idx:
                raise ValueError(f"Row mismatch for {record['id']} at {row_idx}")
            turns = record["user_turns"]
            stop = turns[-1]["message_index"]
            original = [
                {"message_index": i, "content": msg["content"]}
                for i, msg in enumerate(row["conversation"][:stop + 1])
                if msg["role"] == "user"
            ]
            if turns != original:
                raise ValueError(f"Turn mismatch for {record['id']}")
            count += len(turns)
        if not wanted:
            return count
    raise ValueError(f"Missing sources for {[r['id'] for r in wanted.values()]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, help="Use an existing copy of train-00000-of-00014.parquet")
    args = parser.parse_args()
    records = [json.loads(line) for line in SOURCE.read_text(encoding="utf-8").splitlines()]
    if args.parquet:
        count = check_shard(records, args.parquet)
    else:
        with tempfile.TemporaryFile() as tmp:
            with urlopen(SHARD, timeout=120) as response:
                shutil.copyfileobj(response, tmp)
            tmp.seek(0)
            count = check_shard(records, tmp)
    print(f"Matched {count} user messages in {len(records)} conversations at {REVISION}.")


if __name__ == "__main__":
    main()
