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
    "element": {1: "水", 2: "火", 3: "地", 4: "風", 5: "光", 6: "闇"}.get(record.get("EET")),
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
      "ultra_energy": skill["UltraEnergy"] / 10000 if "UltraEnergy" in skill else None,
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
        "rarity": loader.bin_table("Item").get(str(potential_id), {}).get("Rarity"),
        "max_level": potential.get("MaxLevel"),
        "brief": brief,
        "desc": desc,
        "params": params,
      })
    result[slot] = items
  return result


def export(loader, output_dir, target_id=None):
  # キャラごとに集約JSONを出力する
  resolver = Resolver(loader)
  characters = loader.bin_table("character")
  advance = group_by(loader.bin_table("CharacterAdvance").values(), "Group")
  skill_upgrade = group_by(loader.bin_table("CharacterSkillUpgrade").values(), "Group")
  archive = group_by(loader.bin_table("CharacterArchive").values(), "CharacterId")
  base_info = group_by(loader.bin_table("CharacterArchiveBaseInfo").values(), "CharacterId")
  voice = group_by(loader.bin_table("CharacterArchiveVoice").values(), "CharacterId")
  dating = {}
  for record in loader.bin_table("DatingCharacterEvent").values():
    params = record.get("DatingEventParams") or []
    if params:
      dating.setdefault(params[0], []).append(record)
  plot = group_by(loader.bin_table("Plot").values(), "Char")
  anecdote = group_by(loader.bin_table("StarTowerBookEventReward").values(), "NPCId")
  talent = {}
  for record in loader.bin_table("Talent").values():
    talent.setdefault(record.get("GroupId", 0) // 100, []).append(record)
  status = group_by(loader.bin_table("Attribute").values(), "GroupId")
  voice_directory = {}
  for record in loader.bin_table("VoDirectory").values():
    voice_directory.setdefault(record.get("characterId"), {}).setdefault(
      record.get("votype"), []).append(record)
  for directory in voice_directory.values():
    for records in directory.values():
      records.sort(key=lambda item: item["Id"])
  affinity = collect_affinity(loader, resolver)
  out_dir = os.path.join(output_dir, "character")
  os.makedirs(out_dir, exist_ok=True)
  count = 0
  for record in sorted(characters.values(), key=lambda item: item["Id"]):
    if target_id is not None and record["Id"] != target_id:
      continue
    character_id = record["Id"]
    data = {
      "basic": collect_basic(loader, resolver, record),
      "skills": collect_skills(loader, resolver, record),
      "potentials": collect_potentials(loader, resolver, character_id),
      "advance": collect_advance(resolver, advance.get(character_id, [])),
      "skill_upgrade": collect_skill_upgrade(resolver, skill_upgrade.get(character_id, [])),
      "talent": collect_talent(resolver, talent.get(character_id, [])),
      "profile": collect_profile(
        loader, resolver, character_id,
        archive.get(character_id, []), base_info.get(character_id, []),
      ),
      "voice": collect_voice(loader, resolver, voice.get(character_id, []), voice_directory.get(character_id, {})),
      "dating": collect_dating(loader, resolver, dating.get(character_id, [])),
      "plot": collect_plot(resolver, plot.get(character_id, [])),
      "anecdote": collect_anecdote(resolver, anecdote.get(character_id, [])),
      "status": collect_status(status.get(int(record["AttributeId"]), []) if str(record.get("AttributeId", "")).isdigit() else []),
      # 現状は162だけTemplateId 3だが、今後は分からない
      "affinity_template_id": 3 if character_id == 162 else 2,
      "affinity_templates": affinity,
    }
    path = os.path.join(out_dir, f"{character_id}.json")
    with open(path, "wb") as f:
      f.write(orjson.dumps(data, option=orjson.OPT_INDENT_2))
    count += 1
  print(f"character: {count}件を{out_dir}に出力")

def group_by(records, field):
  # 所有者IDでレコードをまとめる
  grouped = {}
  for record in records:
    grouped.setdefault(record.get(field), []).append(record)
  return grouped


def materials(resolver, record):
  # Tid/Qtyの可変ペアを素材リストにする
  items = []
  index = 1
  while f"Tid{index}" in record:
    item_id = record[f"Tid{index}"]
    items.append({
      "id": item_id,
      "name": resolver.text("Item", f"Item.{item_id}.1"),
      "qty": record.get(f"Qty{index}"),
    })
    index += 1
  return items


def collect_advance(resolver, records):
  return [{
    "id": record["Id"],
    "level": record.get("AdvanceLvl"),
    "gold": record.get("GoldQty"),
    "materials": materials(resolver, record),
  } for record in sorted(records, key=lambda item: item["Id"])]


def collect_skill_upgrade(resolver, records):
  # レベル対応はId順で決める
  result = []
  for index, record in enumerate(sorted(records, key=lambda item: item["Id"])):
    result.append({
      "id": record["Id"],
      "from_level": index + 1,
      "to_level": index + 2 if index else 1,
      "advance_num": record.get("AdvanceNum"),
      "gold": record.get("GoldQty"),
      "materials": materials(resolver, record),
    })
  return result


def collect_talent(resolver, records):
  result = []
  for record in records:
    desc = resolver.text("Talent", record.get("Desc"))
    (desc,), params = resolver.fill_params(record, [desc])
    result.append({
      "id": record["Id"],
      "stage": record["GroupId"] % 100,
      "type": record.get("Type"),
      "sub_type": record.get("SubType"),
      "sort": record.get("Sort"),
      "title": resolver.text("Talent", record.get("Title")),
      "desc": desc,
      "params": params,
    })
  return sorted(result, key=lambda item: (item["stage"], item["type"], item["sort"] or 0, item["id"]))


def collect_profile(loader, resolver, character_id, archive_records, base_records):
  content_table = loader.bin_table("CharacterArchiveContent")
  archive = []
  for record in sorted(archive_records, key=lambda item: item.get("Sort", 0)):
    content = content_table.get(str(record.get("RecordId")), {})
    archive.append({
      "id": record["Id"],
      "type": record.get("ArchType"),
      "sort": record.get("Sort"),
      "unlock_affinity_level": record.get("UnlockAffinityLevel"),
      "reward": {
        "id": record.get("ArchReward"),
        "name": resolver.text("Item", f"Item.{record.get('ArchReward')}.1"),
        "qty": record.get("ArchRewardQuantity"),
      } if "ArchReward" in record else None,
      "title": resolver.text("CharacterArchiveContent", content.get("Title")),
      "content": resolver.text("CharacterArchiveContent", content.get("Content")),
      "updated_content": resolver.text("CharacterArchiveContent", content.get("UpdateContent1")),
    })
  base_info = []
  for record in sorted(base_records, key=lambda item: item.get("Sort", 0)):
    base_info.append({
      "id": record["Id"],
      "sort": record.get("Sort"),
      "title": resolver.text("CharacterArchiveBaseInfo", record.get("Title")),
      "content": resolver.text("CharacterArchiveBaseInfo", record.get("Content")),
      "updated_content": resolver.text("CharacterArchiveBaseInfo", record.get("UpdateContent1")),
      "update_story": record.get("UpdateStory1"),
    })
  return {"base_info": base_info, "archive": archive}


def collect_voice(loader, resolver, voice_records, directory):
  bubble = loader.bubble_table("BubbleData")
  result = []
  for record in sorted(voice_records, key=lambda item: item.get("Sort", 0)):
    source = record.get("Source", "")
    base, _, number = source.rpartition("_")
    candidates = directory.get(base, [])
    resource = None
    if number.isdigit() and int(number) <= len(candidates):
      resource = candidates[int(number) - 1].get("voResource")
    lines = []
    if resource and resource in bubble:
      text = bubble[resource].get("text", {}).get("female_jp", [])
      lines = [part for part in text if part]
    result.append({
      "id": record["Id"],
      "type": record.get("ArchVoiceType"),
      "sort": record.get("Sort"),
      "source": source,
      "title": resolver.text("CharacterArchiveVoice", record.get("Title")),
      "unlock_affinity_level": record.get("UnlockAffinityLevel"),
      "unlock_plot": record.get("UnlockPlot"),
      "resource": resource,
      "lines": lines,
    })
  return result


def collect_dating(loader, resolver, records):
  landmarks = loader.bin_table("DatingLandmark")
  branches = {}
  for record in loader.bin_table("DatingBranch").values():
    params = record.get("DatingEventParams") or []
    if params and record.get("DatingEventType") == 7:
      branches[params[0]] = record
  result = []
  for record in sorted(records, key=lambda item: item["Id"]):
    params = record.get("DatingEventParams") or []
    place_id = params[1] if len(params) > 1 else None
    landmark = landmarks.get(str(place_id), {})
    branch = branches.get(place_id, {})
    reward = record.get("Reward") or []
    result.append({
      "id": record["Id"],
      "name": resolver.text("DatingCharacterEvent", record.get("Name")),
      "place": {
        "id": place_id,
        "name": resolver.text("DatingLandmark", landmark.get("Name")),
      },
      "choice": resolver.text("DatingBranch", branch.get(f"Option{record.get('BranchTag')}")),
      "clue": resolver.text("DatingCharacterEvent", record.get("Clue")),
      "texts": [
        resolver.text("DatingCharacterEvent", record.get(f"Desc{index}"))
        for index in range(1, 4)
      ],
      "summary": resolver.text("DatingCharacterEvent", record.get("Memory")),
      "affinity": record.get("Affinity"),
      "reward": {
        "id": reward[0] if reward else None,
        "name": resolver.text("Item", f"Item.{reward[0]}.1") if reward else None,
        "qty": reward[1] if len(reward) > 1 else None,
      },
    })
  return result


def collect_plot(resolver, records):
  return [{
    "id": record["Id"],
    "name": resolver.text("Plot", record.get("Name")),
    "summary": resolver.text("Plot", record.get("Desc")),
    "unlock_affinity_level": record.get("UnlockAffinityLevel"),
    "pre_plot": record.get("PrePlot"),
    "rewards": record.get("Rewards"),
  } for record in sorted(records, key=lambda item: item["Id"])]


def collect_anecdote(resolver, records):
  return [{
    "id": record["Id"],
    "sort": record.get("Sort"),
    "title": resolver.text("StarTowerBookEventReward", record.get("Name")),
    "story": resolver.text("StarTowerBookEventReward", record.get("Story")),
    "source": resolver.text("StarTowerBookEventReward", record.get("Source")),
  } for record in sorted(records, key=lambda item: item.get("Sort", 0))]


def collect_status(records):
  return [{
    "id": record["Id"],
    "level": record.get("lvl"),
    "break": record.get("Break"),
    "hp": record.get("Hp"),
    "atk": record.get("Atk"),
    "def": record.get("Def"),
    "crit_rate": record.get("CritRate"),
    "crit_power": record.get("CritPower"),
  } for record in sorted(records, key=lambda item: (item.get("lvl", 0), item.get("Break") or 0))]


def collect_affinity(loader, resolver):
  # TemplateId 2/3の両方を保持する。キャラ対応は未確認
  result = {}
  effect_table = loader.bin_table("EffectValue")
  grouped = group_by(loader.bin_table("AffinityLevel").values(), "TemplateId")
  for template_id, records in grouped.items():
    levels = []
    for record in sorted(records, key=lambda item: item["Id"]):
      effects = []
      for effect_id in record.get("Effect", []):
        effect = effect_table.get(str(effect_id), {})
        effects.append({
          "id": effect_id,
          "name": resolver.enum_name("EAT", effect.get("EffectTypeFirstSubtype")),
          "value": effect.get("EffectTypeParam1"),
        })
      levels.append({
        "id": record["Id"],
        "level": record.get("AffinityLevel"),
        "need_exp": record.get("NeedExp"),
        "stage": record.get("AffinityLevelStage"),
        "effects": effects,
      })
    result[str(template_id)] = levels
  return result
