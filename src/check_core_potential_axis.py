import os
import re
from collections import Counter

from loader import DataLoader
from resolvers import Resolver


def main():
  loader = DataLoader(os.environ.get("INPUT_DIR", "/data/input"))
  resolver = Resolver(loader)
  counts = Counter()
  exceptions = []
  for record in sorted(loader.bin_table("Potential").values(), key=lambda item: item["Id"]):
    if record.get("BranchType") not in (1, 2):
      continue
    texts = [
      resolver.text("Potential", record.get("BriefDesc")),
      resolver.text("Potential", record.get("Desc")),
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
      counts[info["axis"]] += 1
      if info["axis"] not in ("fixed", "skill_level"):
        exceptions.append((record["Id"], record.get("BranchType"), field, info["axis"], value))

  for axis, count in counts.most_common():
    print(axis, count)
  print(f"例外: {len(exceptions)}件")
  for record_id, branch_type, field, axis, source in exceptions[:50]:
    print(record_id, branch_type, field, axis, source)


if __name__ == "__main__":
  main()
