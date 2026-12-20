source("src/eda/r/theme.R", encoding = "UTF-8")
d <- read.csv("data/interim/eda/sales_line.csv"); cv <- read.csv("data/interim/eda/cover.csv")
wmedian <- function(x, w) { o <- order(x); x[o][which(cumsum(w[o]) >= sum(w) / 2)[1]] }

hist_log <- function(x, w, title, xlab, ylab, brk) {
  b <- seq(floor(min(log10(x)) * 10) / 10, ceiling(max(log10(x)) * 10) / 10, 0.1)
  h <- tapply(w, cut(log10(x), b, include.lowest = TRUE), sum)
  h[is.na(h)] <- 0
  g <- data.frame(l = 10^head(b, -1), r = 10^tail(b, -1), p = as.numeric(h) / sum(w) * 100)
  m <- wmedian(x, w); top <- max(g$p)
  ggplot(g) + geom_rect(aes(xmin = l, xmax = r, ymin = 0, ymax = p), fill = BLUE, colour = "white", linewidth = 0.2) +
    annotate("segment", x = m, xend = m, y = 0, yend = top * 1.14, colour = INK, linewidth = 1) +
    annotate("text", x = m * 1.15, y = top * 1.12, label = paste("Trung vị", vn(m)), hjust = 0, size = 5.4) +
    scale_x_log10(breaks = brk, labels = num) + scale_y_continuous(expand = c(0, 0), limits = c(0, top * 1.2), breaks = seq(0, 100, 5), labels = vn) +
    labs(title = title, x = xlab, y = ylab)
}

q <- tapply(d$n, pmin(d$qty, 10), sum) / sum(d$n) * 100
lv <- c(1:9, "10+")
p1 <- hist_log(d$price, d$n, "Giá bán", "USD, thang log", "% dòng bán", 10^(0:3))
p2 <- ggplot(data.frame(x = factor(lv, levels = lv), p = as.numeric(q)), aes(x, p)) + geom_col(fill = BLUE, width = 0.7) +
  geom_text(aes(label = vn(p)), vjust = -0.4, size = 4.8) + scale_y_continuous(expand = c(0, 0), limits = c(0, max(q) * 1.15)) +
  labs(title = "Lượng mỗi dòng bán", x = "Đơn vị hàng", y = "% dòng bán")
p3 <- hist_log(d$price * d$qty, d$n, "Doanh thu mỗi dòng bán", "USD, thang log", "% dòng bán", 10^(0:4))
p4 <- hist_log(cv$cover, rep(1, nrow(cv)), "Số ngày tồn của mặt hàng", "Ngày, thang log", "% mặt hàng", 10^(0:4))
top <- max(p4$data$p)
p4 <- p4 + annotate("segment", x = 180, xend = 180, y = 0, yend = top * 0.98, colour = ACCENT, linewidth = 1.3) +
  annotate("text", x = 205, y = top * 0.94, label = paste0("Từ 180 ngày: ", vn(mean(cv$cover >= 180) * 100), "%"),
           hjust = 0, size = 5.4, colour = ACCENT, fontface = "bold")
save_both(arrangeGrob(p1, p2, p3, p4, ncol = 2, top = headline("Biểu đồ tần suất: giá bán, lượng bán, doanh thu và số ngày tồn")), 14, 8.6)
