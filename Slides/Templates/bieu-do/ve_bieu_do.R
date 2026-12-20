# Hai biểu đồ EDA vẽ bằng R (ggplot2, stl) theo cỡ in trên slide. ve_bieu_do.py gọi script này.
source("src/eda/r/theme.R", encoding = "UTF-8")
DIR <- "Slides/Templates/bieu-do"; TMP <- "data/interim/eda"
theme_update(text = element_text(size = 10.5), axis.text = element_text(size = 10.5, colour = INK),
             axis.title = element_text(size = 10.5), plot.title = element_text(size = 11, face = "bold"),
             axis.line = element_line(linewidth = 0.35, colour = "#7A8794"), axis.ticks = element_line(linewidth = 0.35),
             plot.margin = margin(2, 6, 2, 2))
PT <- 10.5 / .pt
save <- function(g, name, w, h) {
  cairo_pdf(file.path(DIR, paste0(name, ".pdf")), w / 25.4, h / 25.4)
  showtext_begin(); grid.draw(g); showtext_end(); invisible(dev.off())
}
wmedian <- function(x, w) { o <- order(x); x[o][which(cumsum(w[o]) >= sum(w) / 2)[1]] }

# 1. Tần suất
d <- read.csv(file.path(TMP, "sales_line.csv")); cv <- read.csv(file.path(TMP, "cover.csv"))
hist_log <- function(x, w, title, brk) {
  b <- seq(floor(min(log10(x)) * 10) / 10, ceiling(max(log10(x)) * 10) / 10, 0.1)
  h <- tapply(w, cut(log10(x), b, include.lowest = TRUE), sum); h[is.na(h)] <- 0
  g <- data.frame(l = 10^head(b, -1), r = 10^tail(b, -1), p = as.numeric(h) / sum(w) * 100)
  m <- wmedian(x, w)
  ggplot(g) + geom_rect(aes(xmin = l, xmax = r, ymin = 0, ymax = p), fill = BLUE, colour = "white", linewidth = 0.1) +
    geom_vline(xintercept = m, colour = ACCENT, linewidth = 0.6) +
    annotate("text", x = max(g$r), y = max(g$p), label = paste0("Trung vị\n", vn(m)), hjust = 1, vjust = 1,
             size = PT, colour = ACCENT, fontface = "bold", lineheight = 0.95) +
    scale_x_log10(breaks = brk, labels = num) + scale_y_continuous(expand = expansion(c(0, 0.05)), n.breaks = 4) +
    labs(title = title, x = NULL, y = "%")
}
q <- tapply(d$n, pmin(d$qty, 6), sum) / sum(d$n) * 100; lv <- c(1:5, "6+")
p2 <- ggplot(data.frame(x = factor(lv, lv), p = as.numeric(q)), aes(x, p)) + geom_col(fill = BLUE, width = 0.75) +
  geom_text(aes(label = vn(p)), vjust = -0.35, size = PT) + scale_y_continuous(expand = expansion(c(0, 0.14))) +
  labs(title = "Lượng mỗi dòng bán", x = NULL, y = NULL) +
  theme(axis.line.y = element_blank(), axis.text.y = element_blank(), axis.ticks.y = element_blank())
save(arrangeGrob(hist_log(d$price, d$n, "Giá bán (USD)", 10^(0:3)), p2,
                 hist_log(d$price * d$qty, d$n, "Doanh thu/dòng (USD)", c(1, 100, 10000)),
                 hist_log(cv$cover, rep(1, nrow(cv)), "Số ngày tồn", c(1, 100, 10000)), ncol = 2), "phan-bo", 114, 92)

# 2. Phân rã STL doanh thu ngày, cùng tham số với src/eda/r/stl.R
d <- read.csv(file.path(TMP, "day.csv")); d$date <- as.Date(d$date)
y <- d$revenue / 1e6; y[y == 0] <- NA; y <- approx(seq_along(y), y, seq_along(y))$y
s <- stl(ts(y, frequency = 7), s.window = "periodic", t.window = 29, robust = TRUE)$time.series
lv <- c("Quan sát", "Xu hướng", "Chu kỳ tuần", "Phần dư")
g <- data.frame(date = rep(d$date, 4), v = c(y, s[, "trend"], s[, "seasonal"], s[, "remainder"]),
                k = factor(rep(lv, each = nrow(d)), levels = lv))
p <- ggplot(g, aes(date, v, colour = k, linewidth = k)) + geom_line() + facet_wrap(~k, ncol = 1, scales = "free_y") +
  scale_colour_manual(values = c(BLUE, ACCENT, NAVY, "#7A7672")) + scale_linewidth_manual(values = c(0.35, 0.8, 0.3, 0.3)) +
  scale_x_date(breaks = seq(as.Date("2024-01-01"), by = "month", length.out = 12),
               labels = function(x) as.integer(format(x, "%m")), expand = c(0.01, 0)) +
  scale_y_continuous(n.breaks = 3, labels = function(x) format(x, decimal.mark = ",", trim = TRUE)) +
  labs(x = "Tháng năm 2024", y = NULL) +
  theme(strip.background = element_blank(), strip.text = element_text(size = 10.5, face = "bold", hjust = 0, margin = margin(1, 0, 1, 0)))
save(ggplotGrob(p), "stl", 114, 92)
