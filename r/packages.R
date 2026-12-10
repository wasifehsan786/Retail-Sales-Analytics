# Install the R packages the forecasting script needs:  Rscript r/packages.R
pkgs <- c("forecast", "dplyr", "readr", "tidyr", "jsonlite", "testthat")
missing <- setdiff(pkgs, rownames(installed.packages()))
repos <- getOption("repos")
if (is.null(repos) || identical(unname(repos["CRAN"]), "@CRAN@")) repos <- "https://cloud.r-project.org"
if (length(missing)) install.packages(missing, repos = repos)
stopifnot(all(pkgs %in% rownames(installed.packages())))
