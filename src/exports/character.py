import os

import orjson

from resolvers import Resolver


SKILL_FIELDS = (
  ("normal", "NormalAtkId"),
  ("dodge", "DodgeId"),
  ("skill", "SkillId"),
  ("special", "SpecialSkillId"),
  ("ultimate", "UltimateId"),
  ("assist_normal", "AssistNormalAtkId"),
  ("assist_dodge", "AssistDodgeId"),
  ("assist_skill", "AssistSkillId"),
  ("assist_special", "AssistSpecialSkillId"),
  ("assist_ultimate", "AssistUltimateId"),
  ("talent", "TalentSkillId"),
)

POTENTIAL_FIELDS = (
  ("master_core", "MasterSpecificPotentialIds"),
  ("assist_core", "AssistSpecificPotentialIds"),
  ("common_sub", "CommonPotentialIds"),
  ("master_sub", "MasterNormalPotentialIds"),
  ("assist_sub", "AssistNormalPotentialIds"),
)


def collect_basic(loader, resolver, record):
  # character.jsonとCharacterDes.json、CharacterTag.jsonから基本情報を集める
  des = loader.bin_table("CharacterDes").get(str(record["Id"]), {})
  tags = []
  tag_table = loader.bin_table("CharacterTag")
  for tag_id in des.get("Tag", []):
    tag = tag_table.get(str(tag_id), {})
    tags.append({
      "id": tag_id,
      "type": tag.get("TagType"),
      "name": resolver.text("CharacterTag", tag.get("Title")),
    })
  return {
    "id": record["Id"],
    "name": resolver.text("Character", record.get("Name")),
    "grade": record.get("Grade"),
    "faction": record.get("Faction"),
    "class": record.get("Class"),
    "attack_type": record.get("CharacterAttackType"),
    "attribute_id": record.get("AttributeId"),
    "fragments_id": record.get("FragmentsId"),
    "gem_slots": record.get("GemSlots"),
    "description": resolver.text("CharacterDes", des.get("CharDes")),
    "tags": tags,
    "birthday": des.get("Birthday"),
    "jp_cv": resolver.text("CharacterDes", des.get("JpCv")) or des.get("JpCv"),
    "builds": {
      "master": [
        resolver.text("CharacterDes", des.get("PotentialMainContent1")),
        resolver.text("CharacterDes", des.get("PotentialMainContent2")),
      ],
      "assist": [
        resolver.text("CharacterDes", des.get("PotentialAssistantContent1")),
        resolver.text("CharacterDes", des.get("PotentialAssistantContent2")),
      ],
    },
  }


def collect_skills(loader, resolver, record):
  # character.jsonのスキルIDからSkill.jsonを引く
  skill_table = loader.bin_table("Skill")
  skills = {}
  for slot, field in SKILL_FIELDS:
    skill_id = record.get(field)
    if skill_id is None:
      continue
    skill = skill_table.get(str(skill_id))
    if skill is None:
      skills[slot] = {"id": skill_id, "missing": True}
      continue
    brief = resolver.text("Skill", skill.get("BriefDesc"))
    desc = resolver.text("Skill", skill.get("Desc"))
    (brief, desc), params = resolver.fill_params(skill, [brief, desc])
    skills[slot] = {
      "id": skill_id,
      "type": skill.get("Type"),
      "name": resolver.text("Skill", skill.get("Title")),
      "brief": brief,
      "desc": desc,
      "cooldown_sec": skill["SkillCD"] / 10000 if "SkillCD" in skill else None,
      "max_level": skill.get("MaxLevel"),
      "params": params,
    }
  return skills


def collect_potentials(loader, resolver, character_id):
  # CharPotential.jsonの割り当て順のままPotential.jsonを引く
  assignment = loader.bin_table("CharPotential").get(str(character_id), {})
  potential_table = loader.bin_table("Potential")
  result = {}
  for slot, field in POTENTIAL_FIELDS:
    items = []
    for potential_id in assignment.get(field, []):
      potential = potential_table.get(str(potential_id))
      if potential is None:
        items.append({"id": potential_id, "missing": True})
        continue
      brief = resolver.text("Potential", potential.get("BriefDesc"))
      desc = resolver.text("Potential", potential.get("Desc"))
      (brief, desc), params = resolver.fill_params(potential, [brief, desc])
      items.append({
        "id": potential_id,
        "name": resolver.text("Item", f"Item.{potential_id}.1"),
        "build": potential.get("Build"),
        "branch_type": potential.get("BranchType"),
        "corner": potential.get("Corner"),
        "max_level": potential.get("MaxLevel"),
        "brief": brief,
        "desc": desc,
        "params": params,
      })
    result[slot] = items
  return result


def export(loader, output_dir):
  # キャラごとに集約JSONを出力する
  resolver = Resolver(loader)
  characters = loader.bin_table("character")
  out_dir = os.path.join(output_dir, "character")
  os.makedirs(out_dir, exist_ok=True)
  count = 0
  for record in sorted(characters.values(), key=lambda item: item["Id"]):
    data = {
      "basic": collect_basic(loader, resolver, record),
      "skills": collect_skills(loader, resolver, record),
      "potentials": collect_potentials(loader, resolver, record["Id"]),
    }
    path = os.path.join(out_dir, f"{record['Id']}.json")
    with open(path, "wb") as f:
      f.write(orjson.dumps(data, option=orjson.OPT_INDENT_2))
    count += 1
  print(f"character: {count}件を{out_dir}に出力")
