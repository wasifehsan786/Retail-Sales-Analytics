# Weekly sales forecasting: which method should planners trust, and how far off is it?
#
# Five methods are tested on the last three 8-week periods (rolling origin) at three levels:
# the whole chain, each store, and each store-department. Accuracy is the Kaggle metric WMAE
# (holiday weeks weighted 5x) and MAPE. The best store-level method then forecasts the next 8 weeks.
#
# Run from the repository root:  Rscript r/forecast.R
suppressPackageStartupMessages({
  library(forecast)
  library(dplyr)
  library(readr)
  library(tidyr)
  library(jsonlite)
})

RAW <- "data/raw"
OUT <- "data/marts"
H <- 8
ORIGINS <- as.Date(c("2012-05-11", "2012-07-06", "2012-08-31"))  # last training week of each test
SEASON <- 52

holiday_weeks <- tibble(
  Date = as.Date(c("2010-02-12", "2011-02-11", "2012-02-10", "2013-02-08",
                   "2010-09-10", "2011-09-09", "2012-09-07",
                   "2010-11-26", "2011-11-25", "2012-11-23",
                   "2010-12-31", "2011-12-30", "2012-12-28",
                   "2010-12-24", "2011-12-23", "2012-12-21",
                   "2010-12-17", "2011-12-16", "2012-12-14")),
  Holiday = c(rep("SuperBowl", 4), rep("LaborDay", 3), rep("Thanksgiving", 3),
              rep("ChristmasFlagged", 3), rep("PreChristmas", 3), rep("PreChristmas1", 3))
)
kaggle_flag <- holiday_weeks$Date[holiday_weeks$Holiday %in% c("SuperBowl", "LaborDay", "Thanksgiving", "ChristmasFlagged")]

holiday_matrix <- function(dates) {
  m <- sapply(c("SuperBowl", "LaborDay", "Thanksgiving", "PreChristmas", "PreChristmas1"),
              function(h) as.numeric(dates %in% holiday_weeks$Date[holiday_weeks$Holiday == h]))
  matrix(m, nrow = length(dates), dimnames = list(NULL, colnames(m)))
}

wmae <- function(actual, fc, dates) {
  w <- ifelse(dates %in% kaggle_flag, 5, 1)
  sum(w * abs(actual - fc)) / sum(w)
}

# ---- methods: each takes the training vector (and dates) and returns an H-step forecast ----
m_naive <- function(y, d) rep(tail(y, 1), H)
m_snaive <- function(y, d) {
  n <- length(y)
  if (n < SEASON) return(m_naive(y, d))
  y[(n - SEASON + 1):(n - SEASON + H)]
}
m_snaive_adj <- function(y, d) {        # last year's same weeks scaled by recent growth
  n <- length(y)
  if (n < SEASON + H) return(m_snaive(y, d))
  recent <- mean(y[(n - H + 1):n]); year_ago <- mean(y[(n - SEASON - H + 1):(n - SEASON)])
  ratio <- if (year_ago > 0 && recent > 0) min(max(recent / year_ago, 0.5), 2) else 1
  m_snaive(y, d) * ratio
}
m_stl_ets <- function(y, d) {
  if (length(y) < 2 * SEASON) return(m_snaive_adj(y, d))
  as.numeric(stlf(ts(y, frequency = SEASON), h = H, method = "ets", s.window = "periodic")$mean)
}
future_dates <- function(d) max(d) + 7 * seq_len(H)
m_arima_fourier <- function(y, d, level = NULL) {   # dynamic harmonic regression with holiday regressors
  yt <- ts(y, frequency = SEASON)
  xr <- cbind(fourier(yt, K = 6), holiday_matrix(d))
  xf <- cbind(fourier(yt, K = 6, h = H), holiday_matrix(future_dates(d)))
  keep <- colSums(abs(xr)) > 0
  fit <- auto.arima(yt, xreg = xr[, keep, drop = FALSE], seasonal = FALSE, stepwise = TRUE, approximation = TRUE)
  if (is.null(level)) return(as.numeric(forecast(fit, xreg = xf[, keep, drop = FALSE])$mean))
  forecast(fit, xreg = xf[, keep, drop = FALSE], level = level)
}

METHODS <- list(naive = m_naive, seasonal_naive = m_snaive, seasonal_naive_adjusted = m_snaive_adj,
                stl_ets = m_stl_ets, arima_fourier_holidays = m_arima_fourier)

backtest <- function(series, level, methods) {
  rows <- list()
  for (key in names(series)) {
    s <- series[[key]]
    for (o in seq_along(ORIGINS)) {
      tr <- s$Date <= ORIGINS[o]; te <- which(!tr)[seq_len(H)]
      for (m in names(methods)) {
        fc <- tryCatch(methods[[m]](s$Sales[tr], s$Date[tr]), error = function(e) m_snaive_adj(s$Sales[tr], s$Date[tr]))
        rows[[length(rows) + 1]] <- tibble(Level = level, Key = key, Origin = ORIGINS[o], Method = m,
                                           Date = s$Date[te], Actual = s$Sales[te], Forecast = pmax(fc, 0))
      }
    }
  }
  bind_rows(rows)
}

score <- function(bt) {
  bt %>% group_by(Level, Method, Origin) %>%
    summarise(WMAE = wmae(Actual, Forecast, Date),
              MAPE = mean(abs(Actual - Forecast)[Actual > 1000] / Actual[Actual > 1000]),
              .groups = "drop")
}

main <- function() {
  set.seed(1)
  train <- read_csv(file.path(RAW, "train.csv"), show_col_types = FALSE) %>% mutate(Date = as.Date(Date))
  weeks <- sort(unique(train$Date))

  total <- train %>% group_by(Date) %>% summarise(Sales = sum(Weekly_Sales), .groups = "drop")
  stores <- train %>% group_by(Store, Date) %>% summarise(Sales = sum(Weekly_Sales), .groups = "drop")
  sd <- train %>% select(Store, Dept, Date, Sales = Weekly_Sales) %>%
    complete(nesting(Store, Dept), Date = weeks, fill = list(Sales = 0))   # missing weeks = no sales

  split_series <- function(df, keys) {
    df %>% arrange(Date) %>% group_by(across(all_of(keys))) %>% group_split() %>%
      setNames(nm = vapply(., function(x) paste(unlist(x[1, keys]), collapse = "-"), "")) %>%
      lapply(function(x) list(Date = x$Date, Sales = x$Sales))
  }

  t0 <- Sys.time()
  bt <- bind_rows(
    backtest(list(Chain = list(Date = total$Date, Sales = total$Sales)), "Chain", METHODS),
    backtest(split_series(stores, "Store"), "Store", METHODS),
    backtest(split_series(sd, c("Store", "Dept")), "Store-Dept", METHODS[c("naive", "seasonal_naive", "seasonal_naive_adjusted", "stl_ets")])
  )
  message("backtest finished in ", round(difftime(Sys.time(), t0, units = "mins"), 1), " min")

  acc <- score(bt)
  summary <- acc %>% group_by(Level, Method) %>%
    summarise(WMAE = mean(WMAE), MAPE = mean(MAPE), Origins = n(), .groups = "drop") %>%
    group_by(Level) %>% mutate(Best = WMAE == min(WMAE),
                               VsSeasonalNaive = WMAE / WMAE[Method == "seasonal_naive"] - 1) %>% ungroup()
  write_csv(acc, file.path(OUT, "forecast_accuracy_by_origin.csv"))
  write_csv(summary, file.path(OUT, "forecast_accuracy.csv"))
  write_csv(bt %>% filter(Level == "Chain"), file.path(OUT, "forecast_backtest_chain.csv"))
  write_csv(bt %>% filter(Level == "Store") %>% mutate(Store = as.integer(Key)) %>% select(-Key),
            file.path(OUT, "forecast_backtest_store.csv"))

  # ---- next 8 weeks per store with the method that won at store level ----
  best <- summary %>% filter(Level == "Store", Best) %>% pull(Method)
  fwd <- list()
  for (key in names(split_series(stores, "Store"))) {
    s <- split_series(stores, "Store")[[key]]
    dates <- future_dates(s$Date)
    if (best == "arima_fourier_holidays") {
      fc <- m_arima_fourier(s$Sales, s$Date, level = c(80, 95))
      mean <- as.numeric(fc$mean); lo80 <- fc$lower[, 1]; hi80 <- fc$upper[, 1]; lo95 <- fc$lower[, 2]; hi95 <- fc$upper[, 2]
    } else {
      mean <- METHODS[[best]](s$Sales, s$Date)
      # empirical intervals from the store's own backtest errors
      err <- bt %>% filter(Level == "Store", Key == key, Method == best) %>% mutate(e = Actual / Forecast - 1) %>% pull(e)
      q <- quantile(err, c(0.025, 0.1, 0.9, 0.975), na.rm = TRUE)
      lo95 <- mean * (1 + q[1]); lo80 <- mean * (1 + q[2]); hi80 <- mean * (1 + q[3]); hi95 <- mean * (1 + q[4])
    }
    fwd[[key]] <- tibble(Store = as.integer(key), Date = dates, Forecast = mean, Lo80 = lo80, Hi80 = hi80,
                         Lo95 = lo95, Hi95 = hi95, Method = best)
  }
  fwd <- bind_rows(fwd)
  write_csv(fwd, file.path(OUT, "forecast_store_next8.csv"))

  out <- list(
    test_periods = format(ORIGINS + 7),
    horizon_weeks = H,
    best = lapply(split(summary, summary$Level), function(x) x$Method[x$Best]),
    accuracy = summary,
    next8_total = sum(fwd$Forecast),
    next8_first_week = format(min(fwd$Date)), next8_last_week = format(max(fwd$Date))
  )
  write_json(out, file.path(OUT, "forecast_summary.json"), auto_unbox = TRUE, pretty = TRUE, digits = 6)
  print(summary %>% arrange(Level, WMAE), n = 50, width = 120)
}

if (sys.nframe() == 0) main()
