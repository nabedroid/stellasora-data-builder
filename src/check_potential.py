import argparse
import os

from loader import DataLoader
from resolvers import Resolver


FIELDS = (
  ("master_core", "MasterSpecificPotentialIds"),
  ("assist_core", "AssistSpecificPotentialIds"),
  ("common_sub", "CommonPotentialIds"),
  ("master_sub", "MasterNormalPotentialIds"),
  ("assist_sub", "AssistNormalPotentialIds"),
)


def main():
  parser = argparse.ArgumentParser(description="素質の並びと虹判定の手がかりを確認する")
  parser.add_argument("--id", type=int, default=103, help="巡遊者ID")
  args = parser.parse_args()
  loader = DataLoader(os.environ.get("INPUT_DIR", "/data/input"))
  resolver = Resolver(loader)
  assignment = loader.bin_table("CharPotential").get(str(args.id), {})
  potentials = loader.bin_table("Potential")
  items = loader.bin_table("Item")
  for slot, field in FIELDS:
    print(f"[{slot}]")
    for potential_id in assignment.get(field, []):
      record = potentials.get(str(potential_id), {})
      name = resolver.text("Item", f"Item.{potential_id}.1")
      print(
        potential_id, name,
        "Build=", record.get("Build"),
        "Corner=", record.get("Corner"),
        "BranchType=", record.get("BranchType"),
        "MaxLevel=", record.get("MaxLevel"),
        "ScoreGroupId=", record.get("ScoreGroupId"),
        "GameBookId=", record.get("GameBookId"),
        "EffectGroupId=", record.get("EffectGroupId"),
        "BuildScore=", record.get("BuildScore"),
        "Item=", items.get(str(potential_id)),
      )


if __name__ == "__main__":
  main()
