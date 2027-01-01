## Offline test of count_categories() in count_categories.R.
## Run from metadata/: Rscript tests/test_count_categories.R
source("count_categories.R")
fd<-function(v) lapply(v,function(x) list(value=x,count=1))
stopifnot(
  count_categories(list(frequencyDistribution=fd(0:4),numDistinct=5))==5,
  count_categories(list(frequencyDistribution=c(fd(c("0","1","NA")),list(list(value=NULL,count=2))),numDistinct=3))==2,
  count_categories(list(frequencyDistribution=fd(1:999),numDistinct=999))==999,
  count_categories(list(frequencyDistribution=fd(1:1000),numDistinct=1000))==1000,
  count_categories(list(frequencyDistribution=fd(1:1000),numDistinct=16474))==16474,
  count_categories(list(frequencyDistribution=fd(c("NA",1:999)),numDistinct=1152))==1151,
  inherits(try(count_categories(list(frequencyDistribution=fd(1:1000))),silent=TRUE),"try-error")
)
cat("count_categories: ok\n")
