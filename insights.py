"""All insight text for the pop-ups. The keys are the graph ids used in
graph_header("Title", "graph_id") on each page. Edit text here only."""

INSIGHTS = {
    "visits": "Shows how many BoschCard students visited your store in each period of time, split by gender. Taller bars mean more foot traffic. "
    " Use this to see whether your student customer base is growing, steady or shrinking, and who is coming in.",

    "avg_basket": "Tracks how much the average student spends per visit over time, for female students, male students and all students combined. "
    "A rising line means students are spending more each visit. Use this to see which group drives revenue, not just traffic.",

    "avg_basket_age_females": "Breaks female student spending into age groups (17–19, 20–24, 25–30) over time. "
    "Compare the lines to see which age group spends most per visit and whether that is changing.",

    "avg_basket_age_males": "Breaks male student spending into age groups (17–19, 20–24, 25–30) over time. "
    "Compare the lines to see which age group spends most per visit and whether that is changing.",
}

# Shown if a graph has no text yet
NO_INSIGHT = "No insights available for this graph yet."