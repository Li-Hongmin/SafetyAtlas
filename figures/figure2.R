#!/usr/bin/env Rscript
# Figure 2 | Cohort construction and evidence coverage.

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
  library(scales)
  library(ragg)
})

args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grep("^--file=", args)])
outdir <- if (length(script)) dirname(normalizePath(script)) else "."

funnel <- read.csv(file.path(outdir, "figure2_funnel.csv"), check.names = FALSE)
eligibility <- read.csv(file.path(outdir, "figure2_eligibility.csv"), check.names = FALSE)
coverage <- read.csv(file.path(outdir, "figure2_coverage.csv"), check.names = FALSE)

navy <- "#18324A"
blue <- "#2A7FA8"
teal <- "#168779"
amber <- "#B86B00"
grey <- "#6B7280"

pub_theme <- theme_classic(base_size = 8, base_family = "Helvetica") +
  theme(
    axis.line = element_line(linewidth = 0.35, colour = "black"),
    axis.ticks = element_line(linewidth = 0.35, colour = "black"),
    axis.text = element_text(colour = "black"),
    plot.title = element_text(size = 9, face = "bold", colour = navy),
    plot.tag = element_text(size = 11, face = "bold", colour = navy),
    legend.position = "none",
    plot.margin = margin(5, 8, 5, 8)
  )

funnel$stage <- factor(funnel$stage, levels = rev(funnel$stage))
pA <- ggplot(funnel, aes(ingredients, stage)) +
  geom_col(width = 0.62, fill = blue) +
  geom_text(aes(label = comma(ingredients)), hjust = -0.18, size = 2.7, colour = navy) +
  scale_x_continuous(limits = c(0, max(funnel$ingredients) * 1.25),
                     labels = comma, expand = expansion(mult = c(0, 0))) +
  labs(title = "Cohort construction", x = "Ingredient strings", y = NULL, tag = "A") +
  pub_theme

pB <- ggplot(eligibility, aes(index_year, ingredients)) +
  geom_line(linewidth = 0.8, colour = teal) +
  geom_point(size = 2, colour = teal) +
  geom_text(aes(label = comma(ingredients)), vjust = -0.8, size = 2.35, colour = navy) +
  scale_x_continuous(breaks = eligibility$index_year) +
  scale_y_continuous(labels = comma, limits = c(min(eligibility$ingredients) - 80,
                                                max(eligibility$ingredients) + 90)) +
  labs(title = "Eligible cohort by index year",
       x = "Index year", y = "Eligible ingredient strings", tag = "B") +
  pub_theme +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

coverage$layer <- factor(coverage$layer, levels = rev(coverage$layer))
coverage$label <- percent(coverage$ingredient_fraction, accuracy = 0.1)
coverage$family <- ifelse(coverage$layer == "Pharmacovigilance", "PV",
                          ifelse(coverage$layer == "Label history", "History", "Biology"))
pC <- ggplot(coverage, aes(ingredient_fraction, layer, fill = family)) +
  geom_col(width = 0.62) +
  geom_text(aes(label = paste0(comma(ingredients), "  ", label)),
            hjust = -0.12, size = 2.7, colour = navy) +
  scale_fill_manual(values = c(Biology = teal, History = blue, PV = amber)) +
  scale_x_continuous(limits = c(0, 0.78), labels = percent,
                     expand = expansion(mult = c(0, 0))) +
  labs(title = "Evidence availability among 2,864 test ingredient strings",
       x = "Ingredient-level coverage", y = NULL, tag = "C") +
  pub_theme

fig <- (pA | pB) / pC + plot_layout(heights = c(1, 0.95))
ggsave(file.path(outdir, "Fig2.pdf"), fig, width = 183, height = 128, units = "mm",
       device = cairo_pdf)
ggsave(file.path(outdir, "Fig2.jpeg"), fig, width = 183, height = 128, units = "mm",
       dpi = 400, device = ragg::agg_jpeg, background = "white")
cat("Saved Fig2.pdf and Fig2.jpeg to", outdir, "\n")
