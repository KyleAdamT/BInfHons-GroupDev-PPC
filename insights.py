# Each insight page includes a heading and body, listed in popup display order.

INSIGHTS = {
    "visits": [
        {
            "heading": "Student visit volume",
            "text": "Shows how many BoschCard students visited your store in each period of time, split by gender.",
        },
        {"heading": "Reading the bars", "text": "Taller bars mean more foot traffic."},
        {
            "heading": "Track student traffic",
            "text": "Use this to see whether your student customer base is growing, steady or shrinking, and who is coming in.",
        },
    ],

    "total_sales": [
        {
            "heading": "Average spend per visit",
            "text": "Tracks how much the average student spends per visit over time, for female students, male students and all students combined.",
        },
        {
            "heading": "Compare spending trends",
            "text": "A rising line means students are spending more each visit. Use this to see which group drives revenue, not just traffic.",
        },
    ],

    "sales_age_females": [
        {
            "heading": "Spending by age group",
            "text": "Breaks female student spending into age groups (17–19, 20–24, 25–30) over time.",
        },
        {
            "heading": "Compare age groups",
            "text": "Compare the lines to see which age group spends most per visit and whether that is changing.",
        },
    ],

    "sales_age_males": [
        {
            "heading": "Spending by age group",
            "text": "Breaks male student spending into age groups (17–19, 20–24, 25–30) over time.",
        },
        {
            "heading": "Compare age groups",
            "text": "Compare the lines to see which age group spends most per visit and whether that is changing.",
        },
    ],

    "discount_comp": [
        {
            "heading": "Spending across discounts",
            "text": "Compares student spend across your discount periods over time, with each discount level shown as its own line.",
        },
        {
            "heading": "Compare discount response",
            "text": "Lines that sit higher show which discounts drew the strongest student response.",
        },
        {
            "heading": "Compare promotions",
            "text": "Use this to see which promotions performed best relative to each other.",
        },
    ],

    "discount_elast": [
        {
            "heading": "Response by discount level",
            "text": "Compares the overall student response at each discount level (10%, 15%, 20%).",
        },
        {
            "heading": "Find the best-value discount",
            "text": "If moving to a bigger discount adds only a small extra response, the smaller discount gives better value.",
        },
        {"heading": "Choose a discount", "text": "Use this to decide how much to discount."},
    ],

    "peak_visits": [
        {
            "heading": "Busiest and quietest hours",
            "text": "Shows student visits by time of day, highlighting your busiest and quietest hours.",
        },
        {
            "heading": "Plan staffing and hours",
            "text": "Use it to plan staffing and to judge whether your current trading hours match when students actually shop.",
        },
    ],

    "weekday-weekend": [
        {
            "heading": "Weekday and weekend traffic",
            "text": "Compares student traffic on weekdays and weekends.",
        },
        {"heading": "Plan by day", "text": "Use it to adjust staffing and opening hours by day."},
    ],

    "academic_cal": [
        {
            "heading": "Visits and basket value",
            "text": "Overlays student visits and average basket value on the academic calendar, marking exam periods and term breaks.",
        },
        {
            "heading": "Prepare for academic peaks",
            "text": "Spikes before or during exams signal when to increase stock and staff.",
        },
        {
            "heading": "Forecast demand",
            "text": "Use it to forecast demand ahead of the next academic period.",
        },
    ],

    "extend_hrs": [
        {
            "heading": "Visits around store hours",
            "text": "Groups student visits by time of day relative to your opening and closing times.",
        },
        {
            "heading": "Consider opening earlier",
            "text": "A cluster right after opening suggests students were already waiting for you to open — consider opening earlier.",
        },
        {
            "heading": "Consider closing later",
            "text": "A cluster right before closing suggests students are still coming in as you're winding down — consider staying open later.",
        },
    ],

    "delivery_opp": [
        {
            "heading": "Visit frequency and spend",
            "text": "Plots student visit frequency against average spend.",
        },
        {
            "heading": "Identify delivery candidates",
            "text": "Students who visit rarely but spend a lot per visit are strong candidates for a delivery service, since convenience may bring their purchases in more often.",
        },
    ],

    "target_student_rewards": [
        {
            "heading": "Student segments and trends",
            "text": "Groups students by demographic (age and gender) and by how their visiting pattern has changed over time, for example increasing, steady or dropping off.",
        },
        {
            "heading": "Design targeted rewards",
            "text": "Use it to design rewards for the segments most at risk of leaving or most likely to grow.",
        },
    ],
}

# Shown if a graph has no text yet
NO_INSIGHT = [
    {"heading": "Insight unavailable", "text": "No insights available for this graph yet."}
]