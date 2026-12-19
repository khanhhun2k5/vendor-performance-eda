source("src/eda/r/theme.R", encoding = "UTF-8")
d <- read.csv("data/interim/eda/day.csv"); d$date <- as.Date(d$date)
y <- d$revenue / 1e6; y[y == 0] <- NA
y <- approx(seq_along(y), y, seq_along(y))$y          # STL cần chuỗi liền: nội suy hai ngày không bán
s <- stl(ts(y, frequency = 7), s.window = "periodic", t.window = 29, robust = TRUE)$time.series
strength <- function(k) max(0, 1 - var(s[, "remainder"]) / var(s[, k] + s[, "remainder"]))
write.csv(data.frame(trend = strength("trend"), weekly = strength("seasonal")), "data/interim/eda/stl_strength.csv", row.names = FALSE)
lv <- c("Quan sát", "Xu hướng", "Chu kỳ tuần", "Phần dư")
g <- data.frame(date = rep(d$date, 4), v = c(y, s[, "trend"], s[, "seasonal"], s[, "remainder"]),
                k = factor(rep(lv, each = nrow(d)), levels = lv))
p <- ggplot(g, aes(date, v, colour = k, linewidth = k)) + geom_line() + facet_wrap(~k, ncol = 1, scales = "free_y") +
  scale_colour_manual(values = c(BLUE, ACCENT, NAVY, "#7A7672")) + scale_linewidth_manual(values = c(0.8, 1.8, 0.7, 0.7)) +
  scale_x_date(breaks = seq(as.Date("2024-01-01"), by = "month", length.out = 12),
               labels = function(x) as.integer(format(x, "%m")), expand = c(0.01, 0)) +
  scale_y_continuous(n.breaks = 4, labels = function(x) format(x, decimal.mark = ",", trim = TRUE)) + labs(x = "Tháng năm 2024", y = "Triệu USD mỗi ngày") +
  theme(strip.background = element_blank(), strip.text = element_text(face = "bold", hjust = 0, size = 16))
t <- sprintf("Xu hướng doanh thu cao nhất vào tháng %s và tăng lại cuối năm", as.integer(format(d$date[which.max(s[, "trend"])], "%m")))
save_both(arrangeGrob(p, top = headline(t)), 13, 9)
