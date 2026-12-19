suppressPackageStartupMessages({library(ggplot2); library(gridExtra); library(grid); library(showtext)})
NAVY <- "#0D2F52"; BLUE <- "#27517D"; LIGHT <- "#6DA4D0"; ACCENT <- "#CC4802"; INK <- "#1A1A1A"
font_add("lmsans", regular = Sys.getenv("LM_REGULAR"), bold = Sys.getenv("LM_BOLD"), italic = Sys.getenv("LM_ITALIC"))   # font Beamer
showtext_opts(dpi = 300)
OUT <- commandArgs(TRUE)[1]
vn <- function(x, d = 0) trimws(formatC(x, format = "f", digits = d, big.mark = ".", decimal.mark = ","))
num <- function(x) ifelse(is.na(x), "", ifelse(x < 1, vn(x, 1), vn(x)))
theme_set(theme_classic(base_size = 17, base_family = "lmsans") +
  theme(axis.text = element_text(colour = INK), axis.line = element_line(linewidth = 0.8),
        plot.title = element_text(face = "bold", size = 17), legend.position = "none"))
for (g in c("text", "label")) update_geom_defaults(g, list(family = "lmsans"))
headline <- function(s) textGrob(s, x = 0.01, hjust = 0, gp = gpar(fontsize = 22, fontface = "bold", col = NAVY, fontfamily = "lmsans"))
draw <- function(g) {                          # chừa lề trên để dấu của dòng caption không bị cắt
  showtext_begin(); grid.newpage(); pushViewport(viewport(y = 0, height = 0.975, just = "bottom")); grid.draw(g); showtext_end()
}
save_both <- function(g, w, h) {
  png(file.path("report/figure", paste0(OUT, ".png")), w, h, units = "in", res = 300, type = "cairo")
  draw(g); dev.off()      # grid.draw không tự kích hoạt showtext_auto
  cairo_pdf(file.path("report/pdf", paste0(OUT, ".pdf")), w, h)
  draw(g); dev.off()
}
