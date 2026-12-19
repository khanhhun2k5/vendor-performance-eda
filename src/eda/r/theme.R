suppressPackageStartupMessages({library(ggplot2); library(gridExtra); library(grid)})
NAVY <- "#0D2F52"; BLUE <- "#27517D"; LIGHT <- "#6DA4D0"; ACCENT <- "#CC4802"; INK <- "#1A1A1A"
OUT <- commandArgs(TRUE)[1]
vn <- function(x, d = 0) trimws(formatC(x, format = "f", digits = d, big.mark = ".", decimal.mark = ","))
num <- function(x) ifelse(is.na(x), "", ifelse(x < 1, vn(x, 1), vn(x)))
theme_set(theme_classic(base_size = 17, base_family = "Arial") +
  theme(axis.text = element_text(colour = INK), axis.line = element_line(linewidth = 0.8),
        plot.title = element_text(face = "bold", size = 17), legend.position = "none"))
headline <- function(s) textGrob(s, x = 0.01, hjust = 0, gp = gpar(fontsize = 22, fontface = "bold", col = NAVY, fontfamily = "Arial"))
save_both <- function(g, w, h) {
  png(file.path("report/figure", paste0(OUT, ".png")), w, h, units = "in", res = 300, type = "cairo"); grid.draw(g); dev.off()
  cairo_pdf(file.path("report/pdf", paste0(OUT, ".pdf")), w, h); grid.draw(g); dev.off()
}
