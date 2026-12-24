##Marketing channels for cassava and yam, farmers in Sucre, Colombia, from
##Mendoza-Ortega, G. P., Guerrero, W. J., Mejia, G., & Prato, D. (2026). Marketing-channel stated choices and crop production of
##cassava and yam farmers, Department of Sucre, Colombia (Version 1.0) [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.24424610, CC BY 4.0. Files read: dce_choices.csv, dce_farmers.csv; wording and card layout from
##DCE_interview_protocol_ES.pdf.
##Usage: Rscript mendoza_2026.R <dir with the files> <output dir>
##
##Face-to-face interviews, 120 farmers, 9 scenarios x 3 channels, forced choice ("No hay opcion de no elegir"). All farmers saw the
##same 9 scenarios on one printed card; prices are those of the farmer's main crop (five cards, one per crop).
##profile = column of the card (Intermediario, Venta directa, Centro de acopio rural), the same in every scenario; the file lists
##the channels in another order.
##LEVEL TEXT (Spanish) as printed: price in pesos per tonne, payment terms (the definitions in days were part of the
##instructions), distance to the point of sale. The printed prices were checked against the protocol for sweet and industrial cassava.
##Municipality is in the deposit and not kept; the subregion is.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "dce_choices.csv")); f <- fread(file.path(a[1], "dce_farmers.csv"))
ch <- c("Intermediary", "Direct selling", "Rural hub"); x[, profile := match(alternative, ch)]
stopifnot(nrow(x) == 3240, uniqueN(x$farmer_id) == 120, !anyNA(x$profile), x[, sum(chosen), choice_set_id][, all(V1 == 1)], x[, uniqueN(paste(price_variation, payment_code, distance_km)), .(scenario, profile)][, all(V1 == 1)],
  setequal(x[crop_id == 1, offered_price_cop_t], c(774000, 860000, 946000)), setequal(x[crop_id == 2, offered_price_cop_t], c(1354500, 1505000, 1655500)))
g <- f[match(x$farmer_id, farmer_id)]
d <- x[, .(id = farmer_id, task = as.integer(scenario), profile, choice = as.integer(chosen), attr_channel = c("Intermediario", "Venta directa", "Centro de acopio rural")[profile],
  attr_price = paste0("$ ", formatC(offered_price_cop_t, format = "d", big.mark = "."), " por tonelada"), attr_payment = c("inmediato", "corto plazo", "mediano plazo")[payment_code + 1L],
  attr_distance = paste(distance_km, "km"), cov_crop = g$crop, cov_subregion = g$subregion, cov_land_tenure = g$land_tenure, cov_farm_size_ha = g$farm_size_ha, cov_yield_t_ha = g$yield_t_ha, cov_own_transport = g$own_transport)]
stopifnot(!anyNA(d)); setorder(d, id, task, profile); fwrite(d, file.path(a[2], "mendoza_2026_crop_channels.csv"))
