##Sourced by table_stats.R and family_stats.R (07_simsyn.R loads only the latter).
##
##Number of distinct numeric `resp` values, from a variable's statistics.
##
##`frequencyDistribution` lists at most 1,000 values, so counting its entries
##reads exactly 1000 for any table with more (himmelstein_2025_quantile_
##forecasts has 16,474). When the list is full, use `numDistinct` instead, less
##any non-numeric token in the list (e.g. "NA"), which the short path drops too.
freq.cap<-1000
count_categories<-function(stats) {
  fd<-stats$frequencyDistribution
  z<-lapply(fd,function(x) x$value)
  z<-unlist(z[!sapply(z,is.null)])
  numeric.value<-!is.na(suppressWarnings(as.numeric(z)))
  if (length(fd)<freq.cap) return(sum(numeric.value))
  n<-stats$numDistinct
  if (is.null(n)) stop("frequencyDistribution is full and numDistinct is missing")
  as.numeric(n)-sum(!numeric.value)
}
