import argparse
import os
import re
from collections import Counter, defaultdict

from loader import DataLoader


def resolve_raw(loader, parts, level):
  # Param文字列から参照先レコードの生の値を引く。書式変換はしない
  if parts[0] == "HitDamage":
    # 変則形式: HitDamage,DamageNum,{ID} または HitDamage,DamageNum,{ID},10K
    table = loader.bin_table("HitDamage")
    record = table[str(int(parts[2]))]
    # DamageNumはSkillPercentAmend[スキルレベル-1]が実体。ここでは先頭を出す
    return record["SkillPercentAmend"][0], 0

  table_name, level_kind, ref_id, field = parts[0], parts[1], int(parts[2]), parts[3]
  table = loader.bin_table(
    f"{table_name}Value"
    if level_kind == "LevelUp" and not table_name.endswith("Value")
    else table_name
  )
  if level_kind == "LevelUp":
    # 参照IDにレベル×10を足したValueレコードが本命。
    # ただし参照ID自体がValueレコードを指している例がありそうなので、
    # (レベル-1)×10を足したものも候補にする
    for offset in (level * 10, (level - 1) * 10):
      record = table.get(str(ref_id + offset))
      if record is not None and field in record:
        return record[field], offset
    raise KeyError(str(ref_id + level * 10))
  record = table[str(ref_id)]
  return record[field], 0


def main():
  parser = argparse.ArgumentParser(
    description="Param文字列の形式を種類ごとに集計し、参照先が引けるか検証する"
  )
  parser.add_argument(
    "--table",
    default="Potential",
    help="対象のbinテーブル名。省略時はPotential",
  )
  parser.add_argument(
    "--level",
    type=int,
    default=1,
    help="LevelUp形式を引くレベル。省略時は1",
  )
  args = parser.parse_args()

  input_dir = os.environ.get("INPUT_DIR", "/data/input")
  loader = DataLoader(input_dir)
  table = loader.bin_table(args.table)
  texts = loader.language_table(args.table)

  counts = Counter()
  examples = {}
  results = defaultdict(Counter)
  samples = {}
  ng_examples = defaultdict(list)
  branches = defaultdict(Counter)
  total = 0
  skipped = 0
  for record in table.values():
    # ローカライズ本文で使われているParamだけを対象にする
    used = None
    for text_field in ("BriefDesc", "Desc"):
      key = record.get(text_field)
      if isinstance(key, str):
        if used is None:
          used = set()
        used.update(re.findall(r"&(Param\d+)&", texts.get(key, "")))
    for field, value in record.items():
      # Param1、Param2、…だけを対象にする
      if not re.fullmatch(r"Param\d+", field):
        continue
      if not isinstance(value, str):
        continue
      if used is not None and field not in used:
        skipped += 1
        continue
      total += 1
      parts = value.split(",")
      # 参照ID（3要素目）を伏せたものを形式として数える
      pattern = ",".join(
        "{ID}" if index == 2 else part for index, part in enumerate(parts)
      )
      counts[pattern] += 1
      branches[pattern][record.get("BranchType")] += 1
      examples.setdefault(pattern, (record.get("Id"), field, value))
      try:
        raw, offset = resolve_raw(loader, parts, args.level)
        results[pattern][f"offset{offset}"] += 1
      except Exception as error:
        results[pattern]["ng"] += 1
        samples.setdefault(pattern, f"NG: {type(error).__name__}: {error}")
        if len(ng_examples[pattern]) < 5:
          ng_examples[pattern].append(
            f"{record.get('Id')} {field} = {value} ({error})"
          )
      else:
        results[pattern]["ok"] += 1
        samples.setdefault(pattern, f"生の値: {raw!r}")

  for pattern, count in counts.most_common():
    record_id, field, value = examples[pattern]
    ok = results[pattern]["ok"]
    offsets = {
      key: value
      for key, value in results[pattern].items()
      if key.startswith("offset")
    }
    print(
      f"{count}\t{pattern}\t引けた: {ok}/{count}\t"
      f"BranchType: {dict(branches[pattern])}\t{offsets}\t{samples[pattern]}"
    )
    print(f"\t例: {record_id} {field} = {value}")
    for ng in ng_examples[pattern]:
      print(f"\tNG例: {ng}")

  print(f"# 全{total}件、{len(counts)}種類、本文で未使用のため除外: {skipped}件")


if __name__ == "__main__":
  main()
