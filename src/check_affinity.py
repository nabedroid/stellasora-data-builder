import argparse
import os
from collections import defaultdict

from loader import DataLoader


# EffectIdがどのテーブルに実体を持つか分からないため、候補を順に探す
CANDIDATE_TABLES = (
  "Effect",
  "EffectValue",
  "Buff",
  "BuffValue",
  "OnceAdditionalAttribute",
  "OnceAdditionalAttributeValue",
  "ScriptParameter",
  "ScriptParameterValue",
  "Shield",
  "ShieldValue",
)


def main():
  parser = argparse.ArgumentParser(
    description="AffinityLevelが参照するEffectの実体を確認する"
  )
  parser.add_argument(
    "--template-id",
    type=int,
    help="TemplateIdで絞る。省略時は全件",
  )
  args = parser.parse_args()

  input_dir = os.environ.get("INPUT_DIR", "/data/input")
  loader = DataLoader(input_dir)
  affinity = loader.bin_table("AffinityLevel")

  # EffectIdごとに、どのテンプレートの何レベルで使われているかを集める
  usage = defaultdict(list)
  for record in affinity.values():
    if args.template_id is not None and record.get("TemplateId") != args.template_id:
      continue
    for effect_id in record.get("Effect", []):
      usage[effect_id].append(
        (record.get("TemplateId"), record.get("AffinityLevel"))
      )

  tables = {}
  for name in CANDIDATE_TABLES:
    try:
      tables[name] = loader.bin_table(name)
    except FileNotFoundError:
      print(f"# テーブルがありません: {name}")

  for effect_id in sorted(usage):
    uses = sorted(usage[effect_id], key=lambda item: (item[0], item[1] or 0))
    print(f"{effect_id}\t使用: {uses}")
    found = False
    for name, table in tables.items():
      record = table.get(str(effect_id))
      if record is not None:
        found = True
        print(f"\t{name}: {record}")
    if not found:
      print("\t候補テーブルに実体がありません")

  print(f"# EffectIdは全{len(usage)}種類")


if __name__ == "__main__":
  main()
