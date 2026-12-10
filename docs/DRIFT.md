# DRIFT.md - upstream contract drift (2026-12-10)

Upstream: studie-tech/TheNinjaRPG@4c4d92340a2eca7c43f8ea704782abd43c5fedf2

Signal only. Nothing below is adopted until the structural diff gate passes.

~~~
== 45c_DATA_constructors ==
REMOVALS
  enum-member  AllObjectives.InstantWinLoseObjective.reward_rank  ELDER
  enum-member  AllObjectives.RaidObjective.reward_rank  ELDER
  enum-member  AllObjectives.SimpleObjective.reward_rank  ELDER
  enum-member  AllObjectives.bloodline_collection.reward_rank  ELDER
  enum-member  AllObjectives.buy_item.reward_rank  ELDER
  enum-member  AllObjectives.collect_item.reward_rank  ELDER
  enum-member  AllObjectives.complete_specific_quest.reward_rank  ELDER
  enum-member  AllObjectives.craft_specific_item.reward_rank  ELDER
  enum-member  AllObjectives.damage_dealt.reward_rank  ELDER
  enum-member  AllObjectives.defeat_opponents.reward_rank  ELDER
  enum-member  AllObjectives.deliver_item.reward_rank  ELDER
  enum-member  AllObjectives.dialog.reward_rank  ELDER
  enum-member  AllObjectives.move_to_location.reward_rank  ELDER
  enum-member  AllObjectives.new_quest.reward_rank  ELDER
  enum-member  AllObjectives.reset_quest.reward_rank  ELDER
  enum-member  AllObjectives.start_battle.reward_rank  ELDER
  enum-member  AllObjectives.tag_usage_win.reward_rank  ELDER
  enum-member  AllObjectives.train_specific_jutsu.reward_rank  ELDER
  enum-member  AllObjectives.use_specific_item_combat.reward_rank  ELDER
  enum-member  AllObjectives.use_specific_jutsu_combat.reward_rank  ELDER
  enum-member  AllObjectives.win_encounter_at_location.reward_rank  ELDER
  enum-member  AllTags.absorb.calculation  percentage
  enum-member  AllTags.absorb.elements  Boil
  enum-member  AllTags.absorb.elements  Crystal
  enum-member  AllTags.absorb.elements  Dust
  enum-member  AllTags.absorb.elements  Earth
  enum-member  AllTags.absorb.elements  Explosion
  enum-member  AllTags.absorb.elements  Fire
  enum-member  AllTags.absorb.elements  Ice
  enum-member  AllTags.absorb.elements  Lava
  enum-member  AllTags.absorb.elements  Light
  enum-member  AllTags.absorb.elements  Lightning
  enum-member  AllTags.absorb.elements  Magnet
  enum-member  AllTags.absorb.elements  Metal
  enum-member  AllTags.absorb.elements  None
  enum-member  AllTags.absorb.elements  Sand
  enum-member  AllTags.absorb.elements  Scorch
  enum-member  AllTags.absorb.elements  Shadow
  enum-member  AllTags.absorb.elements  Storm
  enum-member  AllTags.absorb.elements  Water
  enum-member  AllTags.absorb.elements  Wind
  enum-member  AllTags.absorb.elements  Wood
  enum-member  AllTags.absorb.elements  Yin-Yang
  enum-member  AllTags.absorb.friendlyFire  ALL
  enum-member  AllTags.absorb.friendlyFire  ENEMIES
  enum-member  AllTags.absorb.friendlyFire  FRIENDLY
  enum-member  AllTags.absorb.generalTypes  Highest
  enum-member  AllTags.absorb.generalTypes  Intelligence
  enum-member  AllTags.absorb.generalTypes  Speed
  enum-member  AllTags.absorb.generalTypes  Strength
  enum-member  AllTags.absorb.generalTypes  Willpower
  enum-member  AllTags.absorb.poolsAffected  Chakra
  enum-member  AllTags.absorb.poolsAffected  Health
  enum-member  AllTags.absorb.poolsAffected  Stamina
  enum-member  AllTags.absorb.target  COORDINATES
  enum-member  AllTags.absorb.target  INHERIT
  enum-member  AllTags.absorb.target  SELF
  enum-member  AllTags.activatesagemode.calculation  static
  enum-member  AllTags.activatesagemode.friendlyFire  ALL
  enum-member  AllTags.activatesagemode.friendlyFire  ENEMIES
  ... 4455 more
CHANGES
  type-changed  ZodAllAiConditions.specific_round  value  number -> union
ADDITIONS
  enum-member  AllObjectives.SimpleObjective.task  bank_deposit
  enum-member  AllObjectives.SimpleObjective.task  chakra_storm_scout
  enum-member  AllObjectives.SimpleObjective.task  choose_occupation
  enum-member  AllObjectives.SimpleObjective.task  claim_streak
  enum-member  AllObjectives.SimpleObjective.task  cook_meal
  enum-member  AllObjectives.SimpleObjective.task  equip_item
  enum-member  AllObjectives.SimpleObjective.task  feed_pet
  enum-member  AllObjectives.SimpleObjective.task  get_sensei
  enum-member  AllObjectives.SimpleObjective.task  job_contract_completed
  enum-member  AllObjectives.SimpleObjective.task  join_clan
  enum-member  AllObjectives.SimpleObjective.task  queue_energy
  enum-member  AllObjectives.SimpleObjective.task  roll_element
  enum-member  AllObjectives.SimpleObjective.task  send_message
  enum-member  AllObjectives.SimpleObjective.task  tower_defense_duty
  enum-member  AllObjectives.tag_usage_win.tagType  curse
  enum-member  AllObjectives.tag_usage_win.tagType  parry
  enum-member  AllObjectives.tag_usage_win.tagType  puppet
  enum-member  AllObjectives.tag_usage_win.tagType  swap
  enum-member  AllObjectives.win_card_duel.reward_mastery_rank  ADEPT
  enum-member  AllObjectives.win_card_duel.reward_mastery_rank  LEGENDARY
  enum-member  AllObjectives.win_card_duel.reward_mastery_rank  MASTER
  enum-member  AllObjectives.win_card_duel.reward_mastery_rank  NONE
  enum-member  AllObjectives.win_card_duel.reward_mastery_rank  NOVICE
  enum-member  AllObjectives.win_card_duel.reward_mastery_stat  None
  enum-member  AllObjectives.win_card_duel.reward_rank  CHUNIN
  enum-member  AllObjectives.win_card_duel.reward_rank  ELITE JONIN
  enum-member  AllObjectives.win_card_duel.reward_rank  GENIN
  enum-member  AllObjectives.win_card_duel.reward_rank  JONIN
  enum-member  AllObjectives.win_card_duel.reward_rank  NONE
  enum-member  AllObjectives.win_card_duel.reward_rank  STUDENT
  enum-member  AllObjectives.win_card_duel.reward_village_membership  AKASUMI
  enum-member  AllObjectives.win_card_duel.reward_village_membership  AKIKAZE
  enum-member  AllObjectives.win_card_duel.reward_village_membership  HYORIN
  enum-member  AllObjectives.win_card_duel.reward_village_membership  NONE
  enum-member  AllObjectives.win_card_duel.reward_village_membership  SHIROHANA
  enum-member  AllObjectives.win_card_duel.reward_village_membership  TSUKIMORI
  enum-member  AllObjectives.win_card_duel.tier  ANY
  enum-member  AllObjectives.win_chakra_storm.locationType  random
  enum-member  AllObjectives.win_chakra_storm.locationType  specific
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_rank  ADEPT
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_rank  LEGENDARY
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_rank  MASTER
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_rank  NONE
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_rank  NOVICE
  enum-member  AllObjectives.win_chakra_storm.reward_mastery_stat  None
  enum-member  AllObjectives.win_chakra_storm.reward_rank  CHUNIN
  enum-member  AllObjectives.win_chakra_storm.reward_rank  ELITE JONIN
  enum-member  AllObjectives.win_chakra_storm.reward_rank  GENIN
  enum-member  AllObjectives.win_chakra_storm.reward_rank  JONIN
  enum-member  AllObjectives.win_chakra_storm.reward_rank  NONE
  enum-member  AllObjectives.win_chakra_storm.reward_rank  STUDENT
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  AKASUMI
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  AKIKAZE
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  HYORIN
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  NONE
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  SHIROHANA
  enum-member  AllObjectives.win_chakra_storm.reward_village_membership  TSUKIMORI
  enum-member  AllObjectives.win_chakra_storm.sectorType  current_sector
  enum-member  AllObjectives.win_chakra_storm.sectorType  enemy_village
  enum-member  AllObjectives.win_chakra_storm.sectorType  from_list
  ... 774 more

BREAKING: 4516 change(s) - DO NOT ADOPT (exit 1)
== 45d_DATA_entity_schemas ==
REMOVALS
  field  gameAsset  folder
  field  gameAsset  frames
  field  gameAsset  hidden
  field  gameAsset  image
  field  gameAsset  licenseDetails
  field  gameAsset  name
  field  gameAsset  onInitialBattleField
  field  gameAsset  speed
  field  gameAsset  type
  field  gameAsset  url
CHANGES
  now-required  item  parentItemId  optional -> required
  now-required  item  requiredSkillId  optional -> required
  now-required  jutsu  bloodlineReskinId  optional -> required
  now-required  jutsu  parentJutsuId  optional -> required
  now-required  jutsu  requiredPetSpeciesId  optional -> required
  now-required  jutsu  requiredSkillId  optional -> required
  now-required  jutsu  reskinParentJutsuId  optional -> required
  type-changed  item  parentItemId  string -> (none)
  type-changed  jutsu  bloodlineReskinId  string -> (none)
  type-changed  jutsu  parentJutsuId  string -> (none)
  type-changed  jutsu  reskinParentJutsuId  string -> (none)
  type-changed  quest  petTaskMinutes  preprocess -> ref
ADDITIONS
  field  item  canBeEnhanced
  field  item  cardData
  field  item  characterColor
  field  item  characterMaterialColors
  field  item  characterProfile
  field  item  craftingOutputQuantity
  field  item  villageId
  field  item  warehouseItem
  field  itemVariant  characterColor
  field  itemVariant  characterMaterialColors
  field  itemVariant  characterProfile
  field  petSpecies  potentialMax
  field  petSpecies  potentialMin
  field  petSpecies  potentialMode
  field  petSpecies  potentialValue
  field  petSpecies  potentialWeights
  field  quest  raidMaxPlayers
  field  quest  teamMaxPlayers

BREAKING: 22 change(s) - DO NOT ADOPT (exit 1)
== 45e_DATA_constants ==
REMOVALS
  const-member  AvailableEffectTypes  absorb
  const-member  AvailableEffectTypes  activatesagemode
  const-member  AvailableEffectTypes  afterburn
  const-member  AvailableEffectTypes  barrier
  const-member  AvailableEffectTypes  buffprevent
  const-member  AvailableEffectTypes  cleanse
  const-member  AvailableEffectTypes  cleanseprevent
  const-member  AvailableEffectTypes  clear
  const-member  AvailableEffectTypes  clearprevent
  const-member  AvailableEffectTypes  clone
  const-member  AvailableEffectTypes  consume
  const-member  AvailableEffectTypes  copy
  const-member  AvailableEffectTypes  damage
  const-member  AvailableEffectTypes  debuffprevent
  const-member  AvailableEffectTypes  decreaseaggro
  const-member  AvailableEffectTypes  decreasecooldown
  const-member  AvailableEffectTypes  decreasedamagegiven
  const-member  AvailableEffectTypes  decreasedamagetaken
  const-member  AvailableEffectTypes  decreaseheal
  const-member  AvailableEffectTypes  decreasemastery
  const-member  AvailableEffectTypes  decreasemaxpools
  const-member  AvailableEffectTypes  decreasepoolcost
  const-member  AvailableEffectTypes  decreasepotency
  const-member  AvailableEffectTypes  decreasestat
  const-member  AvailableEffectTypes  diffuse
  const-member  AvailableEffectTypes  disarm
  const-member  AvailableEffectTypes  drain
  const-member  AvailableEffectTypes  elementalseal
  const-member  AvailableEffectTypes  finalstand
  const-member  AvailableEffectTypes  flee
  const-member  AvailableEffectTypes  fleeprevent
  const-member  AvailableEffectTypes  heal
  const-member  AvailableEffectTypes  healprevent
  const-member  AvailableEffectTypes  immunity
  const-member  AvailableEffectTypes  increaseaggro
  const-member  AvailableEffectTypes  increasecooldown
  const-member  AvailableEffectTypes  increasedamagegiven
  const-member  AvailableEffectTypes  increasedamagetaken
  const-member  AvailableEffectTypes  increaseheal
  const-member  AvailableEffectTypes  increasemastery
  const-member  AvailableEffectTypes  increasemaxpools
  const-member  AvailableEffectTypes  increasepoolcost
  const-member  AvailableEffectTypes  increasepotency
  const-member  AvailableEffectTypes  increaserange
  const-member  AvailableEffectTypes  increaseregeneration
  const-member  AvailableEffectTypes  increasestat
  const-member  AvailableEffectTypes  injectjutsus
  const-member  AvailableEffectTypes  lifesteal
  const-member  AvailableEffectTypes  marriageslotincrease
  const-member  AvailableEffectTypes  mirror
  const-member  AvailableEffectTypes  move
  const-member  AvailableEffectTypes  moveprevent
  const-member  AvailableEffectTypes  noncombatconsumereward
  const-member  AvailableEffectTypes  noncombatgainskill
  const-member  AvailableEffectTypes  noncombatincreasereskins
  const-member  AvailableEffectTypes  noncombatquest
  const-member  AvailableEffectTypes  onehitkill
  const-member  AvailableEffectTypes  onehitkillprevent
  const-member  AvailableEffectTypes  pierce
  const-member  AvailableEffectTypes  poison
  ... 198 more
ADDITIONS
  const-member  ABANDONABLE_QUEST_TYPES  battlepyramid
  const-member  ABANDONABLE_QUEST_TYPES  crime
  const-member  ABANDONABLE_QUEST_TYPES  errand
  const-member  ABANDONABLE_QUEST_TYPES  event
  const-member  ABANDONABLE_QUEST_TYPES  gathering
  const-member  ABANDONABLE_QUEST_TYPES  hunting
  const-member  ABANDONABLE_QUEST_TYPES  mastery
  const-member  ABANDONABLE_QUEST_TYPES  medical
  const-member  ABANDONABLE_QUEST_TYPES  mission
  const-member  ABANDONABLE_QUEST_TYPES  overworld
  const-member  ABANDONABLE_QUEST_TYPES  pvp
  const-member  ABANDONABLE_QUEST_TYPES  special
  const-member  ABANDONABLE_QUEST_TYPES  story
  const-member  ABANDONABLE_QUEST_TYPES  war
  const-member  ACTIVE_VOTING_SITES  shinobiRank
  const-member  ACTIVE_VOTING_SITES  topRankinGames
  const-member  ACTIVE_VOTING_SITES  webGameCharts
  const-member  ActiveBanStates  BAN_ACTIVATED
  const-member  ActiveBanStates  BAN_ESCALATED
  const-member  ActiveSilenceStates  SILENCE_ACTIVATED
  const-member  ActiveSilenceStates  TIMEOUT_ACTIVATED
  const-member  AdClickConsents  granted
  const-member  AdClickConsents  unanswered
  const-member  AdClickIdTypes  gbraid
  const-member  AdClickIdTypes  gclid
  const-member  AdClickIdTypes  wbraid
  const-member  AdConversionActions  register
  const-member  AdConversionActions  tutorialComplete
  const-member  AvailableEffectTypes  DecreaseStatTag
  const-member  AvailableEffectTypes  IncreaseStatTag
  const-member  AvailableEffectTypes  RedirectionTag
  const-member  AvailableEffectTypes  defence
  const-member  AvailableEffectTypes  offence
  const-member  BALANCE_IDLE_ACTION_IDS  flee
  const-member  BALANCE_IDLE_ACTION_IDS  wait
  const-member  BANDIT_RANKS  BANDIT CHIEF
  const-member  BANDIT_RANKS  HIGHWAYMAN
  const-member  BANDIT_RANKS  MARAUDER
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_CLEANSE
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_CLEAR
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_HEAL
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_HIT
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_MOVE
  const-member  BATTLE_SFX_ASSET_IDS  ID_SFX_SMOKE
  const-member  BATTLE_TEXTURE_ASSET_IDS  ID_ANIMATION_HEAL
  const-member  BATTLE_TEXTURE_ASSET_IDS  ID_ANIMATION_HIT
  const-member  BATTLE_TEXTURE_ASSET_IDS  ID_ANIMATION_SMOKE
  const-member  BULK_SELL_WARN_RARITIES  EPIC
  const-member  BULK_SELL_WARN_RARITIES  LEGENDARY
  const-member  BULK_SELL_WARN_RARITIES  RARE
  const-member  BattleDataEntryType  participant
  const-member  BattleOutcomes  Draw
  const-member  BattleOutcomes  Fled
  const-member  BattleOutcomes  Lost
  const-member  BattleOutcomes  Won
  const-member  BattleTypes  CARAVAN
  const-member  BossFightBattleTypes  ARENA
  const-member  BossFightBattleTypes  HUNTING
  const-member  BossFightBattleTypes  OVERWORLD
  const-member  BossFightBattleTypes  QUEST
  ... 418 more

BREAKING: 258 change(s) - DO NOT ADOPT (exit 1)
~~~
