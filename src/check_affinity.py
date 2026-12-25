import argparse
import os

from loader import DataLoader


def resolve_effect(loader, effect_id, enum_index):
  # EffectValueのEffectTypeFirstSubtypeをEnumDescとUIText経由で文字列化する
  table = loader.bin_table("EffectValue")
  record = table.get(str(effect_id))
  if record is None:
    return f"{effect_id}(EffectValueに無し)"
  subtype = record.get("EffectTypeFirstSubtype")
  name = None
  for enum_name in ("EAT", "PAT"):
    key = enum_index.get((enum_name, subtype))
    if key is not None:
      ui = loader.bin_table("UIText").get(key)
      if ui is not None:
        name = loader.language_table("UIText").get(ui.get("Text"))
      break
  params = {
    field: value
    for field, value in record.items()
    if field.startswith("EffectTypeParam")
  }
  return f"{name or subtype} {params}"


def main():
  parser = argparse.ArgumentParser(
    description="AffinityLevelのEffectをローカライズして確認する"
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

  # EnumDescは(EnumName, Value)で引く
  enum_index = {}
  for record in loader.bin_table("EnumDesc").values():
    if "Value" in record:
      enum_index[(record.get("EnumName"), record["Value"])] = record.get("Key")

  records = sorted(
    affinity.values(),
    key=lambda record: (record.get("TemplateId"), record.get("Id")),
  )
  for record in records:
    if args.template_id is not None and record.get("TemplateId") != args.template_id:
      continue
    effects = [
      resolve_effect(loader, effect_id, enum_index)
      for effect_id in record.get("Effect", [])
    ]
    print("\t".join([str(record.get("Id"))] + effects))


if __name__ == "__main__":
  main()
