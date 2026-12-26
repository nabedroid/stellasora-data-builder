import os
import re

from loader import DataLoader
from resolvers import Resolver


SKILL_FIELDS = (
  ("normal", "NormalAtkId"),
  ("skill", "SkillId"),
  ("ultimate", "UltimateId"),
  ("assist_skill", "AssistSkillId"),
)


def main():
  loader = DataLoader(os.environ.get("INPUT_DIR", "/data/input"))
  resolver = Resolver(loader)
  skill_table = loader.bin_table("Skill")
  count = 0
  for record in sorted(loader.bin_table("character").values(), key=lambda item: item["Id"]):
    if record["Id"] in (997, 998, 999):
      continue
    for slot, field in SKILL_FIELDS:
      skill_id = record.get(field)
      skill = skill_table.get(str(skill_id))
      if skill is None:
        continue
      texts = [
        resolver.text("Skill", skill.get("BriefDesc")),
        resolver.text("Skill", skill.get("Desc")),
      ]
      used = set()
      for text in texts:
        if text:
          used.update(re.findall(r"&(Param\d+)&", text))
      for param_field in sorted(used):
        value = skill.get(param_field)
        if not isinstance(value, str) or not value.startswith("HitDamage,"):
          continue
        info = resolver.param_info(value)
        if info.get("skill_id") is not None and info["skill_id"] != skill_id:
          print(record["Id"], slot, skill_id, param_field, info["skill_id"], info["axis"])
          count += 1
  print(f"別スキル参照: {count}件")


if __name__ == "__main__":
  main()
