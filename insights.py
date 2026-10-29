# Each insight page includes a heading and body, listed in popup display order.

INSIGHTS = {
    "visits": [
        {
            "heading": "Student Frequency",
            "text": "Shows how many BoschCard students visited your store in each period of time, split by gender. Taller bars mean more foot traffic. Use this to see whether your student customer base is growing, steady or shrinking, and who is coming in.",
        },
        {
            "heading": "Delivery Opportunity",
            "text": "Plots student visit frequency against average spend. Students who visit rarely but spend a lot per visit are strong candidates for a delivery service, since convenience may bring their purchases in more often.",
        },
        {
            "heading": "Targeted Student Rewards",
            "text": "Groups students by demographic (gender) and by how their visiting pattern has changed over time, for example increasing, steady or dropping off. Use it to design rewards for the segments most at risk of leaving or most likely to grow.",
        },
    ],

    "total_sales": [
        {
            "heading": "Total Sales",
            "text": "Tracks how much the students spend over time, for female students, male students and all students combined. A rising line means students are spending more. Use this to see which group drives revenue, not just traffic. \n (To avoid the graph looking overpopulated students with missing gender information is not displayed on the graph)",
        },
        {
            "heading": "Delivery Opportunity",
            "text": "Plots student visit frequency against average spend. Students who visit rarely but spend a lot per visit are strong candidates for a delivery service, since convenience may bring their purchases in more often.",
        },
    ],

    "sales_age_females": [
        {
            "heading": "Total sales (Females)",
            "text": "Breaks female student spending into age groups (17–20, 21–25, 26–30, 31–35) over time. Compare the lines to see which age group spends most and whether that is changing. \n(To avoid the graph looking overpopulated students with missing age information is not displayed on the graph)",
        },
    ],

    "sales_age_males": [
        {
            "heading": "Total sales (Males)",
            "text": "Breaks male student spending into age groups (17–20, 21–25, 26–30, 31–35) over time. Compare the lines to see which age group spends most and whether that is changing. \n(To avoid the graph looking overpopulated students with missing age information is not displayed on the graph)",
        },
    ],

    "discount_comp": [
        {
            "heading": "Discount Comparison",
            "text": "Compares student spend across your discount periods over time, with each discount level shown as its own line. Lines that sit higher show which discounts drew the strongest student response. Use this to see which promotions performed best relative to each other.",
        },
        {
            "heading": "Discount Elasticity",
            "text": "Compares the overall student response at each discount level (10%, 15%, 20%). If moving to a bigger discount adds only a small extra response, the smaller discount gives better value. Use this to decide how much to discount.",
        },
    ],

    "peak_visits": [
        {
            "heading": "Peak and Off-Peak Visits",
            "text": "Shows student visits by time of day, highlighting your busiest and quietest hours. Use it to plan staffing and to judge whether your current trading hours match when students actually shop.",
        },
        {
            "heading": "Weekday vs Weekend Visits",
            "text": "Compares student traffic on weekdays and weekends. Use it to adjust staffing and opening hours by day",
        },
        {
            "heading": "Extended Hours Opportunity",
            "text": "Groups student visits by time of day relative to your opening and closing times. A cluster right after opening suggests students were already waiting for you to open — consider opening earlier. A cluster right before closing suggests students are still coming in as you're winding down — consider staying open later.",

        },
    ],

    "academic_cal": [
        {
            "heading": "Academic Calendar Spikes",
            "text": "Overlays student visits and average basket value on the academic calendar, marking exam periods and term breaks. Spikes before or during exams signal when to increase stock and staff. Use it to forecast demand ahead of the next academic period.",
        },
    ],
}

# Shown if a graph has no text yet
NO_INSIGHT = [
    {"heading": "Insight unavailable", "text": "No insights available for this graph yet."}
]