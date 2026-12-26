import os
import re
from collections import Counter

from loader import DataLoader
from resolvers import Resolver


KNOWN_AXES = {"skill_level", "character_level_rank", "potential_level", "fixed"}
TABLES = (
  ("Skill", ("BriefDesc", "Desc")),
  ("Potential", ("BriefDesc", "Desc")),
  ("Talent", ("Desc",)),
)


def main():
  loader = DataLoader(os.environ.get("INPUT_DIR", "/data/input"))
  resolver = Resolver(loader)
  counts = Counter()
  suspicious = []
  for table_name, text_fields in TABLES:
    for record in loader.bin_table(table_name).values():
      texts = [resolver.text(table_name, record.get(field)) for field in text_fields]
      used = set()
      for text in texts:
        if text:
          used.update(re.findall(r"&(Param\d+)&", text))
      for field in sorted(used):
        if not isinstance(record.get(field), str):
          continue
        info = resolver.param_info(record[field])
        counts[info["axis"]] += 1
        if info["axis"] not in KNOWN_AXES or (info["axis"] == "fixed" and len(info["values"]) > 1):
          suspicious.append((table_name, record["Id"], field, info["axis"], len(info["values"]), record[field]))

  for axis, count in counts.most_common():
    print(axis, count)
  print(f"怪しいaxis: {len(suspicious)}件")
  for table_name, record_id, field, axis, length, source in suspicious[:50]:
    print(table_name, record_id, field, axis, length, source)


if __name__ == "__main__":
  main()
