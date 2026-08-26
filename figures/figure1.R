#!/usr/bin/env Rscript
# Figure 1 | Study design and the three evaluation questions.

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
  library(ragg)
})

navy <- "#18324A"
blue <- "#2A7FA8"
teal <- "#168779"
amber <- "#B86B00"
red <- "#C43B22"
light <- "#F4F7F8"
grey <- "#6B7280"

base_theme <- theme_void(base_family = "Helvetica") +
  theme(
    plot.margin = margin(4, 6, 4, 6),
    plot.tag = element_text(face = "bold", size = 12, colour = navy)
  )

box <- function(p, xmin, xmax, ymin, ymax, label, fill = "white", colour = navy,
                size = 3.1, fontface = "plain") {
  p +
    annotate("rect", xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax,
             fill = fill, colour = colour, linewidth = 0.55) +
    annotate("text", x = (xmin + xmax) / 2, y = (ymin + ymax) / 2,
             label = label, size = size, colour = colour, fontface = fontface,
             lineheight = 0.95)
}

arrow_between <- function(p, x, xend, y, colour = navy) {
  p + annotate("segment", x = x, xend = xend, y = y, yend = y,
               colour = colour, linewidth = 0.6,
               arrow = arrow(length = unit(2.2, "mm"), type = "closed"))
}

pA <- ggplot() + xlim(0, 12) + ylim(0, 3.4) + base_theme
pA <- pA +
  annotate("text", x = 0.1, y = 3.15, hjust = 0, label = "Outcome-blind cohort and temporal prediction unit",
           fontface = "bold", colour = navy, size = 4.1)
pA <- box(pA, 0.2, 2.55, 0.9, 2.5,
          "Drugs@FDA ingredient string\napproved before index year t",
          fill = light, colour = teal, size = 2.65, fontface = "bold")
pA <- arrow_between(pA, 2.62, 3.02, 1.7)
pA <- box(pA, 3.1, 5.35, 0.9, 2.5,
          "Evidence at t\nlabel history\npharmacovigilance",
          fill = "white", colour = blue, size = 2.65)
pA <- arrow_between(pA, 5.43, 5.92, 1.7)
pA <- box(pA, 6.0, 9.05, 0.7, 2.7,
          "Prediction unit\ningredient x domain x section\nx index year x horizon",
          fill = light, colour = navy, size = 2.55, fontface = "bold")
pA <- arrow_between(pA, 9.12, 9.62, 1.7)
pA <- box(pA, 9.7, 11.8, 0.9, 2.5,
          "Rule-defined SrLC\nin t+1 to t+h",
          fill = "#FFF4EF", colour = red, size = 2.75, fontface = "bold")
pA <- pA +
  annotate("text", x = 6, y = 0.38,
           label = "Cohort membership is constructed without consulting later SrLC outcomes",
           colour = teal, size = 2.6, fontface = "italic") +
  labs(tag = "A")

pB <- ggplot() + xlim(0, 12) + ylim(0, 3.1) + base_theme
pB <- pB +
  annotate("text", x = 0.1, y = 2.9, hjust = 0,
           label = "Integrated evidence and evidence availability",
           fontface = "bold", colour = navy, size = 4.1)
pB <- box(pB, 0.3, 2.8, 0.8, 2.3, "Prior label history\n(dated)", fill = "#EDF5F9", colour = blue, fontface = "bold")
pB <- box(pB, 3.15, 6.7, 0.8, 2.3, "Target, tissue, cell-type and genetics\n(current static annotations)",
          fill = "#EEF7F4", colour = teal, size = 2.55, fontface = "bold")
pB <- box(pB, 7.05, 9.55, 0.8, 2.3, "Pharmacovigilance\n(pre-index)", fill = "#FFF7E8", colour = amber, fontface = "bold")
pB <- arrow_between(pB, 9.65, 10.2, 1.55)
pB <- box(pB, 10.25, 11.75, 0.8, 2.3, "Logistic\nranking model", fill = light, colour = navy, size = 2.55, fontface = "bold")
pB <- pB +
  annotate("segment", x = 0.5, xend = 9.35, y = 0.48, yend = 0.48,
           colour = grey, linewidth = 0.7, linetype = "22") +
  annotate("text", x = 4.9, y = 0.22,
           label = "Presence indicators test whether performance reflects evidence availability",
           colour = grey, size = 2.8, fontface = "italic") +
  labs(tag = "B")

pC <- ggplot() + xlim(0, 12) + ylim(0, 2.9) + base_theme
pC <- pC +
  annotate("text", x = 0.1, y = 2.65, hjust = 0,
           label = "Three separate evaluation questions",
           fontface = "bold", colour = navy, size = 4.1)
pC <- box(pC, 0.35, 3.55, 0.55, 2.1,
          "1  Does integrated evidence\nimprove overall ranking?\nAUROC and average precision",
          fill = "#EDF5F9", colour = blue, size = 2.55, fontface = "bold")
pC <- arrow_between(pC, 3.65, 4.15, 1.32, colour = grey)
pC <- box(pC, 4.25, 7.65, 0.55, 2.1,
          "2  Does scored evidence add\nbeyond evidence availability?\nPresence-adjusted contrasts",
          fill = "#EEF7F4", colour = teal, size = 2.55, fontface = "bold")
pC <- arrow_between(pC, 7.75, 8.25, 1.32, colour = grey)
pC <- box(pC, 8.35, 11.65, 0.55, 2.1,
          "3  Does the ranking improve\nsmall review lists?\nTP@K, unique events and ties",
          fill = "#FFF7E8", colour = amber, size = 2.55, fontface = "bold")
pC <- pC +
  annotate("text", x = 6, y = 0.2,
           label = "Global discrimination, coverage effects and short-list retrieval are not interchangeable",
           colour = red, size = 2.9, fontface = "italic") +
  labs(tag = "C")

fig <- pA / pB / pC + plot_layout(heights = c(1.1, 1, 0.95))

args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grep("^--file=", args)])
outdir <- if (length(script)) dirname(normalizePath(script)) else "."

ggsave(file.path(outdir, "Fig1.pdf"), fig, width = 183, height = 132, units = "mm",
       device = cairo_pdf)
ggsave(file.path(outdir, "Fig1.jpeg"), fig, width = 183, height = 132, units = "mm",
       dpi = 400, device = ragg::agg_jpeg, background = "white")
cat("Saved Fig1.pdf and Fig1.jpeg to", outdir, "\n")
