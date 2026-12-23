# Paper:https://link.springer.com/article/10.1007/s11136-017-1629-y
# Data: https://osf.io/f7rp3/
#
# ONE ID, TWO RESPONDENTS -- DROPPED FROM THE PUBLISHED TABLES (irw#3245, ruled
# 2026-11-02; supersedes the #1856 "accept as-is" of 2026-09-24). In each proxy
# table below a single parent id carries two complete response sets, so it is
# two people under one key and cannot be split without inventing a pairing:
#   PROMISPME_Forrest_2021_LS_Proxy        TX-PX-10-0069  (56 items x 2)
#   PROMISPME_Forrest_2021_MP_Proxy        TX-PX-10-0069  (55 items x 2)
#   PROMISPME_Forrest_2021_Strength_Proxy  TX-PX-17-0323  (25 items x 2)
#   PROMISPME_Forrest_2021_Physical_Proxy  TX-PX-17-0323  (79 PAC_M items x 2)
# The OSF node (osf.io/f7rp3) now holds a single 714 KB .sav that is not this
# data, so this script cannot be re-run and the fix was applied to the live
# tables directly: every row of that id was removed (0.1-0.2% of each table).
# If the vF CSVs are ever recovered, apply the same drop after pivoting:
#   df <- df[df$id != "<id above>", ]

library(haven)
library(dplyr)
library(tidyr)
library(openxlsx)
library(readr)
library(readxl)
library(sas7bdat)

rm(list =ls()) 
remove_na <- function(df) {
  df <- df[!(rowSums(is.na(df[, -which(names(df) %in% c("id", "date"))])) == (ncol(df) - 2)), ]
  return(df)
}

FB_CHILD_df <- read_csv("FB_Child_Parent_PROMIS_vF_CHILD.csv")
FB_CHILD_df  <- FB_CHILD_df %>%
  rename(id = childid)

FB_PROXY_df <- read_csv("FB_Child_Parent_PROMIS_vF_PROXY.csv")
FB_PROXY_df  <- FB_PROXY_df %>%
  rename(id = parentid)

FI_CHILD_df <- read_csv("FI_Child_Parent_PROMIS_vF_CHILD.csv")
FI_CHILD_df  <- FI_CHILD_df %>%
  rename(id = childid)

FI_PROXY_df <- read_csv("FI_Child_Parent_PROMIS_vF_PROXY.csv")
FI_PROXY_df  <- FI_PROXY_df %>%
  rename(id = parentid)

GH_CHILD_df <- read_csv("GH_Child_Parent_PROMIS_vF_CHILD.csv")
GH_CHILD_df   <- GH_CHILD_df %>%
  rename(id = childid)

GH_PROXY_df <- read_csv("GH_Child_Parent_PROMIS_vF_PROXY.csv")
GH_PROXY_df   <- GH_PROXY_df  %>%
  rename(id = childid)

LS_CHILD_df <- read_csv("LS_Child_Parent_PROMIS_vF_CHILD.csv")
LS_CHILD_df   <- LS_CHILD_df %>%
  rename(id = childid)

LS_PROXY_df <- read_csv("LS_Child_Parent_PROMIS_vF_PROXY.csv")
LS_PROXY_df  <- LS_PROXY_df %>%
  rename(id = parentid)

MP_CHILD_df <- read_csv("MP_Child_Parent_PROMIS_vF_CHILD.csv")
MP_CHILD_df <- MP_CHILD_df  %>%
  rename(id = childid)

MP_PROXY_df <- read_csv("MP_Child_Parent_PROMIS_vF_PROXY.csv")
MP_PROXY_df   <- MP_PROXY_df%>%
  rename(id = parentid)

Phy_CHILD_df <- read_csv("Phy_Child_Parent_PROMIS_vF_CHILD.csv")
Phy_CHILD_df <- Phy_CHILD_df %>%
  rename(id = childid)

Phy_PROXY_df <- read_csv("Phy_Child_Parent_PROMIS_vF_PROXY.csv")
Phy_PROXY_df  <- Phy_PROXY_df %>%
  rename(id = parentid)

PhysAct_CHILD_df <- read_csv("PhysAct_Child_Parent_PROMIS_vF_CHILD.csv")
PhysAct_CHILD_df <- PhysAct_CHILD_df %>%
  rename(id = childid)

PhysAct_PROXY_df <- read_csv("PhysAct_Child_Parent_PROMIS_vF_PROXY.csv")
PhysAct_PROXY_df  <- PhysAct_PROXY_df %>%
  rename(id = parentid)

Pos_Aff_CHILD_df <- read_csv("Pos_Aff_Child_Parent_PROMIS_vF_CHILD.csv")
Pos_Aff_CHILD_df <- Pos_Aff_CHILD_df %>%
  rename(id = childid)

Pos_Aff_PROXY_df <- read_csv("Pos_Aff_Child_Parent_PROMIS_vF_PROXY.csv")
Pos_Aff_PROXY_df  <- Pos_Aff_PROXY_df %>%
  rename(id = parentid)

Psych_CHILD_df <- read_csv("Psych_Child_Parent_PROMIS_vF_CHILD.csv")
Psych_CHILD_df <- Psych_CHILD_df %>%
  rename(id = childid)

Psych_PROXY_df <- read_csv("Psych_Child_Parent_PROMIS_vF_PROXY.csv")
Psych_PROXY_df <- Psych_PROXY_df %>%
  rename(id = parentid)

Strength_CHILD_df <- read_csv("Strength_Child_Parent_PROMIS_vF_CHILD.csv")
Strength_CHILD_df <- Strength_CHILD_df %>%
  rename(id = childid)

Strength_PROXY_df <- read_csv("Strength_Child_Parent_PROMIS_vF_PROXY.csv")
Strength_PROXY_df <- Strength_PROXY_df %>%
  rename(id = parentid)

#-------- Process Family Dataset ------
FBCHILD_df <- FB_CHILD_df |>
  select(starts_with("FAM_FB"), id)
FBCHILD_df <- remove_na(FBCHILD_df)
FBCHILD_df <- pivot_longer(FBCHILD_df, cols=-c(id), names_to="item", values_to="resp")

FBPARENT_df <- FB_PROXY_df  |>
  select(starts_with("FAM_FB"), id)
FBPARENT_df <- remove_na(FBPARENT_df)
FBPARENT_df <- pivot_longer(FBPARENT_df, cols=-c(id), names_to="item", values_to="resp")

FICHILD_df <- FI_CHILD_df |>
  select(starts_with("FAM_FI"), id)
FICHILD_df <- remove_na(FICHILD_df)
FICHILD_df <- pivot_longer(FICHILD_df, cols=-c(id), names_to="item", values_to="resp")

FIPARENT_df <- FI_PROXY_df  |>
  select(starts_with("FAM_FI"), id)
FIPARENT_df<- remove_na(FIPARENT_df)
FIPARENT_df <- pivot_longer(FIPARENT_df, cols=-c(id), names_to="item", values_to="resp")

Family_Child_df <- rbind(FBCHILD_df, FICHILD_df)
Family_Parent_df <- rbind(FIPARENT_df, FBPARENT_df)

save(Family_Child_df, file="PROMISPME_Forrest_2021_Family_Children.Rdata")
write.csv(Family_Child_df, "PROMISPME_Forrest_2021_Family_Children.csv", row.names=FALSE)
# PROMISPME_Forrest_2021_Family_Proxy is retired (irw#3834). These lines used to write
# Family_Child_df under the proxy name, so the published table held the child data.
# Family_Parent_df is not written instead because the same responses are already live,
# with covariates, as forrest_2021_family_belonging_proxy and
# forrest_2021_family_involve_proxy.

#-------- Process  Pediatric Global Health-7 Dataset ------
GHGlobal_CHILD_df <- GH_CHILD_df |>
  select(starts_with("Global"), starts_with("PedGlobal"),id)
GHGlobal_CHILD_df <- pivot_longer(GHGlobal_CHILD_df, cols=-c(id), names_to="item", values_to="resp")

GHGlobal_Proxy_df <- GH_PROXY_df |>
  select(starts_with("Global"),starts_with("PedGlobal"),id)
GHGlobal_Proxy_df  <- pivot_longer(GHGlobal_Proxy_df , cols=-c(id), names_to="item", values_to="resp")

save(GHGlobal_CHILD_df, file="PROMISPME_Forrest_2021_GHGlobal_Children.Rdata")
write.csv(GHGlobal_CHILD_df, "PROMISPME_Forrest_2021_GHGlobal_Children.csv", row.names=FALSE)
save(GHGlobal_Proxy_df, file="PROMISPME_Forrest_2021_GHGlobal_Proxy.Rdata")
write.csv(GHGlobal_Proxy_df, "PROMISPME_Forrest_2021_GHGlobal_Proxy.csv", row.names=FALSE)

#-------- Process Life Satisfaction Dataset ------
LSCHILD_df <- LS_CHILD_df |>
  select(starts_with("SWB_LS"), id)
LSCHILD_df <- remove_na(LSCHILD_df)
LSCHILD_df <- pivot_longer(LSCHILD_df, cols=-c(id), names_to="item", values_to="resp")

LSPARENT_df <- LS_PROXY_df  |>
  select(starts_with("SWB_LS"), id)
LSPARENT_df <- remove_na(LSPARENT_df)
LSPARENT_df  <- pivot_longer(LSPARENT_df , cols=-c(id), names_to="item", values_to="resp")

# PROMISPME_Forrest_2021_LS_Children is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_life_satisfaction_child. No longer written.
# PROMISPME_Forrest_2021_LS_Proxy is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_life_satisfaction_proxy. No longer written.

#-------- Process Meaning & Purpose Dataset ------
MPCHILD_df <- MP_CHILD_df |>
  select(starts_with("SWB_FO"), id)
MPCHILD_df <- remove_na(MPCHILD_df)
MPCHILD_df <- pivot_longer(MPCHILD_df, cols=-c(id), names_to="item", values_to="resp")

MPPARENT_df <- MP_PROXY_df  |>
  select(starts_with("SWB_FO"), id)
MPPARENT_df  <- pivot_longer(MPPARENT_df , cols=-c(id), names_to="item", values_to="resp")

# PROMISPME_Forrest_2021_MP_Children is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_meaning_purpose_child. No longer written.
# PROMISPME_Forrest_2021_MP_Proxy is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_meaning_purpose_proxy. No longer written.

#-------- Process Physical Dataset ------
PhyCHILD_df <- Phy_CHILD_df |>
  select(starts_with("EoS_S"), id)
PhyCHILD_df <- pivot_longer(PhyCHILD_df, cols=-c(id), names_to="item", values_to="resp")

PhyPARENT_df <- Phy_PROXY_df  |>
  select(starts_with("EoS_S"), id)
PhyPARENT_df  <- pivot_longer(PhyPARENT_df , cols=-c(id), names_to="item", values_to="resp")

PhysActCHILD_df <- PhysAct_CHILD_df |>
  select(starts_with("PAC_M"), id)
PhysActCHILD_df <- pivot_longer(PhysActCHILD_df, cols=-c(id), names_to="item", values_to="resp")

PhysActPARENT_df <- PhysAct_PROXY_df  |>
  select(starts_with("PAC_M"), id)
PhysActPARENT_df <- pivot_longer(PhysActPARENT_df , cols=-c(id), names_to="item", values_to="resp")

Phys_Children_df <- rbind(PhysActCHILD_df, PhyCHILD_df)
Phys_Parent_df <- rbind(PhysActPARENT_df, PhyPARENT_df)

save(Phys_Children_df, file="PROMISPME_Forrest_2021_Physical_Children.Rdata")
write.csv(Phys_Children_df, "PROMISPME_Forrest_2021_Physical_Children.csv", row.names=FALSE)
save(Phys_Parent_df, file="PROMISPME_Forrest_2021_Physical_Proxy.Rdata")
write.csv(Phys_Parent_df, "PROMISPME_Forrest_2021_Physical_Proxy.csv", row.names=FALSE)

#-------- Process Physical Stress Affect Dataset ------
PosAffCHILD_df <- Pos_Aff_CHILD_df |>
  select(starts_with("SWB_P"), id)
PosAffCHILD_df <- pivot_longer(PosAffCHILD_df, cols=-c(id), names_to="item", values_to="resp")

PosAffPARENT_df <- Pos_Aff_PROXY_df  |>
  select(starts_with("SWB_P"), id)
PosAffPARENT_df <- pivot_longer(PosAffPARENT_df , cols=-c(id), names_to="item", values_to="resp")

save(PosAffCHILD_df, file="PROMISPME_Forrest_2021_PosAff_Children.Rdata")
write.csv(PosAffCHILD_df, "PROMISPME_Forrest_2021_PosAff_Children.csv", row.names=FALSE)
# PROMISPME_Forrest_2021_PosAff_Proxy is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_positive_affect_proxy. No longer written.

#-------- Process Pediatric Psychological Stress Experience Dataset ------
PsychCHILD_df <- Psych_CHILD_df |>
  select(starts_with("EoS_P"), id)
PsychCHILD_df <- pivot_longer(PsychCHILD_df, cols=-c(id), names_to="item", values_to="resp")

PsychPARENT_df <- Psych_PROXY_df  |>
  select(starts_with("EoS_P"), id)
PsychPARENT_df  <- pivot_longer(PsychPARENT_df , cols=-c(id), names_to="item", values_to="resp")

# PROMISPME_Forrest_2021_Psych_Children is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_psych_stress_child. No longer written.
# PROMISPME_Forrest_2021_Psych_Proxy is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_psych_stress_proxy. No longer written.

#-------- Process Pediatric Psychological Stress Experience Dataset ------
StrengthCHILD_df <- Strength_CHILD_df |>
  select(starts_with("PAC_S"), id)
StrengthCHILD_df <- remove_na(StrengthCHILD_df)
StrengthCHILD_df <- pivot_longer(StrengthCHILD_df, cols=-c(id), names_to="item", values_to="resp")

StrengthPARENT_df <- Strength_PROXY_df  |>
  select(starts_with("PAC_S"), id)
StrengthPARENT_df  <- remove_na(StrengthPARENT_df )
StrengthPARENT_df <- pivot_longer(StrengthPARENT_df , cols=-c(id), names_to="item", values_to="resp")

# PROMISPME_Forrest_2021_Strength_Children is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_strength_child. No longer written.
# PROMISPME_Forrest_2021_Strength_Proxy is retired (irw#3834): the same responses are live, with
# covariates, as forrest_2021_strength_proxy. No longer written.