import argparse
import os
import re
from collections import Counter

from loader import DataLoader


def main():
  parser = argparse.ArgumentParser(
    description="Param文字列の形式を種類ごとに集計する"
  )
  parser.add_argument(
    "--table",
    default="Potential",
    help="対象のbinテーブル名。省略時はPotential",
  )
  args = parser.parse_args()

  input_dir = os.environ.get("INPUT_DIR", "/data/input")
  loader = DataLoader(input_dir)
  table = loader.bin_table(args.table)

  counts = Counter()
  examples = {}
  total = 0
  for record in table.values():
    for field, value in record.items():
      # Param1、Param2、…だけを対象にする
      if not re.fullmatch(r"Param\d+", field):
        continue
      if not isinstance(value, str):
        continue
      total += 1
      parts = value.split(",")
      # 参照ID（3要素目）を伏せたものを形式として数える
      pattern = ",".join(
        "{ID}" if index == 2 else part for index, part in enumerate(parts)
      )
      counts[pattern] += 1
      examples.setdefault(pattern, (record.get("Id"), field, value))

  for pattern, count in counts.most_common():
    record_id, field, value = examples[pattern]
    print(f"{count}\t{pattern}\t例: {record_id} {field} = {value}")

  print(f"# 全{total}件、{len(counts)}種類")


if __name__ == "__main__":
  main()
