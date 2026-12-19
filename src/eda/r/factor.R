# KMO, Bartlett, parallel analysis và EFA (psych). Đọc factor.csv, ghi kết quả vào data/interim/eda.
suppressPackageStartupMessages(library(psych))
set.seed(2024)
x <- read.csv("data/interim/eda/factor.csv", check.names = FALSE)
put <- function(d, n) write.csv(d, file.path("data/interim/eda", paste0(n, ".csv")), row.names = FALSE, fileEncoding = "UTF-8")
drop <- character(0)
repeat {                                        # bỏ dần biến có MSA dưới 0,5 (Kaiser)
  k <- KMO(cor(x)); if (min(k$MSAi) >= 0.5 || ncol(x) <= 4) break
  w <- names(which.min(k$MSAi)); drop <- c(drop, sprintf("%s (%.2f)", w, min(k$MSAi))); x <- x[, setdiff(names(x), w)]
}
b <- cortest.bartlett(cor(x), n = nrow(x))
pdf(NULL); pa <- fa.parallel(x, fa = "both", n.iter = 50, plot = FALSE); dev.off()
nf <- max(1, min(pa$nfact, floor(ncol(x) / 3)))  # mỗi nhân tố cần khoảng 3 biến để xác định
f <- fa(x, nfactors = nf, rotate = if (nf > 1) "varimax" else "none", fm = "minres")
put(data.frame(var = names(k$MSAi), msa = as.numeric(k$MSAi)), "fa_msa")
put(data.frame(var = rownames(f$loadings), unclass(f$loadings), h2 = f$communality, u2 = f$uniquenesses), "fa_loadings")
put(data.frame(i = seq_along(pa$pc.values), pc = pa$pc.values, pc_sim = pa$pc.sim, fa = pa$fa.values, fa_sim = pa$fa.sim), "fa_parallel")
put(data.frame(kmo = k$MSA, chisq = b$chisq, df = b$df, p = b$p.value, n = nrow(x), nf = nf, nf_pa = pa$nfact, nc_pa = pa$ncomp,
               rmsr = f$rms, tli = f$TLI, rmsea = f$RMSEA[1], dropped = paste(drop, collapse = "; ")), "fa_summary")
