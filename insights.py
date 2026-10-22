# insight dict, lists insights to show in paginated insight popover

INSIGHTS = {
    "visits": [
        "Shows how many BoschCard students visited your store in each period of time, split by gender.",
        "Taller bars mean more foot traffic.",
        "Use this to see whether your student customer base is growing, steady or shrinking, and who is coming in.",
    ],

    "total_sales": [
        "Tracks how much the average student spends per visit over time, for female students, male students and all students combined.",
        "A rising line means students are spending more each visit. Use this to see which group drives revenue, not just traffic.",
    ],

    "sales_age_females": [
        "Breaks female student spending into age groups (17–19, 20–24, 25–30) over time.",
        "Compare the lines to see which age group spends most per visit and whether that is changing.",
    ],

    "sales_age_males": [
        "Breaks male student spending into age groups (17–19, 20–24, 25–30) over time.",
        "Compare the lines to see which age group spends most per visit and whether that is changing.",
    ],

    "discount_comp": [
        "Compares student spend across your discount periods over time, with each discount level shown as its own line.",
        "Lines that sit higher show which discounts drew the strongest student response.",
        "Use this to see which promotions performed best relative to each other.",
    ],

    "discount_elast": [
        "Compares the overall student response at each discount level (10%, 15%, 20%).",
        "If moving to a bigger discount adds only a small extra response, the smaller discount gives better value.",
        "Use this to decide how much to discount.",
    ],

    "peak_visits": [
        "Shows student visits by time of day, highlighting your busiest and quietest hours.",
        "Use it to plan staffing and to judge whether your current trading hours match when students actually shop.",
    ],

    "weekday-weekend": [
        "Compares student traffic on weekdays and weekends.",
        "Use it to adjust staffing and opening hours by day.",
    ],

    "academic_cal": [
        "Overlays student visits and average basket value on the academic calendar, marking exam periods and term breaks.",
        "Spikes before or during exams signal when to increase stock and staff.",
        "Use it to forecast demand ahead of the next academic period.",
    ],

    "extend_hrs": [
        "Groups student visits by time of day relative to your opening and closing times.",
        "A cluster right after opening suggests students were already waiting for you to open — consider opening earlier.",
        "A cluster right before closing suggests students are still coming in as you're winding down — consider staying open later.",
    ],

    "delivery_opp": [
        "Plots student visit frequency against average spend.",
        "Students who visit rarely but spend a lot per visit are strong candidates for a delivery service, since convenience may bring their purchases in more often.",
    ],

    "target_student_rewards": [
        "Groups students by demographic (age and gender) and by how their visiting pattern has changed over time, for example increasing, steady or dropping off.",
        "Use it to design rewards for the segments most at risk of leaving or most likely to grow.",
    ],
}

# Shown if a graph has no text yet
NO_INSIGHT = ["No insights available for this graph yet."]