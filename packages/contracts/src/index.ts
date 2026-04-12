import { z } from "zod";

export const EventSummarySchema = z.object({
  id: z.string(),
  title: z.string(),
  categoryLabel: z.string(),
  sourceName: z.string(),
  publishedAtLabel: z.string(),
  directnessScore: z.number(),
  marketConfirmationScore: z.number()
});

export const ReactionItemSchema = z.object({
  label: z.string(),
  movePct: z.number(),
  commentary: z.string()
});

export const ThemeSummarySchema = z.object({
  id: z.string(),
  name: z.string(),
  rationale: z.string(),
  confidence: z.number(),
  tradabilityScore: z.number(),
  gapFadeRisk: z.number(),
  marketView: z.string()
});

export const StockCandidateSchema = z.object({
  ticker: z.string(),
  name: z.string(),
  tierLabel: z.string(),
  score: z.number(),
  pricedInRisk: z.number(),
  rationale: z.string()
});

export const DashboardPayloadSchema = z.object({
  metrics: z.object({
    documentsIngested: z.number(),
    clusteredEvents: z.number(),
    activeThemes: z.number(),
    recentThemeHitRate: z.number()
  }),
  keyEvents: z.array(EventSummarySchema),
  usReactionSummary: z.object({
    totalMovePct: z.number(),
    items: z.array(ReactionItemSchema)
  }),
  themeBoard: z.array(ThemeSummarySchema),
  leaderBoard: z.array(StockCandidateSchema),
  riskFlags: z.array(z.string()),
  topTheme: ThemeSummarySchema.nullable(),
  topLeader: StockCandidateSchema.nullable()
});

export const EventExplorerPayloadSchema = z.object({
  clusters: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      categoryLabel: z.string(),
      summary: z.string(),
      noveltyScore: z.number(),
      directnessScore: z.number(),
      surpriseScore: z.number(),
      persistenceScore: z.number(),
      marketConfirmed: z.boolean(),
      sources: z.array(
        z.object({
          name: z.string(),
          url: z.string(),
          fetchedAtLabel: z.string()
        })
      ),
      reactions: z.array(
        z.object({
          label: z.string(),
          movePct: z.number(),
          window: z.string()
        })
      ),
      agentNotes: z.array(
        z.object({
          role: z.string(),
          note: z.string()
        })
      )
    })
  )
});

export const ThemeBoardPayloadSchema = z.object({
  themes: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      rationale: z.string(),
      confidence: z.number(),
      themeFitScore: z.number(),
      tradabilityScore: z.number(),
      gapFadeRisk: z.number(),
      pricedInRisk: z.number(),
      invalidationCondition: z.string(),
      openNote: z.string(),
      fifteenMinuteNote: z.string(),
      closeNote: z.string(),
      leaders: z.array(
        z.object({
          ticker: z.string(),
          name: z.string(),
          rationale: z.string()
        })
      ),
      secondTier: z.array(
        z.object({
          ticker: z.string(),
          name: z.string(),
          rationale: z.string()
        })
      )
    })
  )
});

export const ReplayPayloadSchema = z.object({
  asOfLabel: z.string(),
  promptVersion: z.string(),
  evidencePackHash: z.string(),
  predictionSummary: z.string(),
  actualSummary: z.string(),
  outcomeSummary: z.string(),
  evidenceItems: z.array(
    z.object({
      title: z.string(),
      summary: z.string()
    })
  ),
  agentDebate: z.array(
    z.object({
      role: z.string(),
      thesis: z.string(),
      confidence: z.number()
    })
  )
});

export const WeeklyReplayPayloadSchema = z.object({
  windowLabel: z.string(),
  promptVersion: z.string(),
  aggregate: z.object({
    daysAnalyzed: z.number(),
    positiveHitDays: z.number(),
    avgLeaderCloseReturnPct: z.number()
  }),
  calibrationSummary: z.object({
    analysisMode: z.string(),
    role: z.string(),
    model: z.string(),
    summary: z.string(),
    daysWithMeaningfulMismatch: z.number(),
    averageDeviationScore: z.number(),
    topDriverLabels: z.array(z.string()),
    suggestedAdjustments: z.array(
      z.object({
        target: z.string(),
        adjustment: z.string(),
        rationale: z.string()
      })
    ),
    watchouts: z.array(z.string()),
    confidence: z.number()
  }),
  tradeTimingSummary: z.object({
    summary: z.string(),
    averageExtraReturnPct: z.number(),
    topSignalLabels: z.array(z.string())
  }),
  days: z.array(
    z.object({
      marketDateLabel: z.string(),
      asOfLabel: z.string(),
      promptVersion: z.string(),
      evidencePackHash: z.string(),
      marketContext: z.object({
        marketDateLabel: z.string(),
        kospiCloseReturnPct: z.number(),
        kosdaqCloseReturnPct: z.number(),
        summary: z.string()
      }),
      predictedThemes: z.array(
        z.object({
          name: z.string(),
          confidence: z.number(),
          rationale: z.string(),
          invalidationCondition: z.string(),
          leaders: z.array(
            z.object({
              ticker: z.string(),
              name: z.string()
            })
          ),
          secondTier: z.array(
            z.object({
              ticker: z.string(),
              name: z.string()
            })
          ),
          actualOutcome: z.object({
            avgLeaderCloseReturnPct: z.number(),
            outcomeLabel: z.string(),
            bestStockLabel: z.string().nullable(),
            bestCloseReturnPct: z.number().nullable(),
            stockResults: z.array(
              z.object({
                ticker: z.string(),
                name: z.string(),
                tier: z.string(),
                openGapPct: z.number(),
                closeReturnPct: z.number(),
                intradayMovePct: z.number()
              })
            )
          })
        })
      ),
      evidenceItems: z.array(
        z.object({
          title: z.string(),
          categoryLabel: z.string(),
          summary: z.string(),
          publishedAtLabel: z.string(),
          marketConfirmationScore: z.number(),
          sourceName: z.string(),
          url: z.string()
        })
      ),
      summary: z.string(),
      calibrationReview: z.object({
        mismatchLabel: z.string(),
        deviationScore: z.number(),
        calibrationConfidence: z.number(),
        summary: z.string(),
        drivers: z.array(
          z.object({
            code: z.string(),
            label: z.string(),
            impactLabel: z.string(),
            reason: z.string(),
            evidence: z.string()
          })
        ),
        suggestedActions: z.array(
          z.object({
            target: z.string(),
            adjustment: z.string(),
            rationale: z.string()
          })
        )
      }),
      tradeOptimization: z.object({
        availabilityLabel: z.string(),
        ticker: z.string(),
        name: z.string(),
        barInterval: z.string(),
        entryAssumption: z.string(),
        bestExitTimeLabel: z.string().nullable(),
        bestExitReturnPct: z.number().nullable(),
        closeReturnPct: z.number().nullable(),
        extraReturnPct: z.number().nullable(),
        chartSignal: z.string(),
        executionNote: z.string()
      })
    })
  )
});

export const EvaluationSummarySchema = z.object({
  rollingMetrics: z.object({
    themeHitRate: z.number(),
    leaderHitRate: z.number(),
    falsePositiveRate: z.number(),
    gapFadeMissRate: z.number()
  }),
  promptLeaderboard: z.array(
    z.object({
      version: z.string(),
      description: z.string(),
      score: z.number(),
      themeHitRate: z.number(),
      leaderHitRate: z.number(),
      promotable: z.boolean()
    })
  ),
  modelRoleLeaderboard: z.array(
    z.object({
      role: z.string(),
      model: z.string(),
      score: z.number(),
      avgLatencyMs: z.number(),
      avgCostUsd: z.number()
    })
  )
});

export const AdminSettingsSchema = z.object({
  sources: z.array(
    z.object({
      name: z.string(),
      kind: z.string(),
      reliabilityScore: z.number()
    })
  ),
  modelRouting: z.array(
    z.object({
      role: z.string(),
      model: z.string()
    })
  ),
  costGuardrails: z.object({
    dailyBudgetUsd: z.number(),
    perJobBudgetUsd: z.number()
  }),
  scheduler: z.object({
    premarketCron: z.string(),
    postmarketCron: z.string()
  }),
  promotion: z.object({
    manualApprovalRequired: z.boolean()
  })
});

export type DashboardPayload = z.infer<typeof DashboardPayloadSchema>;
export type EventExplorerPayload = z.infer<typeof EventExplorerPayloadSchema>;
export type ThemeBoardPayload = z.infer<typeof ThemeBoardPayloadSchema>;
export type ReplayPayload = z.infer<typeof ReplayPayloadSchema>;
export type WeeklyReplayPayload = z.infer<typeof WeeklyReplayPayloadSchema>;
export type EvaluationSummary = z.infer<typeof EvaluationSummarySchema>;
export type AdminSettings = z.infer<typeof AdminSettingsSchema>;
