# ADR-002 The story: Parcelo's AI rollout and what it did to its people

- **Status:** Accepted, 2026-12-03 (numbers set at G1: the story, its 21 planted facts and 10 benchmarked rates in `spec/scenario.yml`, and judging rates by their whole-history average at G5)
- **Date:** 2026-12-02
- **Decided by:** Itay
- **Serves:** R1–R5, A1.2, A2.3, A3.2, A3.3
- **Name check:** 2026-12-03, a web search found no well-known company called Parcelo; only small companies with similar names (Parcello, Parcelio, Parcelow). The name stays.
- **Note:** Edited for submission under ADR-018: wording only; the decision is unchanged.

## Context

Generic HR data produces generic dashboards. A story with planted, checkable facts gives the dashboards something to show, the agent questions worth answering, and the evals a truth to test against. It must touch all five data areas of the assignment and stay simple to tell.

## Decision

A fictional e-commerce fulfilment and delivery company, working name **Parcelo** (P1 checks no well-known company uses the name), about 900 people: a head office (tech, finance, HR, sales), two fulfilment centres (North and South) staffed by hourly shift workers, and a customer support centre. History from January 2023 to November 2026.

1. **2023, growth.** Steady hiring; a November–December peak with heavy overtime; more sick leave in winter.
2. **Mid-2024, the AI rollout.** A support copilot reaches the support centre and an AI shift planner reaches North. A new AI and Automation team forms at head office, partly through transfers from support and operations.
3. **Late 2024, the split.** North's overtime falls after the planner; South still plans shifts by hand and its peak-season overtime spikes.
4. **Early 2025, the cost.** Resignations at South jump in January and February, concentrated in one manager's teams and among people with long overtime streaks and no promotion in two years. Support stops hiring; some agents move into AI operations roles with a raise.
5. **Mid-2025, the fix.** South gets the planner in June; overtime normalizes and turnover is back to baseline by 2026.
6. **A data-quality wrinkle.** South replaces its time clocks in March 2025; missing clock-outs spike for six weeks and the pipeline flags them instead of hiding them.

The rollouts and the clock replacement are rows in a company-events table, so dashboards can mark them and the agent can explain a spike.

**Dashboards:** *Attendance and overtime anomalies* (where and when hours, overtime and clock-in behaviour look abnormal) and *Retention and turnover risk* (who is leaving, from where, and what predicts it). Headcount growth and department budgets appear as KPI tiles and in the agent's answers.

## Why

One minute to tell, every data area involved, and an AI-adoption angle that connects naturally to AI-driven analytics. Every planted fact becomes a check in the truth file.

## At scale

Real HR data is messier: late corrections, retroactive changes, missing manager links. The staging layer's flags are where that would show.

## With more time

More sites and seasons, and a counterfactual site to compare against.
