#!/usr/bin/env Rscript
# Figure 3 | Global ranking, evidence availability and short-list retrieval.

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
  library(scales)
  library(ragg)
})

args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grep("^--file=", args)])
outdir <- if (length(script)) dirname(normalizePath(script)) else "."

horizon <- read.csv(file.path(outdir, "figure3_horizon_metrics.csv"), check.names = FALSE)
contrasts <- read.csv(file.path(outdir, "figure3_contrasts.csv"), check.names = FALSE)
topk <- read.csv(file.path(outdir, "figure3_topk.csv"), check.names = FALSE)

navy <- "#18324A"
blue <- "#2A7FA8"
teal <- "#168779"
amber <- "#B86B00"
red <- "#C43B22"
grey <- "#6B7280"
model_colours <- c(
  "Label history" = grey,
  "Biology + pharmacovigilance" = teal,
  "Combined features" = red
)

pub_theme <- theme_classic(base_size = 8, base_family = "Helvetica") +
  theme(
    axis.line = element_line(linewidth = 0.35, colour = "black"),
    axis.ticks = element_line(linewidth = 0.35, colour = "black"),
    axis.text = element_text(colour = "black"),
    strip.background = element_blank(),
    strip.text = element_text(size = 7.5, face = "bold"),
    plot.title = element_text(size = 9, face = "bold", colour = navy),
    plot.tag = element_text(size = 11, face = "bold", colour = navy),
    legend.title = element_blank(),
    legend.text = element_text(size = 7),
    legend.position = "top",
    plot.margin = margin(5, 7, 5, 7)
  )

strict <- subset(horizon, analysis == "One-year-gap sensitivity")
strict$model <- factor(strict$model,
                       levels = c("Label history", "Biology + pharmacovigilance", "Combined features"))

pA <- ggplot(strict, aes(horizon, auroc, colour = model, group = model)) +
  geom_hline(yintercept = 0.5, linetype = "dotted", colour = "grey65") +
  geom_line(linewidth = 0.75) +
  geom_point(size = 2.2) +
  scale_colour_manual(values = model_colours) +
  scale_x_continuous(breaks = 1:3) +
  scale_y_continuous(limits = c(0.5, 0.68), breaks = seq(0.5, 0.65, 0.05)) +
  labs(title = "Global discrimination by horizon", x = "Forecast horizon (years)",
       y = "AUROC", tag = "A") +
  pub_theme +
  theme(legend.position = "top")

pB <- ggplot(strict, aes(horizon, ap, colour = model, group = model)) +
  geom_line(linewidth = 0.75) +
  geom_point(size = 2.2) +
  geom_line(aes(y = prevalence), colour = "grey65", linewidth = 0.55, linetype = "dashed") +
  geom_point(aes(y = prevalence), colour = "grey65", size = 1.6) +
  scale_colour_manual(values = model_colours) +
  scale_x_continuous(breaks = 1:3) +
  scale_y_continuous(limits = c(0, 0.10), labels = number_format(accuracy = 0.01)) +
  annotate("text", x = 1.15, y = strict$prevalence[strict$horizon == 1][1] + 0.005,
           label = "prevalence", size = 2.2, colour = grey, hjust = 0) +
  labs(title = "Average precision by horizon", x = "Forecast horizon (years)",
       y = "Average precision", tag = "B") +
  pub_theme +
  theme(legend.position = "none")

contrast_labels <- c(
  "Combined - label history (primary)" = "Combined - history\n(primary)",
  "Combined - label history (one-year-gap sensitivity)" = "Combined - history\n(one-year gap)",
  "Biology + pharmacovigilance - non-history presence" = "Biology + PV -\nnon-history presence",
  "Combined - label history + non-history presence" = "Combined - history\n+ presence",
  "Biology block beyond label history + pharmacovigilance" = "Biology beyond\nhistory + PV",
  "Pharmacovigilance block beyond label history + biology" = "PV beyond\nhistory + biology"
)
contrasts$comparison_short <- unname(contrast_labels[contrasts$comparison])
contrast_order <- rev(unname(contrast_labels))
contrasts$comparison_short <- factor(contrasts$comparison_short, levels = contrast_order)

pC <- ggplot(contrasts, aes(estimate, comparison_short)) +
  geom_vline(xintercept = 0, linetype = "dotted", colour = "grey55") +
  geom_errorbar(aes(xmin = lower, xmax = upper), orientation = "y",
                width = 0, linewidth = 0.55, colour = blue) +
  geom_point(size = 1.9, colour = navy) +
  facet_wrap(~metric, scales = "free_x", nrow = 1) +
  labs(title = "Paired fixed-prediction contrasts (95% CI)", x = "Performance difference", y = NULL, tag = "C") +
  pub_theme +
  theme(legend.position = "none", axis.text.y = element_text(size = 6.6))

topk$model <- factor(topk$model, levels = c("Label history", "Combined features"))
topk$budget <- factor(paste0("K=", topk$k), levels = c("K=50", "K=100"))
pD <- ggplot(topk, aes(budget, tp, fill = model)) +
  geom_col(position = position_dodge(width = 0.72), width = 0.64) +
  geom_text(aes(label = tp), position = position_dodge(width = 0.72),
            vjust = -0.35, size = 2.25, colour = navy) +
  facet_wrap(~paste0(horizon, "-year"), nrow = 1) +
  scale_fill_manual(values = model_colours[c("Label history", "Combined features")]) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.15))) +
  labs(title = "Short-list retrieval",
       x = "Review budget", y = "True-positive rows captured", tag = "D") +
  pub_theme +
  theme(legend.position = "top")

fig <- (pA | pB) / (pC | pD) +
  plot_layout(heights = c(0.86, 1.14))

ggsave(file.path(outdir, "Fig3.pdf"), fig, width = 183, height = 150, units = "mm",
       device = cairo_pdf)
ggsave(file.path(outdir, "Fig3.jpeg"), fig, width = 183, height = 150, units = "mm",
       dpi = 400, device = ragg::agg_jpeg, background = "white")
cat("Saved Fig3.pdf and Fig3.jpeg to", outdir, "\n")
