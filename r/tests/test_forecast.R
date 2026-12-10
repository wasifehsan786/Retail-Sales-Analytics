# Unit tests for the forecasting helpers.  Run:  Rscript -e 'testthat::test_dir("r/tests")'
library(testthat)
source(testthat::test_path("..", "forecast.R"))

test_that("WMAE weights Kaggle holiday weeks five times", {
  d <- as.Date(c("2012-09-07", "2012-09-14"))           # Labor Day week, then a normal week
  expect_equal(wmae(c(10, 10), c(0, 10), d), 50 / 6)
  expect_equal(wmae(c(10, 10), c(10, 0), d), 10 / 6)
})

test_that("seasonal naive repeats the same weeks one year earlier", {
  y <- seq_len(120)
  expect_equal(m_snaive(y, NULL), 69:76)
})

test_that("adjusted seasonal naive scales by recent growth", {
  y <- c(rep(100, 60), rep(110, 60))
  fc <- m_snaive_adj(y, NULL)
  expect_true(all(fc > 100))
})

test_that("holiday regressors mark the right weeks", {
  m <- holiday_matrix(as.Date(c("2012-11-23", "2012-12-21", "2012-12-28")))
  expect_equal(unname(m[, "Thanksgiving"]), c(1, 0, 0))
  expect_equal(unname(m[, "PreChristmas"]), c(0, 1, 0))
  expect_equal(sum(m[3, ]), 0)                            # the flagged Christmas week is not a peak regressor
})
