# データメモ

集約JSON（`output/character/{ID}.json`）のキーと、その元になった入力項目の意味をまとめる。
入力JSONの全項目ではなく、このプロジェクトで使っている項目だけを対象にする。
未確認のものは「未確認」と書く。

## basic

| キー | 元項目 | 意味 |
|---|---|---|
| `id` | `bin/character.json` の `Id` | 巡遊者ID |
| `name` | `Name` | ローカライズキー。`language/ja_JP/Character.json` で文字列化 |
| `grade` | `Grade` | レアリティ。1=★5、2=★4とみられる |
| `element` | `EET` | 属性。1=水、2=火、3=地、4=風、5=光、6=闇 |
| `faction` | `Faction` | 未確認 |
| `class` | `Class` | 未確認 |
| `attack_type` | `CharacterAttackType` | 未確認 |
| `attribute_id` | `AttributeId` | `bin/Attribute.json` の `GroupId` に対応 |
| `fragments_id` | `FragmentsId` | 欠片アイテムIDと思われる |
| `gem_slots` | `GemSlots` | 未確認 |
| `description` | `bin/CharacterDes.json` の `CharDes` | 簡易説明 |
| `tags` | `Tag` → `bin/CharacterTag.json` | `type` 1=役割、2=性格、3=所属 |
| `birthday` | `Birthday` | 誕生日 |
| `jp_cv` | `JpCv` | 日本語CV |
| `builds` | `PotentialMainContent1/2`、`PotentialAssistantContent1/2` | 主力・支援の特化構築の説明文 |

## skills

スロットは `normal`（通常攻撃）、`dodge`（回避）、`skill`（主力スキル）、`special`、`ultimate`（必殺技）、
`assist_normal`、`assist_dodge`、`assist_skill`（支援スキル）、`assist_special`、`assist_ultimate`、`talent`。
元項目は `bin/character.json` の `NormalAtkId`、`DodgeId`、`SkillId`、`SpecialSkillId`、`UltimateId`、
`AssistNormalAtkId`、`AssistDodgeId`、`AssistSkillId`、`AssistSpecialSkillId`、`AssistUltimateId`、`TalentSkillId` で、
実体は `bin/Skill.json`。

| キー | 元項目 | 意味 |
|---|---|---|
| `type` | `Type` | 1=通常攻撃、2=Aim、3=主力スキル、4=支援スキル、5=必殺技、6=回避、7=Rush |
| `name` / `brief` / `desc` | `Title` / `BriefDesc` / `Desc` | ローカライズキー。本文には `&ParamN&` プレースホルダが残る |
| `cooldown_sec` | `SkillCD` | 10000で割ると秒 |
| `ultra_energy` | `UltraEnergy` | 10000で割ると消費SP |
| `max_level` | `MaxLevel` | 通常最大レベル。徽章で+3まで拡張できる |
| `params` | `Param1`〜 | 後述 |

## potentials

スロットは `master_core`（主力コア）、`assist_core`（支援コア）、`common_sub`（共通サブ）、
`master_sub`（主力サブ）、`assist_sub`（支援サブ）。
割り当ては `bin/CharPotential.json`、実体は `bin/Potential.json`、名前は `bin/Item.json`。

| キー | 元項目 | 意味 |
|---|---|---|
| `build` | `Build` | 1=特化構築1、2=特化構築2、3=汎用 |
| `branch_type` | `BranchType` | 1=主力コア素質、2=支援コア素質、3=主力・支援サブ素質 |
| `corner` | `Corner` | 同Build内の位置。並び順のキー |
| `rarity` | `bin/Item.json` の `Rarity` | 1=虹素質、2=通常素質 |
| `max_level` | `MaxLevel` | コア=1、サブ=3。素質レベル自体は1〜9（通常最大6、徽章で+3） |
| `brief` / `desc` | `BriefDesc` / `Desc` | ローカライズキー。本文には `&ParamN&` プレースホルダが残る |
| `params` | `Param1`〜 | 後述 |

Wiki表示順は、コア素質の後にサブ素質をBuild順に並べ、同Build内では虹素質を先にする。
共通サブは主力・支援の両方に、汎用素質の後ろへ入る。

## params

本文で使われている `&ParamN&` だけを解決する。未使用Paramは参照切れのことがあるため対象にしない。

| キー | 意味 |
|---|---|
| `source` | 元のParam文字列 |
| `values` | レベルごとの値の配列。固定値は要素1つ |
| `kind` | Param形式の種別 |
| `axis` | 値が何のレベルに依存するか。予想を含む検討事項 |
| `level_type_data` / `level_data` / `skill_id` / `skill_slot_type` | HitDamageレコードの項目をそのまま保持したもの。依存先の判断には使わない |

`axis` の値:

| 値 | 意味 |
|---|---|
| `fixed` | 固定値 |
| `skill_level` | スキルレベル依存。主力コア素質では主力スキル、支援コア素質では支援スキルのレベル |
| `potential_level` | 素質レベル依存 |
| `character_level_rank` | 巡遊者ランク依存。レベル10ごとに昇格でき、初期0・最大8。主に印ダメージ |

Param文字列の文法は「種別, LevelUp/NoLevel, 参照ID, フィールド, 書式」で、
`Enum` の場合のみ末尾に列挙型名が付く。`HitDamage,DamageNum,{ID}` は変則形式で、
値は `bin/HitDamage.json` の `SkillPercentAmend[レベル-1]` を10000で割った%表示。
`LevelUp` は参照ID+レベル×10のValueレコード、`NoLevel` は参照IDそのままのレコードを引く。

書式変換: `HdPct` は小数×100して%、`Pct` はそのまま%、`10K` は10000で割る、
`10KHdPct` は100で割って%、`10KPct` は10000で割って%、`Fixed` はそのまま、
`Enum` は `bin/EnumDesc.json` → `bin/UIText.json` → 言語ファイルの順に文字列化する。
`Hd` と `10KHd` の変換は未確認。

## その他のセクション

| キー | 元データ | 意味 |
|---|---|---|
| `advance` | `bin/CharacterAdvance.json` | 昇格素材。`Group`=巡遊者ID、`level`=`AdvanceLvl`、`gold`=ドーラ、`materials` は `Tid/Qty` の可変ペア |
| `skill_upgrade` | `bin/CharacterSkillUpgrade.json` | スキル強化素材。レベル対応はId順で決める（`AdvanceNum` では決まらない） |
| `talent` | `bin/Talent.json` | 心相。`stage` は階層1〜5、`type` 1=特殊効果、2=ステータス上昇 |
| `profile` | `bin/CharacterArchive*.json` | プロフィール。`base_info` が基本情報、`archive` が本文 |
| `voice` | `bin/CharacterArchiveVoice.json`、`bin/VoDirectory.json`、`bubble/_jp/BubbleData.json` | ボイス。`type` 1=日常、2=戦闘。セリフはVoDirectory経由でBubbleDataから引く |
| `dating` | `bin/DatingCharacterEvent.json`、`bin/DatingBranch.json`、`bin/DatingLandmark.json` | 特殊回想。場所は `DatingEventParams[1]`、選択肢は `BranchTag` |
| `plot` | `bin/Plot.json` | 巡遊者ストーリー |
| `anecdote` | `bin/StarTowerBookEventReward.json` | 逸話ノート |
| `status` | `bin/Attribute.json` | レベルごとのHP・攻撃・防御。`break` は昇格段階 |
| `affinity_template_id` | なし（判定で付与） | 親密度テンプレート。現状は162だけ3、それ以外は2。今後は分からない |
| `affinity_templates` | `bin/AffinityLevel.json` | 親密度レベルごとの必要ExpとEffect。TemplateId 2は攻撃力%上昇、3は最大HP%上昇 |
