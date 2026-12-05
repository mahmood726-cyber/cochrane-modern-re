# Explicit intercept-only inverse-variance comparisons; all inference is two-sided 95%.
# REML_HKSJ_PI is the historical name for modified HKSJ with max(1,q) variance.
# REML_guidance operationalises k>2 and tau2>0 HKSJ advice as a sensitivity rule;
# it does not claim to emulate an automatic RevMan default.
suppressMessages({library(jsonlite); library(metafor)})
args <- fromJSON(file("stdin"), simplifyVector = FALSE)
method <- args$method
allowed <- c("DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance")
if (!(method %in% allowed)) stop("unknown method")
null_result <- function(id, k, reason) {
  list(ma_id=id, estimate=NA_real_, se=NA_real_, ci_lo=NA_real_, ci_hi=NA_real_,
       tau2=NA_real_, i2=NA_real_, pi_lo=NA_real_, pi_hi=NA_real_,
       k_effective=k, converged=FALSE, reason_code=reason)
}
run_one <- function(one) {
  yi <- as.numeric(unlist(one$yi)); vi <- as.numeric(unlist(one$vi)); k <- length(yi)
  if (k < 2) return(null_result(one$ma_id, k, "k_too_small"))
  if (length(vi) != k || any(!is.finite(yi)) || any(!is.finite(vi)) || any(vi <= 0))
    return(null_result(one$ma_id, k, "invalid_variance"))
  fit <- tryCatch(rma(yi=yi, vi=vi, method=if(method=="DL") "DL" else "REML",
                      test="z"), error=function(e) NULL)
  if (is.null(fit)) return(null_result(one$ma_id, k, "r_subprocess_error"))
  estimate <- as.numeric(fit$beta[1]); tau2 <- as.numeric(fit$tau2)
  w <- 1/(vi+tau2); se <- sqrt(1/sum(w)); critical <- qnorm(.975)
  use_hksj <- method %in% c("REML_HKSJ", "REML_HKSJ_PI") ||
               (method=="REML_guidance" && k>2 && tau2>0)
  if (use_hksj) {
    q <- sum(w*(yi-estimate)^2)/(k-1)
    if (method=="REML_HKSJ_PI") q <- max(1, q)
    se <- se*sqrt(q); critical <- qt(.975, df=k-1)
  }
  vals <- c(estimate, se, tau2, critical)
  if (any(!is.finite(vals)) || fit$k != k)
    return(null_result(one$ma_id, k, "r_subprocess_error"))
  # PI formula is explicit: same critical value and pooled SE as the selected CI.
  pi_hw <- if(k>=3) critical*sqrt(tau2+se^2) else NA_real_
  list(ma_id=one$ma_id, estimate=estimate, se=se,
       ci_lo=estimate-critical*se, ci_hi=estimate+critical*se,
       tau2=tau2, i2=as.numeric(fit$I2), pi_lo=estimate-pi_hw, pi_hi=estimate+pi_hw,
       k_effective=k, converged=TRUE, reason_code="")
}
cat(toJSON(lapply(args$batch, run_one), auto_unbox=TRUE, na="null", digits=15))
