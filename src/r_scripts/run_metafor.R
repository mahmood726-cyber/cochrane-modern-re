# Explicit inverse-variance methods. Fit REML once per MA when method="all".
# Modified HKSJ uses max(1,q); the conditional rule is a sensitivity, not RevMan emulation.
suppressMessages({library(jsonlite); library(metafor)})
args <- fromJSON(file("stdin"), simplifyVector=FALSE)
methods <- c("DL", "REML_only", "REML_HKSJ", "REML_HKSJ_PI", "REML_guidance")
if (!(args$method %in% c(methods,"all"))) stop("unknown method")
null_result <- function(id,k,method,reason) {
 list(ma_id=id,method=method,estimate=NA_real_,se=NA_real_,ci_lo=NA_real_,ci_hi=NA_real_,
      tau2=NA_real_,i2=NA_real_,pi_lo=NA_real_,pi_hi=NA_real_,k_effective=k,
      converged=FALSE,reason_code=reason)
}
fit_model <- function(yi,vi,method) {
 warnings <- character()
 fit <- tryCatch(withCallingHandlers(
   rma(yi=yi,vi=vi,method=method,test="z",control=list(threshold=1e-10,maxiter=1000)),
   warning=function(w) { warnings <<- c(warnings,conditionMessage(w)); invokeRestart("muffleWarning") }),
   error=function(e) NULL)
 if (any(grepl("local maximum|did not converge|obtain stable results",warnings))) return(NULL)
 if (is.null(fit) || method=="DL") return(fit)
 # Compare the constrained zero-heterogeneity boundary explicitly. Default
 # Fisher-scoring tolerances may otherwise leave a tiny positive tau2 value.
 # Select zero only when its restricted likelihood is at least as high.
 nll <- function(tau2) {
   w <- 1/(vi+tau2); mu <- sum(w*yi)/sum(w)
   .5*(sum(log(vi+tau2))+log(sum(w))+sum(w*(yi-mu)^2))
 }
 w0 <- 1/vi; mu0 <- sum(w0*yi)/sum(w0)
 score0 <- sum(w0^2*(yi-mu0)^2)-sum(w0)+sum(w0^2)/sum(w0)
 roundoff <- 10*.Machine$double.eps*max(1,abs(nll(fit$tau2)))
 if (fit$tau2>0 && score0<=0 && nll(0)<=nll(fit$tau2)+roundoff) {
   fit <- tryCatch(rma(yi=yi,vi=vi,method="REML",test="z",tau2=0),error=function(e) NULL)
 }
 # Check a wide profile grid for a better likelihood basin before accepting
 # the Fisher-scoring solution. If needed, refit from the best grid value.
 # This is a multistart REML fit, never a fallback to a different estimator.
 upper <- max(median(vi),var(yi),1e-12)*100
 grid <- c(0,exp(seq(log(median(vi)*1e-8),log(upper),length.out=96)))
 values <- vapply(grid,nll,numeric(1));values[!is.finite(values)] <- Inf
 candidate <- which.min(values)
 audit_tol <- 1e-10*max(1,abs(nll(fit$tau2)))
 if(values[candidate]+audit_tol<nll(fit$tau2)) {
   alt_warnings <- character()
   alt <- tryCatch(withCallingHandlers(
      rma(yi=yi,vi=vi,method="REML",test="z",
          control=list(tau2.init=grid[candidate],threshold=1e-10,maxiter=1000)),
      warning=function(w) {alt_warnings <<- c(alt_warnings,conditionMessage(w));invokeRestart("muffleWarning")}),
      error=function(e) NULL)
   if(!is.null(alt) && !any(grepl("local maximum|did not converge|obtain stable results",alt_warnings)) &&
      nll(alt$tau2)<nll(fit$tau2)) fit <- alt
   if(values[candidate]+audit_tol<nll(fit$tau2)) return(NULL)
 }
 fit
}
from_fit <- function(one,method,fit,yi,vi) {
 k <- length(yi)
 if(is.null(fit)) return(null_result(one$ma_id,k,method,"r_subprocess_error"))
 estimate <- as.numeric(fit$beta[1]);tau2 <- as.numeric(fit$tau2)
 w <- 1/(vi+tau2);se <- sqrt(1/sum(w));critical <- qnorm(.975)
 if(method %in% c("REML_HKSJ","REML_HKSJ_PI") ||
    (method=="REML_guidance" && k>2 && tau2>0)) {
   q <- sum(w*(yi-estimate)^2)/(k-1)
   if(method=="REML_HKSJ_PI") q <- max(1,q)
   se <- se*sqrt(q);critical <- qt(.975,df=k-1)
 }
 if(any(!is.finite(c(estimate,se,tau2,critical))) || fit$k!=k)
   return(null_result(one$ma_id,k,method,"r_subprocess_error"))
 pi_hw <- if(k>=3) critical*sqrt(tau2+se^2) else NA_real_
 list(ma_id=one$ma_id,method=method,estimate=estimate,se=se,
      ci_lo=estimate-critical*se,ci_hi=estimate+critical*se,tau2=tau2,i2=as.numeric(fit$I2),
      pi_lo=estimate-pi_hw,pi_hi=estimate+pi_hw,k_effective=k,converged=TRUE,reason_code="")
}
run_one <- function(one) {
 yi <- as.numeric(unlist(one$yi));vi <- as.numeric(unlist(one$vi));k <- length(yi)
 selected <- if(args$method=="all") methods else args$method
 invalid <- if(k<2) "k_too_small" else if(length(vi)!=k || any(!is.finite(yi)) ||
              any(!is.finite(vi)) || any(vi<=0)) "invalid_variance" else ""
 if(invalid!="") return(lapply(selected,function(m) null_result(one$ma_id,k,m,invalid)))
 dl <- if("DL" %in% selected) fit_model(yi,vi,"DL") else NULL
 reml <- if(any(selected!="DL")) fit_model(yi,vi,"REML") else NULL
 lapply(selected,function(m) from_fit(one,m,if(m=="DL") dl else reml,yi,vi))
}
results <- do.call(c,lapply(args$batch,run_one))
cat(toJSON(results,auto_unbox=TRUE,na="null",digits=15))
