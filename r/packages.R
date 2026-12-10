# Install the R packages the forecasting script needs:  Rscript r/packages.R
pkgs <- c("forecast", "dplyr", "readr", "tidyr", "jsonlite", "testthat")
missing <- setdiff(pkgs, rownames(installed.packages()))
if (length(missing)) install.packages(missing, repos = "https://cloud.r-project.org")
