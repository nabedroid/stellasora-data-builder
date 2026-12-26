import os
import re

from loader import DataLoader
from resolvers import Resolver


def main():
  loader = DataLoader(os.environ.get("INPUT_DIR", "/data/input"))
  resolver = Resolver(loader)
  count = 0
  for table_name in ("Skill", "Potential"):
    for record in sorted(loader.bin_table(table_name).values(), key=lambda item: item["Id"]):
      texts = [
        resolver.text(table_name, record.get("BriefDesc")),
        resolver.text(table_name, record.get("Desc")),
      ]
      used = set()
      for text in texts:
        if text:
          used.update(re.findall(r"&(Param\d+)&", text))
      for field in sorted(used):
        value = record.get(field)
        if not isinstance(value, str):
          continue
        info = resolver.param_info(value)
        if info["axis"] == "character_level_rank":
          print(table_name, record["Id"], field, value)
          count += 1
  print(f"character_level_rank依存: {count}件")


if __name__ == "__main__":
  main()
