source("src/eda/r/theme.R", encoding = "UTF-8")
d <- read.csv("data/interim/eda/cover.csv")
m <- tapply(d$cover, d$abc, median); n <- table(d$abc)
kw <- kruskal.test(cover ~ abc, d)
d$label <- factor(d$abc, levels = c("C", "B", "A"))
lab <- data.frame(label = factor(names(m), levels = levels(d$label)), m = as.numeric(m))
p <- ggplot(d, aes(cover, label)) +
  annotate("segment", x = 180, xend = 180, y = 0.4, yend = 3.55, colour = INK, linewidth = 0.9) +
  annotate("text", x = 195, y = 3.55, label = "180 ngày", hjust = 0, size = 5.4) +
  geom_boxplot(aes(fill = abc), width = 0.5, linewidth = 0.9, outlier.size = 1, outlier.alpha = 0.25, colour = INK) +
  geom_label(data = lab, aes(m, label, label = paste(vn(m), "ngày")), nudge_y = 0.37, size = 5.8, fontface = "bold", border.colour = NA) +
  scale_fill_manual(values = c(A = BLUE, B = LIGHT, C = ACCENT)) +
  scale_x_log10(breaks = c(1, 10, 100, 1000, 10000), labels = num) +
  scale_y_discrete(labels = function(k) paste0("Hạng ", k, "\n(", vn(as.numeric(n[k])), ")")) +
  labs(x = "Số ngày tồn, thang log (hộp: P25, trung vị, P75; râu: 1,5 IQR)", y = NULL)
write.csv(data.frame(hang = names(m), n = as.integer(n), trung_vi = as.numeric(m), kruskal_H = unname(kw$statistic), p = kw$p.value),
          "report/table/3_13_ngay_ton_abc.csv", row.names = FALSE)
t <- sprintf("Hàng hạng C đủ bán %s ngày, gấp %s lần hạng A", vn(m["C"]), vn(m["C"] / m["A"], 1))
save_both(arrangeGrob(p, top = headline(t)), 12.5, 6.4)
