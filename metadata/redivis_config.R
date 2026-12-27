##################################################################################
## Redivis identifiers for the IRW metadata pipeline
##
## Single source of truth for the Redivis account that owns IRW data and for the
## list of core warehouse shards. Every script in this directory should source
## this file rather than hard-coding either.
##
##   source(file.path(dirname(sys.frame(1)$ofile), "redivis_config.R"))
##   ## or, when running interactively from src/metadata/:
##   source("redivis_config.R")
##
## History: all IRW datasets lived under the personal account "bdomingu" until
## August 2026, when the five non-core datasets (irw_meta, irw_text, irw_simsyn,
## irw_competitions, irw_nominal) were transferred to "datapages" to join the six
## core warehouses already there. Short dataset IDs were unchanged. Redivis
## auto-resolves references to a previous owner, so a future move means editing
## IRW_OWNER here and nothing else.
##################################################################################

## The Redivis account owning every IRW dataset.
## Note: redivis$user() and redivis$organization() both resolve this account --
## they are interchangeable, so existing scripts using either accessor are fine.
IRW_OWNER <- "datapages"

## Core response-data warehouse shards, oldest to newest.
IRW_CORE_DATASETS <- c(
  "item_response_warehouse",
  "item_response_warehouse_2",
  "item_response_warehouse_3",
  "item_response_warehouse_4",
  "item_response_warehouse_5",
  "item_response_warehouse_6",
  "item_response_warehouse_7",
  "item_response_warehouse_8",
  "item_response_warehouse_9",
  "item_response_warehouse_10",
  "item_response_warehouse_11",
  "item_response_warehouse_12",
  "item_response_warehouse_13",
  "item_response_warehouse_14",
  "item_response_warehouse_15",
  "item_response_warehouse_16"
)

## Item-text shards, oldest to newest.
##
## Redivis caps any dataset at 1000 tables, which is why response data is
## sharded -- and item text shards on the same rule. Clients search these
## newest-first and return the first match, exactly as they do for the core
## warehouses, so a table keeps resolving from whichever shard already holds it.
## See ARCHITECTURE.md section 2, and Rpkg/inst/developer/warehouses.md for the
## checklist to follow when adding one.
IRW_TEXT_DATASETS <- c(
  "irw_text",
  "irw_text_2",
  "irw_text_3",
  "irw_text_4"
)

## Conjoint shards, oldest to newest. Conjoint experiments in their own layout,
## see data/conjoint/README.md. irw_conjoint neared the 1000-table cap in
## October 2026, so the family is a shard list on the item-text pattern:
## clients search these newest-first. Append a shard here only once it has a
## PUBLISHED release, and together with Rpkg's .irw_datasource_specs$conj and
## Python-pkg's CONJ_REFS, in that order. Where NEW conjoint tables go is
## CONJ_DEFAULT in red_up/targets.py, not the order here.
## No parentheses in comments inside this c, red_up/targets.py reads up to the first one.
IRW_CONJ_DATASETS <- c(
  "irw_conjoint",
  "irw_conjoint_2"
)

## Rankings shards, oldest to newest. Ranked-choice ballots, jury rankings and
## survey ranking questions in their own layout, see data/rankings/README.md.
## A shard list from day one, October 2026: FairVote's cast vote records alone
## are 657 contests, and building them took the family past the 1000-table cap
## on 2026-11-01, when irw_rank_2 was added. Clients search these newest-first.
## The display names on Redivis are IRW_rank and IRW_rank 2, the reference ids
## 93f5 and byyj resolve them, and Redivis matches names case-insensitively.
## Append a shard here only once it has a PUBLISHED release, and together with
## Rpkg's .irw_datasource_specs$rank and Python-pkg's RANK_REFS, in that order.
## Where NEW rankings tables go is RANK_DEFAULT in red_up/targets.py.
## No parentheses in comments inside this c, red_up/targets.py reads up to the first one.
IRW_RANK_DATASETS <- c(
  "irw_rank",    ## held at ~950 tables since 2026-11-01, display name IRW_rank
  "irw_rank_2"   ## added 2026-11-01, display name IRW_rank 2; new tables go here
)

## The data families other than core, by the `source` name the irw package uses,
## plus irw_meta, which is auxiliary and holds no response data. ARCHITECTURE.md
## section 2 defines the families.
##
## Item text, conjoint and rankings are deliberately NOT here: each is a shard
## list (IRW_TEXT_DATASETS, IRW_CONJ_DATASETS, IRW_RANK_DATASETS above), and this vector is named, so it
## could only ever hold one entry per family. Naming a dataset in both places
## would duplicate it within a single file -- the very thing ARCHITECTURE.md
## section 2 warns about; red_up refuses such a config.
IRW_AUX_DATASETS <- c(
  meta = "irw_meta",
  sim  = "irw_simsyn",
  comp = "irw_competitions",
  nom  = "irw_nominal",
  ## Covariance matrices, standard in data/covariance/README.md: published
  ## correlation and covariance matrices, one row per cell of the lower triangle.
  ## First released 2026-11-17; display name "IRW cov", reference id 4e2q.
  ## No parentheses in comments inside this vector: red_up's parser stops at
  ## the first closing one.
  cov  = "irw_cov"
)
